"""Abstract base class for scaling strategies."""

from abc import ABC, abstractmethod

import pandas as pd


class Scaler(ABC):
    """Interface for column scaling strategies.

    All scalers must implement fit() and transform().
    """

    @abstractmethod
    def fit(self, column: pd.Series) -> None:
        """Fit the scaler on a single column."""
        ...

    @abstractmethod
    def transform(self, column: pd.Series) -> pd.Series:
        """Transform a column using the fitted scaler."""
        ...

    @abstractmethod
    def get_params(self) -> dict:
        """Return the fitted parameters (e.g., mean, std for StandardScaler)."""
        ...
