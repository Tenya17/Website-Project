"""Module 02: Biostatistics computation engine (SPSS / GraphPad Prism consistent)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import pingouin as pg
from scipy import stats
import statsmodels.api as sm
from statsmodels.formula.api import ols
from statsmodels.stats.multicomp import pairwise_tukeyhsd


def p_to_stars(p_value: float) -> str:
    """Convert p-value to standard publication significance stars."""
    if p_value is None or pd.isna(p_value):
        return "N/A"
    if p_value < 0.001:
        return "***"
    if p_value < 0.01:
        return "**"
    if p_value < 0.05:
        return "*"
    return "ns"


def format_p_value(p_value: float) -> str:
    """Format p-value cleanly for publication tables."""
    if p_value is None or pd.isna(p_value):
        return "N/A"
    if p_value < 0.0001:
        return "< 0.0001"
    return f"{p_value:.4f}"


def _mean_ci95(values: np.ndarray) -> Tuple[float, float]:
    """Compute exact t-distribution 95% confidence interval for the sample mean."""
    n = len(values)
    if n < 2:
        return (np.nan, np.nan)
    mean = float(np.mean(values))
    sem = float(stats.sem(values, ddof=1))
    if sem == 0.0:
        return (mean, mean)
    low, high = stats.t.interval(0.95, df=n - 1, loc=mean, scale=sem)
    return (float(low), float(high))


# ---------------------------------------------------------------------------
# 1. Descriptive Statistics
# ---------------------------------------------------------------------------

def run_descriptive_stats(
    df: pd.DataFrame,
    value_col: str,
    group_col: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Compute descriptive statistics matching SPSS / GraphPad Prism (ddof=1 for SD/SEM).

    Includes: N, Mean, SD, SEM, 95% CI (Lower, Upper), Median, Q1, Q3, IQR, Min, Max.
    """
    rows: List[Dict[str, Any]] = []

    def _calc_row(label: str, series: pd.Series) -> Dict[str, Any]:
        vals = series.dropna().to_numpy(dtype=float)
        n = len(vals)
        if n == 0:
            return {
                "分組": label,
                "N": 0,
                "Mean": np.nan,
                "SD": np.nan,
                "SEM": np.nan,
                "95% CI Lower": np.nan,
                "95% CI Upper": np.nan,
                "Median": np.nan,
                "Q1": np.nan,
                "Q3": np.nan,
                "IQR": np.nan,
                "IQR (Q1–Q3)": "N/A",
                "Min": np.nan,
                "Max": np.nan,
            }
        mean = float(np.mean(vals))
        sd = float(np.std(vals, ddof=1)) if n >= 2 else np.nan
        sem = float(stats.sem(vals, ddof=1)) if n >= 2 else np.nan
        ci_low, ci_high = _mean_ci95(vals)
        q1, median, q3 = [float(x) for x in np.percentile(vals, [25, 50, 75])]
        iqr = q3 - q1
        return {
            "分組": label,
            "N": n,
            "Mean": mean,
            "SD": sd,
            "SEM": sem,
            "95% CI Lower": ci_low,
            "95% CI Upper": ci_high,
            "Median": median,
            "Q1": q1,
            "Q3": q3,
            "IQR": iqr,
            "IQR (Q1–Q3)": f"{q1:.3f} – {q3:.3f}",
            "Min": float(np.min(vals)),
            "Max": float(np.max(vals)),
        }

    if group_col and group_col in df.columns:
        groups = list(dict.fromkeys(df[group_col].dropna().tolist()))
        for grp in groups:
            sub = df.loc[df[group_col] == grp, value_col]
            rows.append(_calc_row(str(grp), sub))
        rows.append(_calc_row("Overall (全部)", df[value_col]))
    else:
        rows.append(_calc_row("Overall (全部)", df[value_col]))

    table = pd.DataFrame(rows)
    return {
        "test_type": "descriptive",
        "table": table,
        "value_col": value_col,
        "group_col": group_col,
        "n_total": int(df[value_col].dropna().shape[0]),
    }


