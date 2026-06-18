from __future__ import annotations

from pathlib import Path
import random

import numpy as np
import timm
import torch
from torch import nn
from torch.optim.lr_scheduler import (
    LinearLR,
    SequentialLR,
    ReduceLROnPlateau,
)
from torchvision.transforms import v2
from torch.utils.tensorboard import SummaryWriter

from svitl.classifier.data import ImageryKFold
from svitl.classifier.config import *


RNG = np.random.default_rng(SEED)
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)


# TODO: alter to allow for defining layers & activation completely in config
def make_classification_head(input_features: int, config: dict) -> nn.Sequential:
    """Constructs a classification head (MLP) for the model.

    The constructed classification head includes LayerNorm, Linear, GELU activation,
    Dropout, and a final Linear classification layer.

    Args:
        input_features (int): Number of input features to the head.
        config (dict): A dictionary containing parameters for the model config
            such as dense layer width, dropout, number of classes.

    Returns:
        nn.Sequential: A PyTorch sequential layer.
    """
    return nn.Sequential(
        nn.LayerNorm(input_features),
        nn.Linear(in_features=input_features, out_features=config["head"]["width"]),
        nn.GELU(),
        nn.Dropout(config["head"]["dropout"]),
        nn.LayerNorm(config["head"]["width"]),
        nn.Linear(
            in_features=config["head"]["width"], out_features=config["n_classes"]
        ),
    )


