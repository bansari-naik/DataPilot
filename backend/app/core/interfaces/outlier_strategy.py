"""Abstract base class for outlier handling strategies."""

from abc import ABC, abstractmethod

import pandas as pd


class OutlierStrategy(ABC):
    """Interface for outlier handling strategies.

    All strategies must implement handle().
    """

    @abstractmethod
    def handle(self, column: pd.Series) -> pd.Series:
        """Handle outliers in a column. Returns the transformed column."""
        ...
