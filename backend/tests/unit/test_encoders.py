"""Unit tests for encoder classes (OneHotEncoder, FrequencyEncoder)."""

import pandas as pd
import pytest

from app.core.preprocessing.encoders import FrequencyEncoder, OneHotEncoder


class TestOneHotEncoder:
    def test_onehot_fit_transform(self):
        col = pd.Series(["a", "b", "c", "a"], name="color")
        enc = OneHotEncoder()
        enc.fit(col)
        result = enc.transform(col)
        assert result.shape == (4, 3)
        assert list(result.columns) == ["color_a", "color_b", "color_c"]
        assert result["color_a"].tolist() == [1, 0, 0, 1]

    def test_onehot_unseen_category(self):
        col = pd.Series(["a", "b"], name="x")
        enc = OneHotEncoder()
        enc.fit(col)
        new_col = pd.Series(["a", "c"], name="x")
        result = enc.transform(new_col)
        assert result.shape == (2, 2)
        assert result["x_a"].tolist() == [1, 0]
        assert result["x_b"].tolist() == [0, 0]  # 'c' unseen → zeroed

    def test_onehot_get_feature_names(self):
        col = pd.Series(["x", "y"], name="cat")
        enc = OneHotEncoder()
        enc.fit(col)
        assert enc.get_feature_names() == ["cat_x", "cat_y"]

    def test_onehot_not_fitted_raises(self):
        enc = OneHotEncoder()
        with pytest.raises(RuntimeError, match="not fitted"):
            enc.transform(pd.Series(["a"]))


class TestFrequencyEncoder:
    def test_frequency_encoder(self):
        col = pd.Series(["a", "a", "b", "c"], name="cat")
        enc = FrequencyEncoder()
        enc.fit(col)
        result = enc.transform(col)
        assert result.shape == (4, 1)
        assert list(result.columns) == ["cat_freq"]
        # 'a' appears 2/4 = 0.5, 'b' appears 1/4 = 0.25, 'c' appears 1/4 = 0.25
        assert result["cat_freq"].tolist() == [0.5, 0.5, 0.25, 0.25]

    def test_frequency_encoder_unseen(self):
        col = pd.Series(["a", "b"], name="x")
        enc = FrequencyEncoder()
        enc.fit(col)
        new_col = pd.Series(["a", "c"], name="x")
        result = enc.transform(new_col)
        # 'c' unseen → frequency 0
        assert result["x_freq"].tolist() == [0.5, 0.0]

    def test_frequency_encoder_get_feature_names(self):
        col = pd.Series(["a", "b"], name="f")
        enc = FrequencyEncoder()
        enc.fit(col)
        assert enc.get_feature_names() == ["f_freq"]

    def test_frequency_encoder_not_fitted_raises(self):
        enc = FrequencyEncoder()
        with pytest.raises(RuntimeError, match="not fitted"):
            enc.transform(pd.Series(["a"]))
