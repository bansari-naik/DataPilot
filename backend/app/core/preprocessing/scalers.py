"""Scaler implementations: StandardScaler, MinMaxScaler, RobustScaler.

Each wraps the corresponding sklearn transformer while exposing the
application-side Scaler interface (fit, transform, get_params).
"""

import logging

import numpy as np
import pandas as pd
from sklearn import preprocessing as sk_prep

from app.core.interfaces.scaler import Scaler

logger = logging.getLogger(__name__)


class StandardScaler(Scaler):
    """Standardize by removing mean and scaling to unit variance."""

    def __init__(self) -> None:
        self._scaler = sk_prep.StandardScaler()
        self._fitted = False

    def fit(self, column: pd.Series) -> None:
        self._scaler.fit(column.values.reshape(-1, 1))
        self._fitted = True
        logger.debug(
            "StandardScaler fitted on '%s': mean=%.4f std=%.4f",
            column.name,
            self._scaler.mean_[0],
            np.sqrt(self._scaler.var_[0]),
        )

    def transform(self, column: pd.Series) -> pd.Series:
        if not self._fitted:
            raise RuntimeError("StandardScaler not fitted — call fit() first.")
        result = self._scaler.transform(column.values.reshape(-1, 1)).flatten()
        return pd.Series(result, index=column.index, name=column.name)

    def get_params(self) -> dict:
        if not self._fitted:
            return {}
        return {
            "mean": float(self._scaler.mean_[0]),
            "std": float(np.sqrt(self._scaler.var_[0])),
        }


class MinMaxScaler(Scaler):
    """Scale features to [0, 1] range."""

    def __init__(self) -> None:
        self._scaler = sk_prep.MinMaxScaler()
        self._fitted = False

    def fit(self, column: pd.Series) -> None:
        self._scaler.fit(column.values.reshape(-1, 1))
        self._fitted = True
        logger.debug(
            "MinMaxScaler fitted on '%s': min=%.4f max=%.4f",
            column.name,
            self._scaler.data_min_[0],
            self._scaler.data_max_[0],
        )

    def transform(self, column: pd.Series) -> pd.Series:
        if not self._fitted:
            raise RuntimeError("MinMaxScaler not fitted — call fit() first.")
        result = self._scaler.transform(column.values.reshape(-1, 1)).flatten()
        return pd.Series(result, index=column.index, name=column.name)

    def get_params(self) -> dict:
        if not self._fitted:
            return {}
        return {
            "min": float(self._scaler.data_min_[0]),
            "max": float(self._scaler.data_max_[0]),
        }


class RobustScaler(Scaler):
    """Scale using median and IQR (robust to outliers)."""

    def __init__(self) -> None:
        self._scaler = sk_prep.RobustScaler()
        self._fitted = False

    def fit(self, column: pd.Series) -> None:
        self._scaler.fit(column.values.reshape(-1, 1))
        self._fitted = True
        logger.debug(
            "RobustScaler fitted on '%s': median=%.4f iqr=%.4f",
            column.name,
            self._scaler.center_[0],
            self._scaler.scale_[0],
        )

    def transform(self, column: pd.Series) -> pd.Series:
        if not self._fitted:
            raise RuntimeError("RobustScaler not fitted — call fit() first.")
        result = self._scaler.transform(column.values.reshape(-1, 1)).flatten()
        return pd.Series(result, index=column.index, name=column.name)

    def get_params(self) -> dict:
        if not self._fitted:
            return {}
        return {
            "center": float(self._scaler.center_[0]),
            "scale": float(self._scaler.scale_[0]),
        }