class ImageClassifierKFold:
    """A higher-level abstraction for training an image classification model.

    This class parses configurations, instantiates a pre-trained model via TIMM,
    creates data loaders, initializes optimization primitives, and provides a
    training loop with Tensorboard logging and early stopping support.

    Attributes:
        config (Config): The combined configuration object.
        data (Imagery): The imagery dataset handler.
    """

    def __init__(
        self, data_dir, model_yaml: str | Path, aug_yaml: str | Path, **kwargs
    ):
        """Initialize the classification model and dataset

        Args:
            data_dir (str | Path): Path to the directory containing image data.
            model_yaml (str | Path): Path to the model configuration YAML file.
            aug_yaml (str | Path): Path to the augmentation configuration YAML file.
            **kwargs: Extra overrides passed down to the Config object.
        """
        self._id = f"{Path(model_yaml).stem}_{Path(aug_yaml).stem}"
        self.config = Config(model_yaml, aug_yaml, **kwargs)
        self._check_config()
        self.data = ImageryKFold(data_dir, self.config)

    def _check_config(self):
        """Validates that all required configurations and supported components are specified.

        Raises:
            ValueError: If missing a required key, or if unsupported optimizer,
                loss, or scheduler is provided in the configuration.
        """
        required_keys = [
            "model",
            "n_classes",
            "optimizer",
            "loss",
            "epochs",
            "batch_size",
        ]
        for key in required_keys:
            if key not in self.config.model_cfg:
                raise ValueError(f"Missing required config key: {key}")
        optimizer = self.config.model_cfg["optimizer"]["name"]
        if optimizer not in OPTIMIZERS:
            raise ValueError(f"Unsupported optimizer: {optimizer}")
        loss = self.config.model_cfg["loss"]["name"]
        if loss not in LOSS_FUNCTIONS:
            raise ValueError(f"Unsupported loss function: {loss}")
        if "scheduler" in self.config.model_cfg:
            scheduler = self.config.model_cfg["scheduler"]["name"]
            if scheduler not in SCHEDULERS:
                raise ValueError(f"Unsupported scheduler: {scheduler}")

    def _compose_model(self) -> nn.Module:
        # Instantiate pretrained model, applying modifications from config
        config = self.config.model_cfg
        model = timm.create_model(
            config["model"], pretrained=True, num_classes=config["n_classes"]
        )
        in_features = model.get_classifier().in_features
        model.head = make_classification_head(in_features, config)

        if config['model_class'] == 'VisionTransformer':
            if config["freeze_embed"] is True:
                for param in model.patch_embed.parameters():
                    param.requires_grad = False
            if config["freeze_blocks"]:
                for i in range(config["freeze_blocks"]):
                    for block in model.blocks[i].children():
                        for param in block.parameters():
                            param.requires_grad = False

        if config['model_class'] == 'ConvNeXt':
            if config["freeze_stages"]:
                for i in range(config["freeze_stages"]):
                    for param in model.stages[i].parameters():
                        param.requires_grad = False

        return model

    def _make_optimizer(self, model_parameters) -> torch.optim.Optimizer:
        opt = self.config.model_cfg["optimizer"]
        opt_cls = OPTIMIZERS[opt["name"]]
        return opt_cls(model_parameters, **opt["params"])

    def _make_scheduler(self, optimizer) -> torch.optim.lr_scheduler.LRScheduler | None:
        if "scheduler" not in self.config.model_cfg:
            return None
        sched = self.config.model_cfg["scheduler"]
        sched_cls = SCHEDULERS[sched["name"]]
        if "warmup" not in sched:
            return sched_cls(optimizer, **sched["params"])
        warmup = LinearLR(
            optimizer,
            start_factor=0.1,
            end_factor=1.0,
            total_iters=sched["warmup"],
        )
        scheduler = sched_cls(optimizer, **sched["params"])
        return SequentialLR(
            optimizer,
            schedulers=[warmup, scheduler],
            milestones=[sched["warmup"]]
        )

    def _make_loss_fn(self):
        loss = self.config.model_cfg["loss"]
        loss_cls = LOSS_FUNCTIONS[loss["name"]]
        return loss_cls(**loss["params"])

    def train(
        self,
        mixing=True,
        epochs=None,
        early_stop=10,
        save_dir="./models",
        log_dir="./logs",
    ):
        """Executes the training and validation loops for the model.

        Supports dynamic CutMix augmentation, learning rate scheduling, model checkpointing
        based on validation loss, evaluation on the validation set, and early stopping. Emits
        scalars for use with Tensorboard.

        Args:
            mixing (bool, optional): Whether to apply CutMix data augmentation. Defaults to True.
            epochs (int, optional): The number of training iterations. If None, it uses the
                epoch count defined in the configuration. Defaults to None.
            early_stop (int, optional): Patience value to tolerate non-improving validation loss.
                Training is canceled if val loss does not improve for `early_stop` epochs.
                Defaults to 10.
            save_dir (str, optional): Target directory to save checkpoints. Defaults to './models'.
            log_dir (str, optional): Target directory for Tensorboard outputs. Defaults to './logs'.
        """
        Path(save_dir).mkdir(parents=True, exist_ok=True)
        incl_mix = ".mix" if mixing else ""
        writer = SummaryWriter(f"{log_dir}/{self._id}{incl_mix}")
        if mixing:
            mixer_fn = v2.CutMix(num_classes=self.config.model_cfg["n_classes"])
        epochs = epochs or self.config.model_cfg["epochs"]
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        k = len(self.data.folds)
        tloss_container = np.zeros((epochs, k))
        vloss_container = np.zeros((epochs, k))
        vacc_container = np.zeros((epochs, k))

        for i, (train_loader, val_loader) in enumerate(self.data.make_loaders()):

            best_val_loss = float("inf")
            model = self._compose_model()
            optimizer = self._make_optimizer(model.parameters())
            scheduler = self._make_scheduler(optimizer)
            loss_fn = self._make_loss_fn()
            model.to(device)
            stopping = 0
            for epoch in range(epochs):
                model.train(True)
                train_loss = 0
                for images, labels in train_loader:
                    if mixing:
                        images, labels = mixer_fn(images, labels)
                    images, labels = images.to(device), labels.to(device)
                    optimizer.zero_grad()
                    preds = model(images)
                    loss = loss_fn(preds, labels)
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
                    optimizer.step()
                    train_loss += loss.item()

                model.eval()
                val_loss = 0
                val_correct = 0
                with torch.no_grad():
                    for images, labels in val_loader:
                        images, labels = images.to(device), labels.to(device)
                        preds = model(images)
                        val_loss += loss_fn(preds, labels).item()
                        val_correct += (preds.argmax(1) == labels).sum().item()

                tloss = train_loss / len(train_loader)
                vloss = val_loss / len(val_loader)
                vacc = val_correct / len(val_loader.dataset)
                tloss_container[epoch, i] = tloss
                vloss_container[epoch, i] = vloss
                vacc_container[epoch, i] = vacc
                print(
                    f"Epoch {epoch + 1} train loss:{tloss:.4f} ; val loss:{vloss:.4f}; val acc:{vacc:.4f}"
                )

                if scheduler is not None:
                    if isinstance(scheduler, ReduceLROnPlateau):
                        scheduler.step(vloss)
                    else:
                        scheduler.step()

                if vloss < best_val_loss:
                    best_val_loss = vloss
                    output_path = f"{save_dir}/{self._id}{incl_mix}_{i}.pt"
                    torch.save(model.state_dict(), output_path)
                    stopping = 0
                else:
                    stopping += 1
                    if stopping >= early_stop:
                        print("Early stopping triggered")
                        break

        for epoch in range(epochs):
            tloss_avg = tloss_container[epoch].sum() / np.count_nonzero(tloss_container[epoch])
            vloss_avg = vloss_container[epoch].sum() / np.count_nonzero(vloss_container[epoch])
            vacc_avg = vacc_container[epoch].sum() / np.count_nonzero(vacc_container[epoch])
            writer.add_scalar("Loss/train", tloss_avg, epoch)
            writer.add_scalar("Loss/val", vloss_avg, epoch)
            writer.add_scalar("Acc/val", vacc_avg, epoch)
