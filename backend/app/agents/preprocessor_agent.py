"""PreprocessorAgent — LangGraph node for cleaning + preprocessing.

Applies the cleaning plan, selects encoding/scaling strategies,
fits and transforms all columns, and saves the processed CSV.
"""

import logging
import os

import pandas as pd

from app.agents.state import PipelineState
from app.config import settings
from app.core.preprocessing.encoders import FrequencyEncoder, OneHotEncoder
from app.core.preprocessing.scalers import (
    MinMaxScaler,
    RobustScaler,
    StandardScaler,
)
from app.core.preprocessing.strategy_selector import select_strategies

logger = logging.getLogger(__name__)


def _apply_cleaning(
    df: pd.DataFrame,
    cleaning_plan: dict,
) -> pd.DataFrame:
    """Apply duplicate removal and outlier handling to the dataframe.

    Args:
        df: Raw dataframe.
        cleaning_plan: CleaningPlan dict from CleanerAgent.

    Returns:
        Cleaned dataframe.
    """
    df_clean = df.copy()

    # ── Drop duplicates ──
    dup_action = cleaning_plan.get("duplicate_action", "none")
    if dup_action == "drop":
        before = len(df_clean)
        df_clean = df_clean.drop_duplicates()
        after = len(df_clean)
        logger.info("PreprocessorAgent: dropped %d duplicate rows", before - after)

    # ── Handle outliers ──
    outlier_actions = cleaning_plan.get("outlier_actions", {})
    for col, action in outlier_actions.items():
        if action == "none" or col not in df_clean.columns:
            continue

        col_data = df_clean[col]
        if not pd.api.types.is_numeric_dtype(col_data):
            continue

        q1 = col_data.quantile(0.25)
        q3 = col_data.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        if action == "drop":
            before = len(df_clean)
            df_clean = df_clean[(df_clean[col] >= lower) & (df_clean[col] <= upper)]
            after = len(df_clean)
            logger.info(
                "PreprocessorAgent: dropped %d rows with outliers in '%s'",
                before - after,
                col,
            )
        elif action == "cap":
            before_outliers = ((df_clean[col] < lower) | (df_clean[col] > upper)).sum()
            df_clean[col] = df_clean[col].clip(lower, upper)
            logger.info(
                "PreprocessorAgent: capped %d outliers in '%s' [%.2f, %.2f]",
                before_outliers,
                col,
                lower,
                upper,
            )

    return df_clean


