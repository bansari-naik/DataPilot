"""Thin wrapper around XGBoost for automatic baseline training."""

import logging
from typing import Literal, Optional

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import accuracy_score, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

logger = logging.getLogger(__name__)


class BaselineModel:
    """Thin wrapper around XGBoost for automatic baseline training.

    Args:
        task: "regression" or "classification". Auto-detected if not provided.
    """

    def __init__(
        self, task: Optional[Literal["regression", "classification"]] = None
    ) -> None:
        self.model: xgb.XGBModel | None = None
        self.task = task
        self._feature_names: list[str] = []

    def _detect_task(self, y: pd.Series) -> Literal["regression", "classification"]:
        """Auto-detect regression vs classification based on target values."""
        unique_vals = y.dropna().nunique()
        if unique_vals < 10 and y.dtype in ("object", "category", "bool", "int64"):
            return "classification"
        return "regression"

    def train(self, X: pd.DataFrame, y: pd.Series) -> dict:
        """Train XGBoost with reasonable defaults. Returns training metrics.

        Args:
            X: Feature dataframe.
            y: Target series.

        Returns:
            dict with keys: "rmse" or "logloss", "r2" or "accuracy", "task".
        """
        # Auto-detect task if not set
        if self.task is None:
            self.task = self._detect_task(y)

        # Drop rows with null target
        valid_mask = y.notna()
        X_clean = X.loc[valid_mask]
        y_clean = y.loc[valid_mask]

        if len(X_clean) < 10:
            logger.warning(
                "BaselineModel: dataset too small (%d rows), skipping training",
                len(X_clean),
            )
            return {"error": "dataset too small", "task": self.task}

        self._feature_names = list(X_clean.columns)

        # 80/20 train/test split
        X_train, X_test, y_train, y_test = train_test_split(
            X_clean, y_clean, test_size=0.2, random_state=42
        )

        n_samples = len(X_train)
        logger.info(
            "BaselineModel: training XGBoost on %s with target=%s (%s, %d train samples)",
            X_clean.shape,
            y_clean.name,
            self.task,
            n_samples,
        )

        if self.task == "regression":
            self.model = xgb.XGBRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                objective="reg:squarederror",
                eval_metric="rmse",
                random_state=42,
                verbosity=0,
            )
        else:
            self.model = xgb.XGBClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                objective="binary:logistic",
                eval_metric="logloss",
                random_state=42,
                verbosity=0,
            )

        self.model.fit(
            X_train,
            y_train,
            eval_set=[(X_test, y_test)],
            verbose=False,
        )

        # Compute metrics
        y_pred = self.model.predict(X_test)

        metrics: dict = {"task": self.task}
        if self.task == "regression":
            rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))
            r2 = float(r2_score(y_test, y_pred))
            metrics["rmse"] = round(rmse, 4)
            metrics["r2"] = round(r2, 4)
            logger.info(
                "BaselineModel: regression complete — rmse=%.4f r2=%.4f", rmse, r2
            )
        else:
            acc = float(accuracy_score(y_test, y_pred))
            metrics["accuracy"] = round(acc, 4)
            logger.info("BaselineModel: classification complete — accuracy=%.4f", acc)

        return metrics

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Generate predictions on new data."""
        if self.model is None:
            raise RuntimeError("Model not trained — call train() first.")
        return self.model.predict(X)

    def get_feature_importance(self) -> dict[str, float]:
        """Return native feature_importances_ as dict."""
        if self.model is None:
            return {}
        importance = self.model.feature_importances_
        return dict(zip(self._feature_names, map(float, importance)))
