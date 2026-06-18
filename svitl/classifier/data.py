from __future__ import annotations
from pathlib import Path
import random
from collections.abc import Generator

import albumentations as A
import cv2
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader

from svitl.classifier.config import *


RNG = np.random.default_rng(SEED)


class BldgDataset(Dataset):
    """A PyTorch Dataset for building facade imagery.

    Attributes:
        image_paths (dict): A mapping of index to image file path.
        labels (dict): A mapping of index to integer label.
        transform (albumentations.Compose, optional): Transformations to apply to images.
    """

    def __init__(self, path_list: list[Path], transform: A.Compose | None = None):
        """Initialize the dataset with a list of image paths.

        Args:
            path_list (list[Path]): A list of pathlib.Path objects pointing to images.
                The parent directory's name is used as the class label.
            transform (albumentations.Compose, optional): Augmentations to apply. Defaults to None.
        """
        self.image_paths = {i: str(img_path) for i, img_path in enumerate(path_list)}
        dir_labels = sorted(set([img_path.parent.name for img_path in path_list]))
        label_dict = {name: i for i, name in enumerate(dir_labels)}
        self.labels = {
            i: label_dict[img_path.parent.name] for i, img_path in enumerate(path_list)
        }
        self.transform = transform

    def __len__(self) -> int:
        """Returns the total number of images in the dataset.

        Returns:
            int: The size of the dataset.
        """
        return len(self.image_paths)

    def __getitem__(self, idx: int) -> tuple[np.ndarray | torch.Tensor, int]:
        """Retrieves an image and its label by index.

        Args:
            idx (int): The index of the item.

        Returns:
            tuple[np.ndarray | torch.Tensor, int]: The image and its corresponding label index.
        """
        image = cv2.imread(self.image_paths[idx])
        if image is not None:
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            if self.transform:
                augmented = self.transform(image=image)
                image = augmented["image"]
        return image, self.labels[idx]


def _prep(height: int, width: int):
    # Initialize preprocessing transforms for input images
    hbuffer, wbuffer = int(0.1 * height), int(0.1 * width)
    size = A.SmallestMaxSize(max_size_hw=(height + hbuffer, width + wbuffer), p=1.0)
    crop = A.RandomCrop(height=height, width=width, p=1.0)
    return size, crop


def compose_transform(aug_config: dict, model_cfg: dict) -> A.Compose:
    """Constructs an Albumentations composition from configuration dictionaries.

    Args:
        aug_config (dict): The augmentation configuration detailing transforms and probabilities.
        model_cfg (dict): Configuration from the pretrained model including input_size, mean, and std.

    Returns:
        albumentations.Compose: A composed sequence of Albumentations transforms.
    """
    transforms = []
    for transform, kws in aug_config["transforms"].items():
        if "OneOf" in kws:
            one_of = []
            for aug, aug_kws in kws["OneOf"].items():
                one_of.append(AUGMENTATIONS[aug](**aug_kws))
            transforms.append(A.OneOf(one_of, p=kws["p"]))
        else:
            transforms.append(AUGMENTATIONS[transform](**kws))
    height, width = model_cfg["input_size"][1:]
    size, crop = _prep(height, width)
    normalize = A.Normalize(
        model_cfg["normalize"]["mean"],
        model_cfg["normalize"]["std"]
    )
    return A.Compose([size, crop, *transforms, normalize, A.ToTensorV2()], seed=SEED)


def split_paths(
    train_dir: str | Path, split: float = 0.8
) -> tuple[list[Path], list[Path]]:
    """Splits image paths in a directory into training and validation sets.

    Args:
        train_dir (str | Path): The directory containing subdirectories of images per class.
        split (float, optional): The proportion of data to use for training. Defaults to 0.8.

    Returns:
        tuple[list[Path], list[Path]]: A tuple containing the lists of training and validation image paths.
    """
    train_paths = []
    val_paths = []
    for label_dir in Path(train_dir).iterdir():
        img_paths = list(label_dir.glob("*.jpg"))
        RNG.shuffle(img_paths)
        split_idx = int(split * len(img_paths))
        train_paths.extend(img_paths[:split_idx])
        val_paths.extend(img_paths[split_idx:])
    return train_paths, val_paths


