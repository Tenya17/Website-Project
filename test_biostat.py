"""Automated verification tests for data handling, SPSS/Prism-consistent stats, and publication plots."""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from modules.data_handler import (
    COLUMN_TYPE_CATEGORICAL,
    COLUMN_TYPE_NUMERIC,
    apply_column_types,
    get_excel_sheet_names,
    handle_missing_values,
    infer_column_types,
    load_dataframe,
)
from modules.plot_engine import (
    PlotConfig,
    create_publication_figure,
    export_figure_bytes,
    get_available_chart_types,
)
from modules.stats_engine import (
    p_to_stars,
    run_chi_square_test,
    run_correlation,
    run_descriptive_stats,
    run_independent_ttest,
    run_one_sample_ttest,
    run_one_way_anova,
    run_paired_ttest,
)


def test_data_loading_and_preprocessing() -> None:
    csv_path = ROOT / "sample_data" / "sample_biostat_data.csv"
    xlsx_path = ROOT / "sample_data" / "sample_biostat_workbook.xlsx"

    df_csv = load_dataframe(csv_path.read_bytes(), csv_path.name)
    assert len(df_csv) == 90
    assert "SBP_Post" in df_csv.columns

    sheets = get_excel_sheet_names(xlsx_path.read_bytes(), xlsx_path.name)
    assert sheets == ["Clinical_Trial", "Biomarker_Assay"]

    df_sheet2 = load_dataframe(xlsx_path.read_bytes(), xlsx_path.name, sheet_name="Biomarker_Assay")
    assert len(df_sheet2) == 40

    inferred = infer_column_types(df_csv)
    assert inferred["SBP_Pre"] == COLUMN_TYPE_NUMERIC
    assert inferred["Treatment"] == COLUMN_TYPE_CATEGORICAL

    # Manual type override
    inferred_override = dict(inferred)
    inferred_override["BMI"] = COLUMN_TYPE_CATEGORICAL
    typed_override = apply_column_types(df_csv, inferred_override)
    assert typed_override["BMI"].isna().sum() == 1

    # Missing value handling: drop vs mean vs median vs mode
    typed = apply_column_types(df_csv, inferred)
    dropped, info_drop = handle_missing_values(typed, ["SBP_Post", "Treatment"], inferred, "drop")
    assert info_drop["included_n"] == 87
    assert info_drop["dropped_n"] == 3
    assert len(dropped) == 87

    imputed_mean, info_mean = handle_missing_values(typed, ["SBP_Post", "Treatment"], inferred, "mean")
    assert info_mean["included_n"] == 90
    assert imputed_mean["SBP_Post"].isna().sum() == 0

    imputed_med, _ = handle_missing_values(typed, ["CRP_mgL"], inferred, "median")
    assert imputed_med["CRP_mgL"].isna().sum() == 0

    imputed_mode, _ = handle_missing_values(typed, ["CRP_mgL", "Treatment"], inferred, "mode")
    assert imputed_mode.isna().sum().sum() == 0


