"""Encoder implementations: OneHotEncoder and FrequencyEncoder."""

import logging
from collections import Counter

import numpy as np
import pandas as pd

from app.core.interfaces.encoder import Encoder

logger = logging.getLogger(__name__)


class OneHotEncoder(Encoder):
    """One-hot encoder for low-cardinality categorical columns.

    Fits on unique values, transforms to k binary columns (drop_first=False
    for transparency).  Unseen categories in transform are silently zeroed.
    """

    def __init__(self) -> None:
        self._categories: list[str] = []
        self._feature_names: list[str] = []
        self._fitted = False

    def fit(self, column: pd.Series) -> None:
        """Store sorted unique values as categories."""
        unique_vals = sorted(col for col in column.dropna().unique() if pd.notna(col))
        self._categories = [str(v) for v in unique_vals]
        self._feature_names = [f"{column.name}_{cat}" for cat in self._categories]
        self._fitted = True
        logger.debug(
            "OneHotEncoder fitted on '%s': %d categories",
            column.name,
            len(self._categories),
        )

    def transform(self, column: pd.Series) -> pd.DataFrame:
        """Transform column to k binary indicator columns."""
        if not self._fitted:
            raise RuntimeError("OneHotEncoder not fitted — call fit() first.")

        col_name = column.name or "col"
        result = pd.DataFrame(
            0, index=column.index, columns=self._feature_names, dtype=int
        )

        for idx, val in column.items():
            if pd.notna(val):
                str_val = str(val)
                if str_val in self._categories:
                    feat_name = f"{col_name}_{str_val}"
                    if feat_name in result.columns:
                        result.loc[idx, feat_name] = 1

        logger.debug(
            "OneHotEncoder transformed '%s': %d rows -> %d columns",
            col_name,
            len(column),
            len(self._feature_names),
        )
        return result

    def get_feature_names(self) -> list[str]:
        return self._feature_names


class FrequencyEncoder(Encoder):
    """Frequency encoder for high-cardinality categorical columns.

    Replaces each category with its relative frequency in the training set.
    Unseen categories get frequency 0.
    """

    def __init__(self) -> None:
        self._freq_map: dict[str, float] = {}
        self._feature_names: list[str] = []
        self._fitted = False

    def fit(self, column: pd.Series) -> None:
        """Compute relative frequency of each category."""
        valid = column.dropna()
        counts = Counter(valid)
        total = len(valid)
        self._freq_map = {str(k): v / total for k, v in counts.items()}
        col_name = column.name or "col"
        self._feature_names = [f"{col_name}_freq"]
        self._fitted = True
        logger.debug(
            "FrequencyEncoder fitted on '%s': %d categories",
            column.name,
            len(self._freq_map),
        )

    def transform(self, column: pd.Series) -> pd.DataFrame:
        """Replace categories with their frequency values."""
        if not self._fitted:
            raise RuntimeError("FrequencyEncoder not fitted — call fit() first.")

        col_name = column.name or "col"
        feat_name = f"{col_name}_freq"
        transformed = column.map(lambda x: self._freq_map.get(str(x), 0.0))
        result = pd.DataFrame({feat_name: transformed}, index=column.index)

        logger.debug(
            "FrequencyEncoder transformed '%s': %d rows -> 1 column",
            col_name,
            len(column),
        )
        return result

    def get_feature_names(self) -> list[str]:
        return self._feature_names