# ---------------------------------------------------------------------------
# 2. t-tests (One-sample, Independent, Paired)
# ---------------------------------------------------------------------------

def run_one_sample_ttest(
    df: pd.DataFrame,
    value_col: str,
    popmean: float = 0.0,
) -> Dict[str, Any]:
    """Run one-sample t-test with 95% CI of mean difference & Cohen's d (SPSS consistent)."""
    vals = df[value_col].dropna().to_numpy(dtype=float)
    vals = vals[np.isfinite(vals)]
    n = len(vals)
    if n < 2:
        raise ValueError("單一樣本 t 檢定至少需要 2 筆有效數值資料。")
    if float(np.std(vals, ddof=1)) == 0.0:
        raise ValueError(f"變數「{value_col}」所有有效數值皆相同（標準差 SD = 0），無法計算 t 檢定統計量。")

    t_stat, p_val = stats.ttest_1samp(vals, popmean=popmean)
    t_stat = float(t_stat)
    p_val = float(p_val)
    df_val = n - 1

    mean = float(np.mean(vals))
    sd = float(np.std(vals, ddof=1))
    sem = float(stats.sem(vals, ddof=1))
    mean_diff = mean - popmean

    t_crit = float(stats.t.ppf(0.975, df=df_val))
    ci_diff_low = mean_diff - t_crit * sem
    ci_diff_high = mean_diff + t_crit * sem
    ci_mean_low = mean - t_crit * sem
    ci_mean_high = mean + t_crit * sem

    cohen_d = (mean_diff / sd) if sd > 0 else np.nan

    # Cross-check with pingouin
    pg_res = pg.ttest(vals, popmean)

    summary_table = pd.DataFrame(
        [
            {
                "變數": value_col,
                "N": n,
                "Mean": mean,
                "SD": sd,
                "SEM": sem,
                "檢定值 (Test Value)": popmean,
                "95% CI of Mean": f"[{ci_mean_low:.4f}, {ci_mean_high:.4f}]",
            }
        ]
    )

    result_table = pd.DataFrame(
        [
            {
                "檢定方法": "One-sample t-test",
                "t": t_stat,
                "df": df_val,
                "p-value": p_val,
                "p (格式化)": format_p_value(p_val),
                "顯著性": p_to_stars(p_val),
                "Mean Difference": mean_diff,
                "95% CI Lower (Diff)": ci_diff_low,
                "95% CI Upper (Diff)": ci_diff_high,
                "Cohen's d": cohen_d,
            }
        ]
    )

    return {
        "test_type": "ttest_one_sample",
        "summary_table": summary_table,
        "result_table": result_table,
        "t_stat": t_stat,
        "df": df_val,
        "p_value": p_val,
        "stars": p_to_stars(p_val),
        "popmean": popmean,
        "cohen_d": cohen_d,
        "pingouin_raw": pg_res,
    }