def test_stats_accuracy() -> None:
    # 1. Descriptive stats (verify ddof=1)
    df = pd.DataFrame({"val": [10.0, 12.0, 14.0, 16.0, 18.0], "grp": ["A", "A", "A", "B", "B"]})
    desc = run_descriptive_stats(df, "val", None)["table"]
    assert np.isclose(desc["Mean"].iloc[0], 14.0)
    assert np.isclose(desc["SD"].iloc[0], np.std([10, 12, 14, 16, 18], ddof=1))
    assert np.isclose(desc["SEM"].iloc[0], stats.sem([10, 12, 14, 16, 18], ddof=1))
    assert desc["N"].iloc[0] == 5

    # 2. One-sample t-test
    t1 = run_one_sample_ttest(df, "val", popmean=10.0)
    sci_t, sci_p = stats.ttest_1samp([10, 12, 14, 16, 18], 10.0)
    assert np.isclose(t1["t_stat"], sci_t)
    assert np.isclose(t1["p_value"], sci_p)
    assert t1["df"] == 4

    # 3. Independent t-test (Student vs Welch + Levene center='mean')
    g1 = np.array([12.1, 13.5, 11.8, 14.2, 13.0, 12.6])
    g2 = np.array([18.4, 21.2, 19.5, 22.8, 17.9, 20.1])
    df_ind = pd.DataFrame({"y": np.concatenate([g1, g2]), "g": ["G1"] * 6 + ["G2"] * 6})
    ind = run_independent_ttest(df_ind, "y", "g")
    sci_t_eq, sci_p_eq = stats.ttest_ind(g1, g2, equal_var=True)
    sci_t_ne, sci_p_ne = stats.ttest_ind(g1, g2, equal_var=False)
    assert np.isclose(ind["result_table"]["t"].iloc[0], sci_t_eq)
    assert np.isclose(ind["result_table"]["p-value"].iloc[0], sci_p_eq)
    assert np.isclose(ind["result_table"]["t"].iloc[1], sci_t_ne)
    assert np.isclose(ind["result_table"]["p-value"].iloc[1], sci_p_ne)
    assert p_to_stars(sci_p_eq) == "***"

    # 4. Paired t-test
    pre = np.array([150.0, 145.0, 160.0, 155.0, 148.0, 152.0])
    post = np.array([135.0, 132.0, 140.0, 138.0, 136.0, 134.0])
    df_pair = pd.DataFrame({"pre": pre, "post": post})
    pair_res = run_paired_ttest(df_pair, "pre", "post")
    sci_tp, sci_pp = stats.ttest_rel(pre, post)
    assert np.isclose(pair_res["t_stat"], sci_tp)
    assert np.isclose(pair_res["p_value"], sci_pp)

    # 5. One-way ANOVA + Tukey HSD
    csv_path = ROOT / "sample_data" / "sample_biostat_data.csv"
    sample_df = pd.read_csv(csv_path)
    anova_res = run_one_way_anova(sample_df, "SBP_Post", "Treatment")
    sub = sample_df[["SBP_Post", "Treatment"]].dropna()
    f_sci, p_sci = stats.f_oneway(
        sub.loc[sub["Treatment"] == "Control", "SBP_Post"],
        sub.loc[sub["Treatment"] == "Drug_Low", "SBP_Post"],
        sub.loc[sub["Treatment"] == "Drug_High", "SBP_Post"],
    )
    assert np.isclose(anova_res["f_stat"], f_sci)
    assert np.isclose(anova_res["p_value"], p_sci)
    assert 0.0 < anova_res["eta_sq"] < 1.0
    assert len(anova_res["tukey_table"]) == 3

    # 6. Chi-square (2x2 with Yates & Fisher)
    chi_res = run_chi_square_test(sample_df, "Arm_Binary", "Response")
    assert chi_res["is_2x2"] is True
    assert len(chi_res["result_table"]) == 3  # Pearson, Yates, Fisher
    assert "OR =" in chi_res["result_table"]["效果量 / 勝算比 (95% CI)"].iloc[2]

    # 7. Correlation (Pearson & Spearman)
    corr_p = run_correlation(sample_df, "BMI", "CRP_mgL", method="pearson")
    corr_s = run_correlation(sample_df, "BMI", "CRP_mgL", method="spearman")
    sub_c = sample_df[["BMI", "CRP_mgL"]].dropna()
    rp, pp = stats.pearsonr(sub_c["BMI"], sub_c["CRP_mgL"])
    rs, ps = stats.spearmanr(sub_c["BMI"], sub_c["CRP_mgL"])
    assert np.isclose(corr_p["r"], rp)
    assert np.isclose(corr_p["p_value"], pp)
    assert corr_p["ci_low"] < corr_p["r"] < corr_p["ci_high"]
    assert np.isclose(corr_s["r"], rs)
    assert np.isclose(corr_s["p_value"], ps)


def test_publication_plotting_and_export() -> None:
    csv_path = ROOT / "sample_data" / "sample_biostat_data.csv"
    df = pd.read_csv(csv_path)

    # Test every test_type + chart_type + PNG/SVG export
    cases = [
        ("descriptive", run_descriptive_stats(df.dropna(subset=["SBP_Post", "Treatment"]), "SBP_Post", "Treatment"),
         {"value_col": "SBP_Post", "group_col": "Treatment"}, True),
        ("ttest_one_sample", run_one_sample_ttest(df.dropna(subset=["SBP_Post"]), "SBP_Post", 130.0),
         {"value_col": "SBP_Post"}, False),
        ("ttest_independent", run_independent_ttest(df.dropna(subset=["SBP_Post", "Arm_Binary"]), "SBP_Post", "Arm_Binary"),
         {"value_col": "SBP_Post", "group_col": "Arm_Binary"}, True),
        ("ttest_paired", run_paired_ttest(df.dropna(subset=["SBP_Pre", "SBP_Post"]), "SBP_Pre", "SBP_Post"),
         {"paired_cols": ["SBP_Pre", "SBP_Post"]}, True),
        ("anova_one_way", run_one_way_anova(df.dropna(subset=["SBP_Post", "Treatment"]), "SBP_Post", "Treatment"),
         {"value_col": "SBP_Post", "group_col": "Treatment"}, True),
        ("chi_square", run_chi_square_test(df.dropna(subset=["Arm_Binary", "Response"]), "Arm_Binary", "Response"),
         {}, True),
        ("correlation", run_correlation(df.dropna(subset=["BMI", "CRP_mgL"]), "BMI", "CRP_mgL", "pearson"),
         {"x_col": "BMI", "y_col": "CRP_mgL"}, False),
    ]

    for test_type, res, kwargs, has_grp in cases:
        charts = get_available_chart_types(test_type, has_group=has_grp)
        for chart in charts:
            cfg = PlotConfig(
                chart_type=chart,
                error_bar="95% CI",
                font_family="Arial",
                title=f"測試標題 {test_type}",
                xlabel="X 軸標籤",
                ylabel="Y 軸標籤",
                palette="Greys" if chart == charts[-1] else "colorblind",
                dpi=300,
                despine=True,
            )
            fig = create_publication_figure(test_type, df, res, cfg, **kwargs)
            png_bytes = export_figure_bytes(fig, fmt="png", dpi=300)
            svg_bytes = export_figure_bytes(fig, fmt="svg")
            plt.close(fig)
            assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG for {test_type}/{chart}"
            assert b"<svg" in svg_bytes, f"Invalid SVG for {test_type}/{chart}"


if __name__ == "__main__":
    test_data_loading_and_preprocessing()
    test_stats_accuracy()
    test_publication_plotting_and_export()
    print("ALL TESTS PASSED!")