class Imagery:
    """Manages dataset creation and data loaders for image classification.

    Attributes:
        config (Config): The configuration object for models and augmentations.
        train (BldgDataset): The training dataset.
        val (BldgDataset): The validation dataset.
    """

    def __init__(self, image_dir: str | Path, config: Config):
        """Initializes the Imagery manager.

        Args:
            image_dir (str | Path): Base directory where the 'train' folder is located.
            config (Config): Project configuration containing augmentations.
            pretrained_cfg (dict): Model pretraining metadata for normalization and sizing.
        """
        self.config = config
        self.train, self.val = self._make_datasets(image_dir)
        self._generator = torch.Generator()
        self._generator.manual_seed(SEED)

    def _make_datasets(self, image_dir: str | Path, pretrained_cfg: dict) -> tuple[BldgDataset, BldgDataset]:
        """Creates the training and validation datasets.

        Args:
            image_dir (str | Path): Base directory containing image data.
            pretrained_cfg (dict): Pretrained model configuration setup.

        Returns:
            tuple[BldgDataset, BldgDataset]: The constructed training and validation datasets.
        """
        train_paths, val_paths = split_paths(f"{image_dir}/train")
        train_transform = compose_transform(self.config.aug_cfg, self.config.model_cfg)
        train_set = BldgDataset(train_paths, transform=train_transform)
        val_transform = compose_transform({"transforms": {}}, self.config.model_cfg)
        val_set = BldgDataset(val_paths, transform=val_transform)
        return train_set, val_set

    @staticmethod
    def _seed_worker(worker_id: int) -> None:
        """Worker initialization function to ensure reproducible random seeding.

        Args:
            worker_id (int): The ID of the current worker process.
        """
        worker_seed = torch.initial_seed() % 2**32
        np.random.seed(worker_seed)
        random.seed(worker_seed)

    def make_loaders(self, pin_memory: bool=True, num_workers: int=2) -> tuple[DataLoader, DataLoader]:
        """Creates PyTorch DataLoaders for the training and validation sets.

        Args:
            pin_memory (bool, optional): Whether to pin memory for fast device transfer. Defaults to True.
            num_workers (int, optional): Number of worker processes for loading. Defaults to 2.

        Returns:
            tuple[DataLoader, DataLoader]: Training and validation data loaders.
        """
        train_loader = DataLoader(
            self.train,
            batch_size=self.config.model_cfg["batch_size"],
            shuffle=True,
            num_workers=num_workers,
            pin_memory=pin_memory,
            persistent_workers=True,
            worker_init_fn=self._seed_worker,
            generator=self._generator,
        )
        val_loader = DataLoader(
            self.val,
            batch_size=self.config.model_cfg["batch_size"],
            shuffle=True,
            num_workers=num_workers,
            pin_memory=pin_memory,
            persistent_workers=True,
            worker_init_fn=self._seed_worker,
            generator=self._generator,
        )
        return train_loader, val_loader


def k_split(train_dir: str | Path, k: int = 5) -> list[list[Path]]:
    """Splits image paths into k folds for cross-validation.

    Args:
        train_dir (str | Path): The directory containing subdirectories of images per class.
        k (int, optional): The number of folds. Defaults to 5.

    Returns:
        list[tuple[list[Path], list[Path]]]: A list of tuples, each containing training and validation paths for a fold.
    """
    folds = [[] for _ in range(k)]
    for label_dir in Path(train_dir).iterdir():
        img_paths = list(label_dir.glob("*.jpg"))
        RNG.shuffle(img_paths)
        label_folds = np.array(img_paths).reshape(k,-1)
        for i in range(k):
            folds[i].extend(label_folds[i].tolist())
    return folds


class ImageryKFold:
    """Manages dataset creation and data loaders for image classification.

    Attributes:
        config (Config): The configuration object for models and augmentations.
        train (BldgDataset): The training dataset.
        val (BldgDataset): The validation dataset.
    """

    def __init__(self, image_dir: str | Path, config: Config, k=5):
        """Initializes the Imagery manager.

        Args:
            image_dir (str | Path): Base directory where the 'train' folder is located.
            config (Config): Project configuration containing augmentations.
            pretrained_cfg (dict): Model pretraining metadata for normalization and sizing.
        """
        self.config = config
        self.folds = k_split(f"{image_dir}/train", k)
        self._generator = torch.Generator()
        self._generator.manual_seed(SEED)

    def _iter_folds(self) -> Generator[tuple[BldgDataset, BldgDataset]]:
        """Creates the training and validation datasets.

        Returns:
            tuple[BldgDataset, BldgDataset]: The constructed training and validation datasets.
        """
        train_transform = compose_transform(self.config.aug_cfg, self.config.model_cfg)
        val_transform = compose_transform({"transforms": {}}, self.config.model_cfg)
        for i in range(len(self.folds)):
            tr_folds = self.folds.copy()
            val_paths = tr_folds.pop(i)
            train_paths = [path for fold in tr_folds for path in fold]
            train_set = BldgDataset(train_paths, transform=train_transform)
            val_set = BldgDataset(val_paths, transform=val_transform)
            yield train_set, val_set

    @staticmethod
    def _seed_worker(worker_id: int) -> None:
        """Worker initialization function to ensure reproducible random seeding.

        Args:
            worker_id (int): The ID of the current worker process.
        """
        worker_seed = torch.initial_seed() % 2**32
        np.random.seed(worker_seed)
        random.seed(worker_seed)

    def make_loaders(self, pin_memory: bool=True, num_workers: int=2) -> Generator[tuple[DataLoader, DataLoader]]:
        """Creates PyTorch DataLoaders for the training and validation sets.

        Args:
            pin_memory (bool, optional): Whether to pin memory for fast device transfer. Defaults to True.
            num_workers (int, optional): Number of worker processes for loading. Defaults to 2.

        Returns:
            tuple[DataLoader, DataLoader]: Training and validation data loaders.
        """
        for train, val in self._iter_folds():
            train_loader = DataLoader(
                train,
                batch_size=self.config.model_cfg["batch_size"],
                shuffle=True,
                num_workers=num_workers,
                pin_memory=pin_memory,
                persistent_workers=True,
                worker_init_fn=self._seed_worker,
                generator=self._generator,
            )
            val_loader = DataLoader(
                val,
                batch_size=self.config.model_cfg["batch_size"],
                shuffle=True,
                num_workers=num_workers,
                pin_memory=pin_memory,
                persistent_workers=True,
                worker_init_fn=self._seed_worker,
                generator=self._generator,
            )
            yield train_loader, val_loader