def run_independent_ttest(
    df: pd.DataFrame,
    value_col: str,
    group_col: str,
    selected_groups: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Run independent samples t-test:
      - Levene's test for equality of variances (center='mean', matching SPSS default)
      - Student's t-test (equal variances assumed) & Welch's t-test (equal variances not assumed) side by side
      - 95% CI of mean difference & Cohen's d
    """
    sub = df[[value_col, group_col]].dropna().copy()
    if selected_groups is not None:
        sub = sub[sub[group_col].isin(selected_groups)].copy()

    groups = list(dict.fromkeys(sub[group_col].tolist()))
    if len(groups) != 2:
        raise ValueError(f"獨立樣本 t 檢定需要剛好 2 個分組，目前偵測到 {len(groups)} 組：{groups}")

    g1_name, g2_name = groups[0], groups[1]
    g1 = sub.loc[sub[group_col] == g1_name, value_col].to_numpy(dtype=float)
    g2 = sub.loc[sub[group_col] == g2_name, value_col].to_numpy(dtype=float)

    n1, n2 = len(g1), len(g2)
    if n1 < 2 or n2 < 2:
        raise ValueError(f"獨立樣本 t 檢定每組至少需要 2 筆有效資料（目前 {g1_name}: n={n1}，{g2_name}: n={n2}）。")
    if float(np.std(g1, ddof=1)) == 0.0 and float(np.std(g2, ddof=1)) == 0.0:
        raise ValueError("兩組數值的標準差皆為 0（無任何變異），無法執行獨立樣本 t 檢定。")

    mean1, mean2 = float(np.mean(g1)), float(np.mean(g2))
    sd1, sd2 = float(np.std(g1, ddof=1)), float(np.std(g2, ddof=1))
    sem1, sem2 = float(stats.sem(g1, ddof=1)), float(stats.sem(g2, ddof=1))
    var1, var2 = sd1**2, sd2**2
    mean_diff = mean1 - mean2

    # Levene's test (center='mean' matches SPSS "Based on Mean")
    lev_stat, lev_p = stats.levene(g1, g2, center="mean")
    lev_stat, lev_p = float(lev_stat), float(lev_p)
    equal_var_assumed = lev_p >= 0.05

    # Student's t-test (equal variances assumed)
    pg_student = pg.ttest(g1, g2, correction=False)
    t_stud = float(pg_student["T"].iloc[0])
    df_stud = float(pg_student["dof"].iloc[0])
    p_stud = float(pg_student["p-val"].iloc[0])
    ci_stud = pg_student["CI95%"].iloc[0]
    ci_stud_low, ci_stud_high = float(ci_stud[0]), float(ci_stud[1])

    # Pooled SD & signed Cohen's d (matches SPSS / Prism)
    sp = float(np.sqrt(((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2)))
    cohen_d_student = (mean_diff / sp) if sp > 0 else np.nan

    # Welch's t-test (equal variances not assumed)
    pg_welch = pg.ttest(g1, g2, correction=True)
    t_welch = float(pg_welch["T"].iloc[0])
    df_welch = float(pg_welch["dof"].iloc[0])
    p_welch = float(pg_welch["p-val"].iloc[0])
    ci_welch = pg_welch["CI95%"].iloc[0]
    ci_welch_low, ci_welch_high = float(ci_welch[0]), float(ci_welch[1])

    # Average variance Cohen's d for Welch (standard formula)
    s_avg = float(np.sqrt((var1 + var2) / 2.0))
    cohen_d_welch = (mean_diff / s_avg) if s_avg > 0 else np.nan

    ci1_low, ci1_high = _mean_ci95(g1)
    ci2_low, ci2_high = _mean_ci95(g2)

    group_summary = pd.DataFrame(
        [
            {
                "分組": str(g1_name),
                "N": n1,
                "Mean": mean1,
                "SD": sd1,
                "SEM": sem1,
                "95% CI Lower": ci1_low,
                "95% CI Upper": ci1_high,
            },
            {
                "分組": str(g2_name),
                "N": n2,
                "Mean": mean2,
                "SD": sd2,
                "SEM": sem2,
                "95% CI Lower": ci2_low,
                "95% CI Upper": ci2_high,
            },
        ]
    )

    levene_table = pd.DataFrame(
        [
            {
                "檢定項目": "Levene's Test (Based on Mean, SPSS 預設)",
                "F": lev_stat,
                "df1": 1,
                "df2": n1 + n2 - 2,
                "p-value": lev_p,
                "p (格式化)": format_p_value(lev_p),
                "顯著性": p_to_stars(lev_p),
                "建議解讀": (
                    "變異數同質 (p ≥ 0.05)，建議採用 Student's t-test"
                    if equal_var_assumed
                    else "變異數異質 (p < 0.05)，建議採用 Welch's t-test"
                ),
            }
        ]
    )

    result_table = pd.DataFrame(
        [
            {
                "檢定方法": "Student's t-test (假設變異數相等)",
                "比較方向": f"{g1_name} − {g2_name}",
                "t": t_stud,
                "df": df_stud,
                "p-value": p_stud,
                "p (格式化)": format_p_value(p_stud),
                "顯著性": p_to_stars(p_stud),
                "Mean Difference": mean_diff,
                "95% CI Lower": ci_stud_low,
                "95% CI Upper": ci_stud_high,
                "Cohen's d": cohen_d_student,
            },
            {
                "檢定方法": "Welch's t-test (不假設變異數相等)",
                "比較方向": f"{g1_name} − {g2_name}",
                "t": t_welch,
                "df": df_welch,
                "p-value": p_welch,
                "p (格式化)": format_p_value(p_welch),
                "顯著性": p_to_stars(p_welch),
                "Mean Difference": mean_diff,
                "95% CI Lower": ci_welch_low,
                "95% CI Upper": ci_welch_high,
                "Cohen's d": cohen_d_welch,
            },
        ]
    )

    recommended_p = p_stud if equal_var_assumed else p_welch
    return {
        "test_type": "ttest_independent",
        "group_summary": group_summary,
        "levene_table": levene_table,
        "result_table": result_table,
        "groups": [str(g1_name), str(g2_name)],
        "equal_var_assumed": equal_var_assumed,
        "recommended_p": recommended_p,
        "recommended_stars": p_to_stars(recommended_p),
        "p_student": p_stud,
        "p_welch": p_welch,
        "filtered_df": sub,
    }


def run_paired_ttest(
    df: pd.DataFrame,
    col1: str,
    col2: str,
) -> Dict[str, Any]:
    """Run paired samples t-test with 95% CI of mean difference & Cohen's dz."""
    sub = df[[col1, col2]].dropna()
    n = len(sub)
    if n < 2:
        raise ValueError("成對樣本 t 檢定至少需要 2 對有效配對資料。")

    x1 = sub[col1].to_numpy(dtype=float)
    x2 = sub[col2].to_numpy(dtype=float)
    diff = x1 - x2
    if float(np.std(diff, ddof=1)) == 0.0:
        raise ValueError(f"「{col1} − {col2}」的配對差值完全相同（標準差 SD = 0），無法計算成對樣本 t 檢定。")

    pg_res = pg.ttest(x1, x2, paired=True)
    t_stat = float(pg_res["T"].iloc[0])
    df_val = float(pg_res["dof"].iloc[0])
    p_val = float(pg_res["p-val"].iloc[0])
    ci = pg_res["CI95%"].iloc[0]
    ci_low, ci_high = float(ci[0]), float(ci[1])

    mean_diff = float(np.mean(diff))
    sd_diff = float(np.std(diff, ddof=1))
    sem_diff = float(stats.sem(diff, ddof=1))
    cohen_dz = (mean_diff / sd_diff) if sd_diff > 0 else np.nan

    ci1_low, ci1_high = _mean_ci95(x1)
    ci2_low, ci2_high = _mean_ci95(x2)

    group_summary = pd.DataFrame(
        [
            {
                "時間點 / 條件": col1,
                "N": n,
                "Mean": float(np.mean(x1)),
                "SD": float(np.std(x1, ddof=1)),
                "SEM": float(stats.sem(x1, ddof=1)),
                "95% CI Lower": ci1_low,
                "95% CI Upper": ci1_high,
            },
            {
                "時間點 / 條件": col2,
                "N": n,
                "Mean": float(np.mean(x2)),
                "SD": float(np.std(x2, ddof=1)),
                "SEM": float(stats.sem(x2, ddof=1)),
                "95% CI Lower": ci2_low,
                "95% CI Upper": ci2_high,
            },
        ]
    )

    result_table = pd.DataFrame(
        [
            {
                "檢定方法": "Paired samples t-test",
                "配對比較": f"{col1} − {col2}",
                "N (配對數)": n,
                "t": t_stat,
                "df": df_val,
                "p-value": p_val,
                "p (格式化)": format_p_value(p_val),
                "顯著性": p_to_stars(p_val),
                "Mean Difference": mean_diff,
                "SD (Diff)": sd_diff,
                "SEM (Diff)": sem_diff,
                "95% CI Lower": ci_low,
                "95% CI Upper": ci_high,
                "Cohen's dz": cohen_dz,
            }
        ]
    )

    return {
        "test_type": "ttest_paired",
        "group_summary": group_summary,
        "result_table": result_table,
        "t_stat": t_stat,
        "df": df_val,
        "p_value": p_val,
        "stars": p_to_stars(p_val),
        "cols": [col1, col2],
        "filtered_df": sub,
    }


# ---------------------------------------------------------------------------
# 3. One-way ANOVA + Tukey HSD Post-hoc
# ---------------------------------------------------------------------------

def run_one_way_anova(
    df: pd.DataFrame,
    value_col: str,
    group_col: str,
) -> Dict[str, Any]:
    """
    Run One-way ANOVA (matching SPSS / GraphPad Prism) with:
      - Classic ANOVA table (Between, Within, Total): SS, df, MS, F, p-value, Eta-squared
      - Levene's homogeneity test
      - Group descriptive table (with 95% CI)
      - Tukey HSD Post-hoc pairwise comparison table (Mean Diff, 95% CI, adj p-value, stars)
    """
    sub = df[[value_col, group_col]].dropna().copy()
    sub[group_col] = sub[group_col].astype(str)
    groups = list(dict.fromkeys(sub[group_col].tolist()))
    if len(groups) < 2:
        raise ValueError("單因子變異數分析（One-way ANOVA）至少需要 2 個分組。")

    group_arrays = [sub.loc[sub[group_col] == g, value_col].to_numpy(dtype=float) for g in groups]
    small_groups = [f"{g} (n={len(arr)})" for g, arr in zip(groups, group_arrays) if len(arr) < 2]
    if small_groups:
        raise ValueError(f"One-way ANOVA 每組至少需要 2 筆有效資料，以下分組筆數不足：{', '.join(small_groups)}。")
    if all(float(np.std(arr, ddof=1)) == 0.0 for arr in group_arrays):
        raise ValueError("所有分組的組內變異皆為 0（常數資料），無法計算 F 統計量。")

    # Statsmodels OLS ANOVA table
    clean_tmp = pd.DataFrame({"y": sub[value_col].to_numpy(dtype=float), "g": sub[group_col].to_numpy()})
    model = ols("y ~ C(g)", data=clean_tmp).fit()
    sm_anova = sm.stats.anova_lm(model, typ=2)

    ss_between = float(sm_anova.loc["C(g)", "sum_sq"])
    df_between = int(round(float(sm_anova.loc["C(g)", "df"])))
    ss_within = float(sm_anova.loc["Residual", "sum_sq"])
    df_within = int(round(float(sm_anova.loc["Residual", "df"])))
    ss_total = ss_between + ss_within
    df_total = df_between + df_within

    ms_between = ss_between / df_between
    ms_within = ss_within / df_within
    f_stat = float(sm_anova.loc["C(g)", "F"])
    p_val = float(sm_anova.loc["C(g)", "PR(>F)"])
    eta_sq = (ss_between / ss_total) if ss_total > 0 else np.nan

    # Also compute Levene's test across all groups (center='mean' for SPSS consistency)
    lev_stat, lev_p = stats.levene(*group_arrays, center="mean")

    anova_table = pd.DataFrame(
        [
            {
                "變異來源 (Source)": f"組間 ({group_col})",
                "SS (離均差平方和)": ss_between,
                "df": df_between,
                "MS (均方)": ms_between,
                "F": f_stat,
                "p-value": p_val,
                "p (格式化)": format_p_value(p_val),
                "顯著性": p_to_stars(p_val),
                "η² (Eta-squared)": eta_sq,
            },
            {
                "變異來源 (Source)": "組內 (Within / Residual)",
                "SS (離均差平方和)": ss_within,
                "df": df_within,
                "MS (均方)": ms_within,
                "F": np.nan,
                "p-value": np.nan,
                "p (格式化)": "—",
                "顯著性": "—",
                "η² (Eta-squared)": np.nan,
            },
            {
                "變異來源 (Source)": "總變異 (Total)",
                "SS (離均差平方和)": ss_total,
                "df": df_total,
                "MS (均方)": np.nan,
                "F": np.nan,
                "p-value": np.nan,
                "p (格式化)": "—",
                "顯著性": "—",
                "η² (Eta-squared)": np.nan,
            },
        ]
    )

    levene_table = pd.DataFrame(
        [
            {
                "檢定項目": "Levene's Test (Based on Mean, SPSS 預設)",
                "F": float(lev_stat),
                "df1": df_between,
                "df2": df_within,
                "p-value": float(lev_p),
                "p (格式化)": format_p_value(float(lev_p)),
                "顯著性": p_to_stars(float(lev_p)),
            }
        ]
    )

    # Group descriptive table with 95% CI
    desc_rows = []
    for g, arr in zip(groups, group_arrays):
        ci_low, ci_high = _mean_ci95(arr)
        desc_rows.append(
            {
                "分組": g,
                "N": len(arr),
                "Mean": float(np.mean(arr)),
                "SD": float(np.std(arr, ddof=1)),
                "SEM": float(stats.sem(arr, ddof=1)),
                "95% CI Lower": ci_low,
                "95% CI Upper": ci_high,
            }
        )
    group_summary = pd.DataFrame(desc_rows)

    # Tukey HSD Post-hoc using statsmodels (exact simultaneous 95% CI & p-adj)
    tukey = pairwise_tukeyhsd(endog=clean_tmp["y"], groups=clean_tmp["g"], alpha=0.05)
    tukey_data = tukey._results_table.data
    tukey_df_raw = pd.DataFrame(tukey_data[1:], columns=tukey_data[0])

    # Preserve exact numeric precision from tukey object attributes
    pairs: List[Tuple[str, str]] = []
    g_names = list(tukey.groupsunique)
    for i in range(len(g_names)):
        for j in range(i + 1, len(g_names)):
            pairs.append((str(g_names[i]), str(g_names[j])))

    tukey_rows = []
    for idx, (g1, g2) in enumerate(pairs):
        meandiff = float(tukey.meandiffs[idx])
        p_adj = float(tukey.pvalues[idx])
        ci_low = float(tukey.confint[idx, 0])
        ci_high = float(tukey.confint[idx, 1])
        reject = bool(tukey.reject[idx])
        tukey_rows.append(
            {
                "Group 1": g1,
                "Group 2": g2,
                "Mean Diff (G2 − G1)": meandiff,
                "95% CI Lower": ci_low,
                "95% CI Upper": ci_high,
                "Adj. p-value": p_adj,
                "p (格式化)": format_p_value(p_adj),
                "顯著性": p_to_stars(p_adj),
                "是否顯著 (α=0.05)": "Yes" if reject else "No",
            }
        )
    tukey_table = pd.DataFrame(tukey_rows)

    return {
        "test_type": "anova_one_way",
        "anova_table": anova_table,
        "levene_table": levene_table,
        "group_summary": group_summary,
        "tukey_table": tukey_table,
        "f_stat": f_stat,
        "df_between": df_between,
        "df_within": df_within,
        "p_value": p_val,
        "eta_sq": eta_sq,
        "stars": p_to_stars(p_val),
        "groups": groups,
        "filtered_df": sub,
    }


# ---------------------------------------------------------------------------
# 4. Chi-square Test (+ Yates & Fisher's Exact for 2x2)
# ---------------------------------------------------------------------------

def run_chi_square_test(
    df: pd.DataFrame,
    row_col: str,
    col_col: str,
) -> Dict[str, Any]:
    """
    Run Chi-square test of independence:
      - Observed & Expected contingency tables
      - Pearson Chi-square, df, p-value, Cramér's V
      - For 2x2 tables: additionally compute Yates' continuity correction and
        Fisher's exact test (with Odds Ratio & 95% CI)
    """
    sub = df[[row_col, col_col]].dropna().copy()
    sub[row_col] = sub[row_col].astype(str)
    sub[col_col] = sub[col_col].astype(str)

    observed = pd.crosstab(sub[row_col], sub[col_col])
    if observed.shape[0] < 2 or observed.shape[1] < 2:
        raise ValueError("卡方檢定至少需要 2×2 以上的列聯表（行與列各有至少 2 個類別）。")

    chi2_pearson, p_pearson, dof, expected_arr = stats.chi2_contingency(observed, correction=False)
    expected_df = pd.DataFrame(
        expected_arr,
        index=observed.index,
        columns=observed.columns,
    )

    n_total = int(observed.values.sum())
    min_dim = min(observed.shape) - 1
    cramers_v = float(np.sqrt(chi2_pearson / (n_total * min_dim))) if (n_total * min_dim) > 0 else np.nan

    cells_lt5 = int((expected_arr < 5).sum())
    pct_lt5 = cells_lt5 / expected_arr.size * 100.0
    min_expected = float(expected_arr.min())

    # Add row/col margins for display
    observed_with_margins = observed.copy()
    observed_with_margins["總計 (Row Total)"] = observed_with_margins.sum(axis=1)
    total_row = observed_with_margins.sum(axis=0)
    observed_with_margins.loc["總計 (Col Total)"] = total_row

    result_rows: List[Dict[str, Any]] = [
        {
            "檢定方法": "Pearson Chi-Square",
            "統計量": float(chi2_pearson),
            "df": int(dof),
            "p-value": float(p_pearson),
            "p (格式化)": format_p_value(float(p_pearson)),
            "顯著性": p_to_stars(float(p_pearson)),
            "效果量 / 勝算比 (95% CI)": f"Cramér's V = {cramers_v:.4f}",
        }
    ]

    is_2x2 = observed.shape == (2, 2)
    fisher_or: Optional[float] = None
    fisher_ci: Optional[Tuple[float, float]] = None

    if is_2x2:
        chi2_yates, p_yates, dof_yates, _ = stats.chi2_contingency(observed, correction=True)
        result_rows.append(
            {
                "檢定方法": "Yates' Continuity Correction (2×2)",
                "統計量": float(chi2_yates),
                "df": int(dof_yates),
                "p-value": float(p_yates),
                "p (格式化)": format_p_value(float(p_yates)),
                "顯著性": p_to_stars(float(p_yates)),
                "效果量 / 勝算比 (95% CI)": "—",
            }
        )

        or_val, p_fisher = stats.fisher_exact(observed.values, alternative="two-sided")
        fisher_or = float(or_val)
        # 95% CI of Odds Ratio using scipy.stats.contingency.odds_ratio (sample / Woolf)
        try:
            or_res = stats.contingency.odds_ratio(observed.values, kind="sample")
            ci_obj = or_res.confidence_interval(confidence_level=0.95)
            fisher_ci = (float(ci_obj.low), float(ci_obj.high))
            or_str = f"OR = {fisher_or:.4f} (95% CI: [{fisher_ci[0]:.4f}, {fisher_ci[1]:.4f}])"
        except Exception:
            or_str = f"OR = {fisher_or:.4f}"

        result_rows.append(
            {
                "檢定方法": "Fisher's Exact Test (2×2, Two-sided)",
                "統計量": np.nan,
                "df": np.nan,
                "p-value": float(p_fisher),
                "p (格式化)": format_p_value(float(p_fisher)),
                "顯著性": p_to_stars(float(p_fisher)),
                "效果量 / 勝算比 (95% CI)": or_str,
            }
        )

    result_table = pd.DataFrame(result_rows)
    assumption_note = (
        f"期望值小於 5 的儲存格共 {cells_lt5} 個（佔 {pct_lt5:.1f}%），最小期望值為 {min_expected:.2f}。"
        + (
            " ⚠️ 超過 20% 儲存格期望值 < 5，建議以 Fisher 精確檢定結果為主。"
            if pct_lt5 > 20.0
            else " ✅ 符合 Pearson 卡方檢定期望次數假設。"
        )
    )

    return {
        "test_type": "chi_square",
        "observed_table": observed,
        "observed_with_margins": observed_with_margins,
        "expected_table": expected_df.round(2),
        "result_table": result_table,
        "is_2x2": is_2x2,
        "cramers_v": cramers_v,
        "p_pearson": float(p_pearson),
        "assumption_note": assumption_note,
        "n_total": n_total,
        "filtered_df": sub,
    }


# ---------------------------------------------------------------------------
# 5. Correlation Analysis (Pearson r & Spearman rho)
# ---------------------------------------------------------------------------

def run_correlation(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    method: str = "pearson",
) -> Dict[str, Any]:
    """
    Run Pearson or Spearman correlation with exact 95% confidence interval.

    Uses pingouin.corr (and scipy.stats for cross-verification).
    """
    sub = df[[x_col, y_col]].dropna()
    n = len(sub)
    if n < 3:
        raise ValueError("相關分析至少需要 3 筆有效成對數值資料（才能計算自由度與 95% 信賴區間）。")

    x = sub[x_col].to_numpy(dtype=float)
    y = sub[y_col].to_numpy(dtype=float)
    if float(np.std(x, ddof=1)) == 0.0 or float(np.std(y, ddof=1)) == 0.0:
        raise ValueError(f"變數「{x_col}」或「{y_col}」為常數（SD = 0），無法計算相關係數。")

    method_key = method.lower()
    if method_key not in ("pearson", "spearman"):
        raise ValueError("相關分析方法僅支援 'pearson' 或 'spearman'。")

    pg_res = pg.corr(x, y, method=method_key)
    r_val = float(pg_res["r"].iloc[0])
    p_val = float(pg_res["p-val"].iloc[0])
    ci95 = pg_res["CI95%"].iloc[0]
    ci_low, ci_high = float(ci95[0]), float(ci95[1])

    # Cross-check exact p-value via scipy
    if method_key == "pearson":
        sci_r, sci_p = stats.pearsonr(x, y)
        r_val, p_val = float(sci_r), float(sci_p)
        # Fisher z 95% CI (exact match to Prism & SPSS)
        if abs(r_val) < 1.0 and n > 3:
            z = np.arctanh(r_val)
            se_z = 1.0 / np.sqrt(n - 3)
            z_crit = stats.norm.ppf(0.975)
            ci_low = float(np.tanh(z - z_crit * se_z))
            ci_high = float(np.tanh(z + z_crit * se_z))
        label = "Pearson 積差相關 (r)"
        coeff_symbol = "r"
    else:
        sci_r, sci_p = stats.spearmanr(x, y)
        r_val, p_val = float(sci_r), float(sci_p)
        label = "Spearman 等級相關 (ρ)"
        coeff_symbol = "ρ"

    df_val = n - 2
    r_squared = r_val**2

    # Also compute simple OLS linear regression slope/intercept for reference when Pearson
    linreg = stats.linregress(x, y)

    result_table = pd.DataFrame(
        [
            {
                "相關分析方法": label,
                "變數 X": x_col,
                "變數 Y": y_col,
                "N": n,
                f"相關係數 ({coeff_symbol})": r_val,
                "R²": r_squared,
                "df": df_val,
                "p-value": p_val,
                "p (格式化)": format_p_value(p_val),
                "顯著性": p_to_stars(p_val),
                "95% CI Lower": ci_low,
                "95% CI Upper": ci_high,
            }
        ]
    )

    return {
        "test_type": "correlation",
        "method": method_key,
        "coeff_symbol": coeff_symbol,
        "r": r_val,
        "r_squared": r_squared,
        "df": df_val,
        "p_value": p_val,
        "stars": p_to_stars(p_val),
        "ci_low": ci_low,
        "ci_high": ci_high,
        "slope": float(linreg.slope),
        "intercept": float(linreg.intercept),
        "n": n,
        "result_table": result_table,
        "filtered_df": sub,
    }