def preprocessor_agent(state: PipelineState) -> dict:
    """Apply cleaning + preprocessing to the raw dataset.

    Args:
        state: PipelineState with profile, cleaning_plan, raw_df_path set.

    Returns:
        dict with cleaned_df_path, preprocessing_plan, processed_df_path keys.
    """
    profile = state.profile
    cleaning_plan = state.cleaning_plan
    raw_path = state.raw_df_path

    if profile is None:
        return {"errors": state.errors + ["PreprocessorAgent: no profile in state"]}
    if cleaning_plan is None:
        return {
            "errors": state.errors + ["PreprocessorAgent: no cleaning_plan in state"]
        }
    if not raw_path:
        return {"errors": state.errors + ["PreprocessorAgent: raw_df_path is empty"]}

    try:
        df = pd.read_csv(raw_path)
    except Exception as exc:
        return {
            "errors": state.errors + [f"PreprocessorAgent: failed to read CSV: {exc}"]
        }

    logger.info(
        "PreprocessorAgent: read %s (%d rows x %d cols)",
        raw_path,
        len(df),
        len(df.columns),
    )

    # ── Step 1: Apply cleaning ──
    df_clean = _apply_cleaning(df, cleaning_plan.model_dump())

    # Save cleaned intermediate
    dataset_id = state.dataset_id
    os.makedirs(settings.upload_dir, exist_ok=True)
    cleaned_path = os.path.join(settings.upload_dir, f"{dataset_id}_cleaned.csv")
    df_clean.to_csv(cleaned_path, index=False)
    logger.info("PreprocessorAgent: saved cleaned file to %s", cleaned_path)

    # ── Step 2: Select strategies ──
    raw_plan = select_strategies(profile)
    encoding_strategies = raw_plan.get("encoding_strategies", {})
    scaling_strategies = raw_plan.get("scaling_strategies", {})
    datetime_features = raw_plan.get("datetime_features", {})
    confidence = raw_plan.get("confidence", {})

    # ── Step 3: Apply transformations ──
    transformed_dfs: list[pd.DataFrame] = []
    for col in df_clean.columns:
        if col not in profile.dtypes:
            transformed_dfs.append(df_clean[[col]])
            continue

        col_series = df_clean[col]

        # DateTime feature extraction
        if col in datetime_features:
            try:
                dt_series = pd.to_datetime(col_series, errors="coerce")
                feats = {}
                if "year" in datetime_features[col]:
                    feats["year"] = dt_series.dt.year
                if "month" in datetime_features[col]:
                    feats["month"] = dt_series.dt.month
                if "day" in datetime_features[col]:
                    feats["day"] = dt_series.dt.day
                if "dayofweek" in datetime_features[col]:
                    feats["dayofweek"] = dt_series.dt.dayofweek
                result = pd.DataFrame(feats, index=df_clean.index)
                transformed_dfs.append(result)
            except Exception as exc:
                logger.warning(
                    "PreprocessorAgent: datetime extraction failed for '%s': %s",
                    col,
                    exc,
                )
                transformed_dfs.append(df_clean[[col]])
            continue

        # Encoding
        enc_strategy = encoding_strategies.get(col, "none")
        if enc_strategy == "onehot":
            encoder = OneHotEncoder()
            encoder.fit(col_series)
            encoded = encoder.transform(col_series)
            transformed_dfs.append(encoded)
            continue
        elif enc_strategy == "frequency":
            encoder = FrequencyEncoder()
            encoder.fit(col_series)
            encoded = encoder.transform(col_series)
            transformed_dfs.append(encoded)
            continue

        # Scaling
        scaler = None
        sc_strategy = scaling_strategies.get(col, "none")
        if sc_strategy == "standard":
            scaler = StandardScaler()
        elif sc_strategy == "minmax":
            scaler = MinMaxScaler()
        elif sc_strategy == "robust":
            scaler = RobustScaler()

        if scaler is not None:
            try:
                numeric_col = pd.to_numeric(col_series, errors="coerce")
                scaler.fit(numeric_col)
                scaled = scaler.transform(numeric_col)
                transformed_dfs.append(
                    pd.DataFrame({col: scaled}, index=df_clean.index)
                )
            except Exception as exc:
                logger.warning(
                    "PreprocessorAgent: scaling failed for '%s': %s", col, exc
                )
                transformed_dfs.append(df_clean[[col]])
            continue

        # Fallback: keep column as-is
        transformed_dfs.append(df_clean[[col]])

    df_processed = pd.concat(transformed_dfs, axis=1)

    # ── Step 4: Save processed file ──
    os.makedirs("data/processed", exist_ok=True)
    processed_path = f"data/processed/{dataset_id}.csv"
    df_processed.to_csv(processed_path, index=False)
    file_size = os.path.getsize(processed_path)

    from app.agents.state import PreprocessingPlan

    preprocessing_plan = PreprocessingPlan(
        encoding_strategies=encoding_strategies,
        scaling_strategies=scaling_strategies,
        datetime_features=datetime_features,
        confidence=confidence,
    )

    logger.info(
        "PreprocessorAgent: saved processed file to %s (%d bytes, %d cols)",
        processed_path,
        file_size,
        df_processed.shape[1],
    )

    return {
        "cleaned_df_path": cleaned_path,
        "preprocessing_plan": preprocessing_plan,
        "processed_df_path": processed_path,
    }
