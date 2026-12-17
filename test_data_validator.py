"""Automated unit tests for data quality, format error detection, and auto-cleaning."""

from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from modules.data_handler import COLUMN_TYPE_CATEGORICAL, COLUMN_TYPE_NUMERIC, infer_column_types
from modules.data_validator import audit_dataset, auto_clean_dataframe
from modules.stats_engine import run_one_sample_ttest


def test_detects_all_dirty_data_and_format_errors() -> None:
    dirty_df = pd.DataFrame(
        {
            "Treatment": [
                "Control",
                "control",     # case inconsistency
                "Control ",    # trailing space
                "Drug",
                "Drug",
                "Drug",
                "Control",
                "Control",
                np.nan,
            ],
            "SBP_Post": [
                "130",
                "142 mmHg",    # dirty unit inside numeric
                "#DIV/0!",     # Excel formula error
                "N/A",         # pseudo-NA text
                "1,250",       # thousand-separator comma
                "１２８",       # fullwidth digits
                "132",
                "130",         # makes row 7 duplicate if all cols match
                np.nan,
            ],
            "BMI": [
                22.5,
                24.1,
                -5.0,          # impossible negative BMI
                23.8,
                -999.0,        # sentinel missing code
                25.0,
                23.1,
                22.5,
                np.nan,
            ],
            "Constant_Col": [10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, np.nan],
            "Inf_Col": [1.0, 2.0, np.inf, 4.0, 5.0, 6.0, 7.0, 1.0, np.nan],
            "Unnamed: 5": [np.nan] * 9,  # empty unnamed column
        }
    )
    # Force an exact duplicate row (row 7 == row 0)
    dirty_df.iloc[7] = dirty_df.iloc[0]

    col_types = infer_column_types(dirty_df)
    col_types["SBP_Post"] = COLUMN_TYPE_NUMERIC  # user expects SBP_Post to be Numeric

    audit = audit_dataset(dirty_df, col_types)
    found_categories = {iss["問題類型"] for iss in audit["issues"]}

    expected_categories = {
        "空白表頭欄位",
        "完全空白列",
        "重複資料列",
        "全空欄位",
        "Excel 公式錯誤碼",
        "文字型偽缺失值",
        "千分位逗號 / 全形數字格式",
        "數值欄位混入非數值文字",
        "無限大數值 (Inf)",
        "零變異常數欄位",
        "疑似缺失編碼值 (Sentinel Code)",
        "生理指標出現負值",
        "類別含多餘空白",
        "類別大小寫不一致",
    }
    missing = expected_categories - found_categories
    assert not missing, f"Did not detect expected error categories: {missing}. Found: {found_categories}"
    assert audit["error_count"] >= 5
    assert audit["warning_count"] >= 5
    assert audit["auto_fixable_count"] >= 5

    # Test safe one-click auto-clean
    cleaned_df, changelog = auto_clean_dataframe(dirty_df, col_types)
    assert len(changelog) >= 5
    # Empty row removed (9 -> 8)
    assert len(cleaned_df) == 8
    # Treatment spaces & casing unified to "Control" and "Drug"
    assert set(cleaned_df["Treatment"].dropna().unique()) == {"Control", "Drug"}
    # Inf replaced with NaN
    assert not np.isinf(cleaned_df["Inf_Col"].dropna()).any()
    # Re-audit after auto-clean: all auto-fixable issues should be resolved!
    re_types = infer_column_types(cleaned_df)
    re_types["SBP_Post"] = COLUMN_TYPE_NUMERIC
    re_audit = audit_dataset(cleaned_df, re_types)
    assert re_audit["auto_fixable_count"] == 0, f"Remaining auto-fixable issues: {re_audit['issues']}"

    # Verify zero-variance guard raises clear Traditional Chinese ValueError
    try:
        run_one_sample_ttest(cleaned_df, "Constant_Col", popmean=0.0)
        raise AssertionError("Expected ValueError for zero-variance column")
    except ValueError as exc:
        assert "SD = 0" in str(exc)

    print("ALL DATA QUALITY & FORMAT DIAGNOSTICS TESTS PASSED!")


if __name__ == "__main__":
    test_detects_all_dirty_data_and_format_errors()
