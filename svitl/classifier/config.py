from __future__ import annotations

from pathlib import Path
import yaml

import albumentations as A
from torch import nn
from torch.optim import Adam, AdamW, SGD
from torch.optim import lr_scheduler as lrs


__all__ = [
    "Config",
    "SEED",
    "OPTIMIZERS",
    "SCHEDULERS",
    "LOSS_FUNCTIONS",
    "AUGMENTATIONS",
]


SEED = 42
OPTIMIZERS = {"Adam": Adam, "AdamW": AdamW, "SGD": SGD}
SCHEDULERS = {
    "StepLR": lrs.StepLR,
    "CosineAnnealingWarmRestarts": lrs.CosineAnnealingWarmRestarts,
    "ReduceLROnPlateau": lrs.ReduceLROnPlateau,
    "CosineAnnealingLR": lrs.CosineAnnealingLR,
}
LOSS_FUNCTIONS = {
    "CrossEntropyLoss": nn.CrossEntropyLoss,
    "KLDivLoss": nn.KLDivLoss,
    "MultiLabelSoftMarginLoss": nn.MultiLabelSoftMarginLoss,
    "CosineEmbeddingLoss": nn.CosineEmbeddingLoss,
}
AUGMENTATIONS = {
    "HorizontalFlip": A.HorizontalFlip,
    "Affine": A.Affine,
    "ColorJitter": A.ColorJitter,
    "PlanckianJitter": A.PlanckianJitter,
    "CoarseDropout": A.CoarseDropout,
    "GridDropout": A.GridDropout,
    "ToGray": A.ToGray,
    "ChannelDropout": A.ChannelDropout,
    "RandomSunFlare": A.RandomSunFlare,
    "RandomShadow": A.RandomShadow,
    "Perspective": A.Perspective,
    "Illumination": A.Illumination,
}


def read_yaml(path: str | Path) -> dict:
    """Reads a YAML file and returns its contents as a dictionary.
    Args:
        path (str | Path): The path to the YAML file.

    Returns:
        dict: A dictionary containing the parsed YAML data.
    """
    with open(path, "r") as f:
        return yaml.safe_load(f)


class Config:
    """Holds model and augmentation configurations from YAML files.

    Attributes:
       model_cfg (dict): The configuration for the model, parsed from model_yaml.
       aug_cfg (dict): The configuration for image augmentation, parsed from aug_yaml.
    """

    def __init__(self, model_yaml: str | Path, aug_yaml: str | Path, **kwargs):
        """Initialize the Config by loading YAML files and applying overrides.

        Args:
            model_yaml (str | Path): Path to the YAML file defining the
                model's configuration.
            aug_yaml (str | Path): Path to the YAML file defining the
                augmentations to apply.
            **kwargs: Additional keyword arguments used to override
                existing keys in the loaded model_cfg.
        """
        self.model_cfg = read_yaml(model_yaml)
        for k, v in kwargs.items():
            if k in self.model_cfg:
                self.model_cfg[k] = v
        self.aug_cfg = read_yaml(aug_yaml)
