"""Abstract base class for encoding strategies."""

from abc import ABC, abstractmethod

import pandas as pd


class Encoder(ABC):
    """Interface for column encoding strategies.

    All encoders must implement fit(), transform(), and get_feature_names().
    """

    @abstractmethod
    def fit(self, column: pd.Series) -> None:
        """Fit the encoder on a single column."""
        ...

    @abstractmethod
    def transform(self, column: pd.Series) -> pd.DataFrame:
        """Transform a column using the fitted encoding.

        Returns a DataFrame (one-hot produces multiple columns;
        frequency encoding returns a single-column DataFrame).
        """
        ...

    @abstractmethod
    def get_feature_names(self) -> list[str]:
        """Return the names of output columns after transform."""
        ...
