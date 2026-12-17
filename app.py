"""ClarityBio Studio｜生統視覺化工作站 — Full-Bleed Liquid Glass Hero & Biostatistics Workstation."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Tuple

_APP_ROOT = str(Path(__file__).resolve().parent)
if _APP_ROOT not in sys.path:
    sys.path.insert(0, _APP_ROOT)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from modules.data_handler import (
    COLUMN_TYPE_CATEGORICAL,
    COLUMN_TYPE_NUMERIC,
    apply_column_types,
    get_excel_sheet_names,
    handle_missing_values,
    infer_column_types,
    load_dataframe,
    summarize_dataframe,
)
from modules.data_validator import (
    audit_analysis_assumptions,
    audit_dataset,
    auto_clean_dataframe,
)
from modules.liquid_lens_intro import render_liquid_glass_hero_intro
from modules.plot_engine import (
    FONT_OPTIONS,
    PALETTE_OPTIONS,
    PlotConfig,
    create_publication_figure,
    export_figure_bytes,
    get_available_chart_types,
)
from modules.stats_engine import (
    format_p_value,
    run_chi_square_test,
    run_correlation,
    run_descriptive_stats,
    run_independent_ttest,
    run_one_sample_ttest,
    run_one_way_anova,
    run_paired_ttest,
)
from modules.ui_theme import (
    inject_fullbleed_intro_css,
    inject_glassmorphism_theme,
    load_hero_image_b64,
    render_audit_summary_banner,
    render_glass_stat_table,
    render_inline_brand,
    render_kpi_cards,
    render_paper_figure_frame,
    render_significance_badge,
)

PROJECT_ROOT = Path(__file__).resolve().parent
HERO_IMAGE_PATH = PROJECT_ROOT / "hero_stickers.jpg"
SAMPLE_CSV_PATH = PROJECT_ROOT / "sample_data" / "sample_biostat_data.csv"


def _parse_optional_float(raw: str) -> Tuple[Optional[float], Optional[str]]:
    """Parse an optional float string; return (value_or_None, error_msg_or_None)."""
    text = raw.strip()
    if not text:
        return (None, None)
    try:
        return (float(text), None)
    except ValueError:
        return (None, f"「{text}」不是有效的數值")


def _extract_significance_banner(
    active_test_type: str,
    stats_result: Dict[str, Any],
) -> Tuple[Optional[bool], str, str]:
    """Build (is_significant, badge_headline, detail_html) for the active statistical test."""
    if active_test_type == "descriptive":
        n_total = stats_result.get("n_total", 0)
        return (
            None,
            f"Descriptive Summary · N = {n_total}",
            "已依無偏估計 <code>ddof=1</code> 計算 Mean、SD、SEM、95% CI 與 IQR。",
        )

    if active_test_type == "ttest_one_sample":
        p_val = float(stats_result["p_value"])
        stars = stats_result["stars"]
        is_sig = p_val < 0.05
        headline = f"Significant · p = {format_p_value(p_val)} ({stars})" if is_sig else f"Not Significant · p = {format_p_value(p_val)} (ns)"
        detail = (
            f"<code>t({int(stats_result['df'])}) = {stats_result['t_stat']:.3f}</code> · "
            f"<code>Cohen's d = {stats_result['cohen_d']:.3f}</code>"
        )
        return (is_sig, headline, detail)

    if active_test_type == "ttest_independent":
        p_val = float(stats_result["recommended_p"])
        stars = stats_result["recommended_stars"]
        is_sig = p_val < 0.05
        method = "Student's t" if stats_result.get("equal_var_assumed") else "Welch's t"
        headline = f"Significant ({method}) · p = {format_p_value(p_val)} ({stars})" if is_sig else f"Not Significant ({method}) · p = {format_p_value(p_val)} (ns)"
        row_idx = 0 if stats_result.get("equal_var_assumed") else 1
        row = stats_result["result_table"].iloc[row_idx]
        cohen_d = float(row["Cohen's d"])
        detail = (
            f"Levene 建議 <code>{method}</code> · "
            f"<code>t({row['df']:.2f}) = {row['t']:.3f}</code> · "
            f"<code>Cohen's d = {cohen_d:.3f}</code>"
        )
        return (is_sig, headline, detail)

    if active_test_type == "ttest_paired":
        p_val = float(stats_result["p_value"])
        stars = stats_result["stars"]
        is_sig = p_val < 0.05
        headline = f"Significant · p = {format_p_value(p_val)} ({stars})" if is_sig else f"Not Significant · p = {format_p_value(p_val)} (ns)"
        row = stats_result["result_table"].iloc[0]
        cohen_dz = float(row["Cohen's dz"])
        detail = (
            f"<code>t({int(stats_result['df'])}) = {stats_result['t_stat']:.3f}</code> · "
            f"<code>Cohen's dz = {cohen_dz:.3f}</code>"
        )
        return (is_sig, headline, detail)

    if active_test_type == "anova_one_way":
        p_val = float(stats_result["p_value"])
        stars = stats_result["stars"]
        is_sig = p_val < 0.05
        tukey_sig = int((stats_result["tukey_table"]["是否顯著 (α=0.05)"] == "Yes").sum())
        headline = f"Significant ANOVA · p = {format_p_value(p_val)} ({stars})" if is_sig else f"Not Significant · p = {format_p_value(p_val)} (ns)"
        detail = (
            f"<code>F({stats_result['df_between']}, {stats_result['df_within']}) = {stats_result['f_stat']:.3f}</code> · "
            f"<code>η² = {stats_result['eta_sq']:.3f}</code> · Tukey 顯著配對 <code>{tukey_sig}</code> 組"
        )
        return (is_sig, headline, detail)

    if active_test_type == "chi_square":
        p_val = float(stats_result["p_pearson"])
        is_sig = p_val < 0.05
        res_tbl = stats_result["result_table"]
        chi_stat = float(res_tbl["統計量"].iloc[0])
        dof = int(res_tbl["df"].iloc[0])
        stars = res_tbl["顯著性"].iloc[0]
        headline = f"Significant Chi-square · p = {format_p_value(p_val)} ({stars})" if is_sig else f"Not Significant · p = {format_p_value(p_val)} (ns)"
        extra = ""
        if stats_result.get("is_2x2"):
            fisher_p = float(res_tbl["p-value"].iloc[2])
            extra = f" · Fisher's <code>p = {format_p_value(fisher_p)}</code>"
        detail = (
            f"<code>χ²({dof}) = {chi_stat:.3f}</code> · "
            f"<code>Cramér's V = {stats_result['cramers_v']:.3f}</code>{extra}"
        )
        return (is_sig, headline, detail)

    # correlation
    p_val = float(stats_result["p_value"])
    stars = stats_result["stars"]
    is_sig = p_val < 0.05
    sym = stats_result["coeff_symbol"]
    headline = f"Significant Correlation · p = {format_p_value(p_val)} ({stars})" if is_sig else f"Not Significant · p = {format_p_value(p_val)} (ns)"
    detail = (
        f"<code>{sym} = {stats_result['r']:.3f}</code> · "
        f"95% CI <code>[{stats_result['ci_low']:.3f}, {stats_result['ci_high']:.3f}]</code> · "
        f"<code>R² = {stats_result['r_squared']:.3f}</code>"
    )
    return (is_sig, headline, detail)


def _activate_sample_dataset(preset_test: Optional[str] = None) -> None:
    """Load the built-in biomedical sample CSV into session_state."""
    if SAMPLE_CSV_PATH.exists():
        for k in ("cleaned_df_key", "cleaned_df_override", "last_clean_log"):
            st.session_state.pop(k, None)
        st.session_state["data_bytes"] = SAMPLE_CSV_PATH.read_bytes()
        st.session_state["data_name"] = "sample_biostat_data.csv（範例）"
        st.session_state["data_sheet"] = None
        st.session_state["data_is_sample"] = True
        if preset_test == "anova":
            st.session_state["selected_test_group"] = "anova_one_way"
            st.session_state["anova_val"] = "SBP_Post"
            st.session_state["anova_grp"] = "Treatment"
        elif preset_test == "correlation":
            st.session_state["selected_test_group"] = "correlation"
            st.session_state["corr_x"] = "BMI"
            st.session_state["corr_y"] = "CRP_mgL"
        elif preset_test == "chisquare":
            st.session_state["selected_test_group"] = "chi_square"
            st.session_state["chi_row"] = "Arm_Binary"
            st.session_state["chi_col"] = "Response"


def _clear_dataset() -> None:
    """Clear stored dataset from session_state."""
    for key in (
        "data_bytes",
        "data_name",
        "data_sheet",
        "data_is_sample",
        "active_dataset_key",
        "col_types",
        "cleaned_df_key",
        "cleaned_df_override",
        "last_clean_log",
    ):
        st.session_state.pop(key, None)


def _load_active_dataframe() -> Tuple[Optional[pd.DataFrame], str, str]:
    """Load the persisted DataFrame (or its auto-cleaned override) from session_state."""
    data_bytes = st.session_state.get("data_bytes")
    data_name = st.session_state.get("data_name", "")
    data_sheet = st.session_state.get("data_sheet")
    if not data_bytes or not data_name:
        return (None, "", "")

    dataset_key = f"{data_name}::{data_sheet or ''}"
    if st.session_state.get("cleaned_df_key") == dataset_key and isinstance(
        st.session_state.get("cleaned_df_override"), pd.DataFrame
    ):
        df = st.session_state["cleaned_df_override"]
    else:
        real_name = "sample_biostat_data.csv" if st.session_state.get("data_is_sample") else data_name
        df = load_dataframe(data_bytes, real_name, sheet_name=data_sheet)

    if st.session_state.get("active_dataset_key") != dataset_key:
        st.session_state["active_dataset_key"] = dataset_key
        st.session_state["col_types"] = infer_column_types(df)
        st.session_state.pop("last_clean_log", None)
    return (df, dataset_key, data_name)


def _render_data_audit_panel(
    raw_df: pd.DataFrame,
    col_types: Dict[str, str],
    dataset_key: str,
    btn_key_prefix: str,
) -> Dict[str, Any]:
    """Render structured data quality & format error diagnostics + one-click auto-cleaner."""
    audit = audit_dataset(raw_df, col_types)
    render_audit_summary_banner(
        error_count=audit["error_count"],
        warning_count=audit["warning_count"],
        info_count=audit["info_count"],
    )

    if st.session_state.get("last_clean_log"):
        log_items = "；".join(st.session_state["last_clean_log"])
        st.success(f"已套用一鍵格式清理：{log_items}")

    if not audit["issues_df"].empty:
        render_glass_stat_table(audit["issues_df"], title="偵測到的數據錯誤與格式問題明細")
        if audit["auto_fixable_count"] > 0:
            if st.button(
                f"一鍵自動修復可清理格式問題（{audit['auto_fixable_count']} 項）",
                type="primary",
                key=f"{btn_key_prefix}_auto_clean",
            ):
                cleaned_df, changelog = auto_clean_dataframe(raw_df, col_types)
                st.session_state["cleaned_df_key"] = dataset_key
                st.session_state["cleaned_df_override"] = cleaned_df
                st.session_state["col_types"] = infer_column_types(cleaned_df)
                st.session_state["last_clean_log"] = changelog or ["資料格式已完成標準化檢核"]
                st.rerun()

    return audit


# =============================================================================
# VIEW 1: Full-Bleed Liquid Glass Magnifying-Sphere over hero_stickers.jpg
# =============================================================================
def _render_intro_page() -> None:
    inject_fullbleed_intro_css()
    hero_b64 = load_hero_image_b64(str(HERO_IMAGE_PATH)) if HERO_IMAGE_PATH.exists() else ""
    render_liquid_glass_hero_intro(hero_b64)

    # Hidden off-screen Streamlit trigger buttons clicked via JS when user clicks
    # any sticker on hero_stickers.jpg through the Liquid Glass magnifying sphere.
    if st.button("NAV_TRIGGER_UPLOAD", key="nav_trigger_upload"):
        st.session_state["page"] = "upload"
        st.rerun()
    if st.button("NAV_TRIGGER_SAMPLE", key="nav_trigger_sample"):
        _activate_sample_dataset()
        st.session_state["page"] = "studio"
        st.rerun()
    if st.button("NAV_TRIGGER_ANOVA", key="nav_trigger_anova"):
        _activate_sample_dataset(preset_test="anova")
        st.session_state["page"] = "studio"
        st.rerun()
    if st.button("NAV_TRIGGER_CORRELATION", key="nav_trigger_correlation"):
        _activate_sample_dataset(preset_test="correlation")
        st.session_state["page"] = "studio"
        st.rerun()
    if st.button("NAV_TRIGGER_CHISQUARE", key="nav_trigger_chisquare"):
        _activate_sample_dataset(preset_test="chisquare")
        st.session_state["page"] = "studio"
        st.rerun()


# =============================================================================
# VIEW 2: Dark Frosted Glass Upload & Data Preprocessing Page
# =============================================================================
def _render_upload_page() -> None:
    st.markdown(
        """
        <style>
        section[data-testid="stSidebar"], [data-testid="collapsedControl"] {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    nav_l, nav_sp, nav_r = st.columns([0.22, 0.44, 0.34], vertical_alignment="center")
    with nav_l:
        if st.button("← 返回上一頁", key="upload_back_intro", width="stretch"):
            st.session_state["page"] = "intro"
            st.rerun()
    with nav_r:
        render_inline_brand("01 上傳原始資料與前處理")

    st.markdown(
        """
        <div class="cb-page-heading">
            <h2>上傳原始實驗資料</h2>
            <p>支援 .csv、.xlsx 與 .xls 檔案；系統將自動辨識數值與類別欄位並統計缺失值，您可於下方自由修正型態。</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        up_col, opt_col = st.columns([0.66, 0.34], gap="large")
        with up_col:
            uploaded = st.file_uploader(
                "拖曳或點選上傳資料檔（CSV / XLSX / XLS）",
                type=["csv", "xlsx", "xls"],
                key="main_file_uploader",
                help="支援 UTF-8 / Big5 編碼 CSV，以及單一或多工作表 Excel 活頁簿。",
            )
            if uploaded is not None:
                f_bytes = uploaded.getvalue()
                f_name = uploaded.name
                st.session_state["data_bytes"] = f_bytes
                st.session_state["data_name"] = f_name
                st.session_state["data_is_sample"] = False
                if f_name.lower().endswith((".xlsx", ".xls")):
                    try:
                        sheets = get_excel_sheet_names(f_bytes, f_name)
                        if st.session_state.get("data_sheet") not in sheets:
                            st.session_state["data_sheet"] = sheets[0]
                    except Exception as exc:
                        st.error(f"讀取 Excel 工作表清單失敗：{exc}")
                        return
                else:
                    st.session_state["data_sheet"] = None

        with opt_col:
            st.markdown('<div class="cb-table-caption" style="margin-top:0;">快速開始</div>', unsafe_allow_html=True)
            if st.button("載入內建範例資料", type="primary", width="stretch", key="upload_load_sample"):
                _activate_sample_dataset()
                st.rerun()
            st.write("")
            if st.session_state.get("data_bytes") is not None:
                if st.button("清除目前資料", width="stretch", key="upload_clear_data"):
                    _clear_dataset()
                    st.rerun()

        # Multi-sheet selector
        cur_name = st.session_state.get("data_name", "")
        cur_bytes = st.session_state.get("data_bytes")
        if cur_bytes and not st.session_state.get("data_is_sample") and cur_name.lower().endswith((".xlsx", ".xls")):
            try:
                sheets = get_excel_sheet_names(cur_bytes, cur_name)
                if len(sheets) > 1:
                    cur_sheet = st.session_state.get("data_sheet", sheets[0])
                    idx = sheets.index(cur_sheet) if cur_sheet in sheets else 0
                    chosen_sheet = st.selectbox(
                        f"選擇 Excel 工作表（共 {len(sheets)} 個）",
                        options=sheets,
                        index=idx,
                        key="upload_sheet_selector",
                    )
                    st.session_state["data_sheet"] = chosen_sheet
                else:
                    st.caption(f"目前工作表：`{sheets[0]}`")
            except Exception as exc:
                st.error(f"讀取工作表失敗：{exc}")
                return

    try:
        raw_df, dataset_key, display_name = _load_active_dataframe()
    except Exception as exc:
        st.error(f"讀取資料失敗：{exc}")
        return

    if raw_df is not None and not raw_df.empty:
        col_types: Dict[str, str] = st.session_state["col_types"]
        n_num = sum(1 for v in col_types.values() if v == COLUMN_TYPE_NUMERIC)
        n_cat = sum(1 for v in col_types.values() if v == COLUMN_TYPE_CATEGORICAL)
        total_na = int(raw_df.isna().sum().sum())

        render_kpi_cards(
            total_rows=len(raw_df),
            included_n=raw_df.shape[1],
            excluded_na=total_na,
            test_label=f"{n_num} Numeric / {n_cat} Cat",
            na_strategy_note=display_name,
        )

        with st.container(border=True):
            tab_audit, tab_schema, tab_preview = st.tabs(
                ["資料品質與格式診斷", "欄位型態辨識與手動修正", "原始資料預覽"]
            )
            with tab_audit:
                _render_data_audit_panel(raw_df, col_types, dataset_key, btn_key_prefix="upload")

            with tab_schema:
                st.caption("直接點擊「判定型態」下拉選單即可切換 `Numeric`（連續數值）或 `Categorical`（類別變數）。")
                summary_df = summarize_dataframe(raw_df, col_types)
                edited_summary = st.data_editor(
                    summary_df,
                    width="stretch",
                    hide_index=True,
                    disabled=["欄位名稱", "有效筆數 (Valid N)", "缺失值數量 (Missing)", "缺失比例 (%)", "不重複值數量"],
                    column_config={
                        "判定型態": st.column_config.SelectboxColumn(
                            "判定型態（可手動修正）",
                            options=[COLUMN_TYPE_NUMERIC, COLUMN_TYPE_CATEGORICAL],
                            required=True,
                        ),
                    },
                    key=f"upload_schema_editor_{dataset_key}",
                )
                updated_types = dict(zip(edited_summary["欄位名稱"], edited_summary["判定型態"]))
                if updated_types != col_types:
                    st.session_state["col_types"] = updated_types
                    st.rerun()

            with tab_preview:
                st.dataframe(raw_df, width="stretch", height=300)

        b_left, b_sp, b_right = st.columns([0.24, 0.44, 0.32], gap="medium")
        with b_left:
            if st.button("← 返回開場畫面", key="upload_bottom_back", width="stretch"):
                st.session_state["page"] = "intro"
                st.rerun()
        with b_right:
            if st.button("進入統計分析與繪圖 →", type="primary", key="upload_go_studio", width="stretch"):
                st.session_state["page"] = "studio"
                st.rerun()


# =============================================================================
# VIEW 3: Biostatistics & Publication-Ready Plotting Studio
# =============================================================================
def _render_studio_page() -> None:
    with st.sidebar:
        render_inline_brand("生統視覺化工作站")
        st.divider()

        st.markdown(
            '<div class="cb-panel-title"><span>資料來源</span><span class="cb-panel-kicker">01</span></div>',
            unsafe_allow_html=True,
        )
        sb_upload = st.file_uploader(
            "更換資料檔（CSV / XLSX / XLS）",
            type=["csv", "xlsx", "xls"],
            key="sidebar_file_uploader",
        )
        if sb_upload is not None:
            f_bytes = sb_upload.getvalue()
            f_name = sb_upload.name
            if f_bytes != st.session_state.get("data_bytes") or f_name != st.session_state.get("data_name"):
                st.session_state["data_bytes"] = f_bytes
                st.session_state["data_name"] = f_name
                st.session_state["data_is_sample"] = False
                if f_name.lower().endswith((".xlsx", ".xls")):
                    try:
                        sheets = get_excel_sheet_names(f_bytes, f_name)
                        st.session_state["data_sheet"] = sheets[0]
                    except Exception:
                        st.session_state["data_sheet"] = None
                else:
                    st.session_state["data_sheet"] = None

        cur_name = st.session_state.get("data_name", "")
        cur_bytes = st.session_state.get("data_bytes")
        if cur_bytes and not st.session_state.get("data_is_sample") and cur_name.lower().endswith((".xlsx", ".xls")):
            try:
                sheets = get_excel_sheet_names(cur_bytes, cur_name)
                if len(sheets) > 1:
                    cur_sheet = st.session_state.get("data_sheet", sheets[0])
                    idx = sheets.index(cur_sheet) if cur_sheet in sheets else 0
                    chosen = st.selectbox("Excel 工作表", options=sheets, index=idx, key="studio_sheet_selector")
                    st.session_state["data_sheet"] = chosen
            except Exception as exc:
                st.error(f"讀取工作表失敗：{exc}")

        raw_df: Optional[pd.DataFrame] = None
        dataset_key = ""
        display_name = ""
        try:
            raw_df, dataset_key, display_name = _load_active_dataframe()
        except Exception as exc:
            st.error(f"讀取資料失敗：{exc}")
            return

        if raw_df is not None and not raw_df.empty:
            cur_types = st.session_state["col_types"]
            n_num = sum(1 for v in cur_types.values() if v == COLUMN_TYPE_NUMERIC)
            n_cat = sum(1 for v in cur_types.values() if v == COLUMN_TYPE_CATEGORICAL)
            total_na = int(raw_df.isna().sum().sum())
            st.markdown(
                f"""
                <div class="cb-sidebar-meta">
                    <div><strong>檔案</strong> · <span class="cb-mono">{display_name}</span></div>
                    <div><strong>維度</strong> · <span class="cb-mono">{len(raw_df):,} 列 × {raw_df.shape[1]} 欄</span></div>
                    <div><strong>欄位</strong> · <span class="cb-mono">{n_num} Numeric / {n_cat} Cat</span></div>
                    <div><strong>缺失值</strong> · <span class="cb-mono">{total_na:,}</span></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.write("")
        if st.button("← 返回資料上傳頁", width="stretch", key="sb_back_upload"):
            st.session_state["page"] = "upload"
            st.rerun()
        if st.button("返回開場放大鏡", width="stretch", key="sb_back_intro"):
            st.session_state["page"] = "intro"
            st.rerun()

    if raw_df is None or raw_df.empty:
        st.session_state["page"] = "upload"
        st.rerun()
        return

    # Minimalist top Back-navigation row (no stiff banner strip, zero text overlap)
    top_b1, top_b2, top_sp = st.columns([0.24, 0.22, 0.54], gap="medium", vertical_alignment="center")
    with top_b1:
        if st.button("← 返回上一頁（資料上傳）", key="studio_top_back_upload", width="stretch"):
            st.session_state["page"] = "upload"
            st.rerun()
    with top_b2:
        if st.button("返回開場放大鏡", key="studio_top_back_intro", width="stretch"):
            st.session_state["page"] = "intro"
            st.rerun()

    kpi_slot = st.empty()

    col_types: Dict[str, str] = st.session_state["col_types"]
    typed_df = apply_column_types(raw_df, col_types)
    numeric_cols = [c for c in typed_df.columns if col_types.get(c) == COLUMN_TYPE_NUMERIC]
    categorical_cols = [c for c in typed_df.columns if col_types.get(c) == COLUMN_TYPE_CATEGORICAL]

    left_col, right_col = st.columns([0.36, 0.64], gap="large")

    stats_result: Optional[Dict[str, Any]] = None
    processed_df: Optional[pd.DataFrame] = None
    na_info: Optional[Dict[str, Any]] = None
    active_test_type: str = ""
    active_test_short_name: str = ""
    plot_kwargs: Dict[str, Any] = {}
    default_title = ""
    default_xlabel = ""
    default_ylabel = ""
    default_legend_title = ""
    analysis_error: Optional[str] = None
    analysis_notice: Optional[str] = None

    na_strategy_short = {
        "drop": "成對刪除 (Drop NA)",
        "mean": "平均數填補 (Mean)",
        "median": "中位數填補 (Median)",
        "mode": "眾數填補 (Mode)",
    }

    with left_col:
        with st.container(border=True):
            st.markdown(
                '<div class="cb-panel-title"><span>02 統計檢定與前處理</span><span class="cb-panel-kicker">STATS</span></div>',
                unsafe_allow_html=True,
            )

            test_options = {
                "descriptive": "1. 描述性統計 (Descriptive)",
                "ttest": "2. t 檢定 (One-sample / Indep. / Paired)",
                "anova_one_way": "3. 單因子變異數分析 (One-way ANOVA)",
                "chi_square": "4. 卡方檢定 (Chi-square / Fisher)",
                "correlation": "5. 相關分析 (Pearson / Spearman)",
            }
            selected_test_group = st.selectbox(
                "選擇統計檢定方法",
                options=list(test_options.keys()),
                format_func=lambda k: test_options[k],
                key="selected_test_group",
            )

            na_strategy = st.selectbox(
                "缺失值處理策略（套用於選用欄位）",
                options=list(na_strategy_short.keys()),
                format_func=lambda k: na_strategy_short[k],
                key="na_strategy",
            )

            try:
                if selected_test_group == "descriptive":
                    active_test_type = "descriptive"
                    active_test_short_name = "Descriptive Statistics"
                    if not numeric_cols:
                        analysis_notice = "目前資料沒有連續型數值欄位（Numeric），請於右側「資料預覽與前處理」分頁修正型態。"
                    else:
                        val_col = st.selectbox("數值變數 (Numeric)", options=numeric_cols, key="desc_val")
                        grp_opt = ["（不分組 / Overall）"] + categorical_cols
                        grp_choice = st.selectbox("分組變數（選填，Categorical）", options=grp_opt, key="desc_grp")
                        grp_col = None if grp_choice == "（不分組 / Overall）" else grp_choice

                        selected_cols = [val_col] + ([grp_col] if grp_col else [])
                        processed_df, na_info = handle_missing_values(typed_df, selected_cols, col_types, na_strategy)
                        stats_result = run_descriptive_stats(processed_df, val_col, grp_col)
                        plot_kwargs = {"value_col": val_col, "group_col": grp_col}
                        default_title = f"{val_col} by {grp_col}" if grp_col else f"Distribution of {val_col}"
                        default_xlabel = grp_col if grp_col else val_col
                        default_ylabel = val_col if grp_col else "Count / Density"

                elif selected_test_group == "ttest":
                    ttest_sub = st.radio(
                        "t 檢定子類型",
                        options=["ttest_one_sample", "ttest_independent", "ttest_paired"],
                        format_func=lambda k: {
                            "ttest_one_sample": "單一樣本 (One-sample)",
                            "ttest_independent": "獨立樣本 (Independent)",
                            "ttest_paired": "成對樣本 (Paired)",
                        }[k],
                        key="ttest_subtype",
                    )
                    active_test_type = ttest_sub

                    if ttest_sub == "ttest_one_sample":
                        active_test_short_name = "One-sample t-test"
                        if not numeric_cols:
                            analysis_notice = "需要至少 1 個連續型數值欄位（Numeric）。"
                        else:
                            val_col = st.selectbox("檢定變數 (Numeric)", options=numeric_cols, key="t1_val")
                            popmean = st.number_input("檢定基準值 (Test Value, μ₀)", value=0.0, step=1.0, format="%.4f", key="t1_mu")
                            processed_df, na_info = handle_missing_values(typed_df, [val_col], col_types, na_strategy)
                            stats_result = run_one_sample_ttest(processed_df, val_col, popmean=float(popmean))
                            plot_kwargs = {"value_col": val_col}
                            default_title = f"One-sample t-test: {val_col} vs {popmean:g}"
                            default_xlabel = ""
                            default_ylabel = val_col

                    elif ttest_sub == "ttest_independent":
                        active_test_short_name = "Independent t-test"
                        if not numeric_cols or not categorical_cols:
                            analysis_notice = "獨立樣本 t 檢定需要至少 1 個數值欄位與 1 個類別欄位。"
                        else:
                            val_col = st.selectbox("依變數 / 數值變數 (Numeric)", options=numeric_cols, key="ti_val")
                            grp_col = st.selectbox("分組變數 (Categorical)", options=categorical_cols, key="ti_grp")
                            avail_groups = list(dict.fromkeys(typed_df[grp_col].dropna().astype(str).tolist()))
                            chosen_groups: Optional[List[str]] = None
                            if len(avail_groups) > 2:
                                chosen_groups = st.multiselect(
                                    f"「{grp_col}」共 {len(avail_groups)} 組，請任選 2 組比較：",
                                    options=avail_groups,
                                    default=avail_groups[:2],
                                    max_selections=2,
                                    key="ti_two_groups",
                                )
                                if len(chosen_groups) != 2:
                                    analysis_notice = "請於左側選擇剛好 2 個分組以執行獨立樣本 t 檢定。"
                            elif len(avail_groups) < 2:
                                analysis_notice = f"分組欄位「{grp_col}」有效類別少於 2 組。"
                            else:
                                chosen_groups = avail_groups

                            if analysis_notice is None and chosen_groups is not None:
                                scoped_df = typed_df[typed_df[grp_col].isna() | typed_df[grp_col].isin(chosen_groups)]
                                processed_df, na_info = handle_missing_values(scoped_df, [val_col, grp_col], col_types, na_strategy)
                                stats_result = run_independent_ttest(processed_df, val_col, grp_col, selected_groups=chosen_groups)
                                plot_kwargs = {"value_col": val_col, "group_col": grp_col}
                                default_title = f"{val_col} by {grp_col}"
                                default_xlabel = grp_col
                                default_ylabel = val_col

                    else:  # paired
                        active_test_short_name = "Paired t-test"
                        if len(numeric_cols) < 2:
                            analysis_notice = "成對樣本 t 檢定需要至少 2 個連續型數值欄位（Numeric）。"
                        else:
                            col1 = st.selectbox("配對變數 1（如前測 Pre）", options=numeric_cols, index=0, key="tp_c1")
                            col2_opts = [c for c in numeric_cols if c != col1]
                            col2 = st.selectbox("配對變數 2（如後測 Post）", options=col2_opts, index=0, key="tp_c2")
                            processed_df, na_info = handle_missing_values(typed_df, [col1, col2], col_types, na_strategy)
                            stats_result = run_paired_ttest(processed_df, col1, col2)
                            plot_kwargs = {"paired_cols": [col1, col2]}
                            default_title = f"Paired Comparison: {col1} vs {col2}"
                            default_xlabel = "Condition"
                            default_ylabel = "Value"

                elif selected_test_group == "anova_one_way":
                    active_test_type = "anova_one_way"
                    active_test_short_name = "One-way ANOVA + Tukey"
                    if not numeric_cols or not categorical_cols:
                        analysis_notice = "單因子變異數分析需要至少 1 個數值欄位與 1 個類別欄位。"
                    else:
                        val_col = st.selectbox("依變數 / 數值變數 (Numeric)", options=numeric_cols, key="anova_val")
                        grp_col = st.selectbox("因子 / 分組變數 (Categorical)", options=categorical_cols, key="anova_grp")
                        processed_df, na_info = handle_missing_values(typed_df, [val_col, grp_col], col_types, na_strategy)
                        stats_result = run_one_way_anova(processed_df, val_col, grp_col)
                        plot_kwargs = {"value_col": val_col, "group_col": grp_col}
                        default_title = f"One-way ANOVA: {val_col} across {grp_col}"
                        default_xlabel = grp_col
                        default_ylabel = val_col

                elif selected_test_group == "chi_square":
                    active_test_type = "chi_square"
                    active_test_short_name = "Chi-square / Fisher's Exact"
                    if len(categorical_cols) < 2:
                        analysis_notice = "卡方檢定需要至少 2 個類別型欄位（Categorical）。"
                    else:
                        row_col = st.selectbox("列變數 (Row, Categorical)", options=categorical_cols, index=0, key="chi_row")
                        col_opts = [c for c in categorical_cols if c != row_col]
                        col_col = st.selectbox("欄變數 (Column, Categorical)", options=col_opts, index=0, key="chi_col")
                        processed_df, na_info = handle_missing_values(typed_df, [row_col, col_col], col_types, na_strategy)
                        stats_result = run_chi_square_test(processed_df, row_col, col_col)
                        plot_kwargs = {}
                        default_title = f"{row_col} vs {col_col}"
                        default_xlabel = row_col
                        default_ylabel = "Count"
                        default_legend_title = col_col

                elif selected_test_group == "correlation":
                    active_test_type = "correlation"
                    if len(numeric_cols) < 2:
                        active_test_short_name = "Correlation"
                        analysis_notice = "相關分析需要至少 2 個連續型數值欄位（Numeric）。"
                    else:
                        x_col = st.selectbox("變數 X (Numeric)", options=numeric_cols, index=0, key="corr_x")
                        y_opts = [c for c in numeric_cols if c != x_col]
                        y_col = st.selectbox("變數 Y (Numeric)", options=y_opts, index=0, key="corr_y")
                        corr_method = st.selectbox(
                            "相關係數方法",
                            options=["pearson", "spearman"],
                            format_func=lambda m: "Pearson 積差相關 (r)" if m == "pearson" else "Spearman 等級相關 (ρ)",
                            key="corr_method",
                        )
                        active_test_short_name = "Pearson Correlation" if corr_method == "pearson" else "Spearman Correlation"
                        processed_df, na_info = handle_missing_values(typed_df, [x_col, y_col], col_types, na_strategy)
                        stats_result = run_correlation(processed_df, x_col, y_col, method=corr_method)
                        plot_kwargs = {"x_col": x_col, "y_col": y_col}
                        default_title = f"{'Pearson' if corr_method == 'pearson' else 'Spearman'} Correlation: {x_col} vs {y_col}"
                        default_xlabel = x_col
                        default_ylabel = y_col

            except Exception as exc:
                analysis_error = str(exc)

        plot_cfg: Optional[PlotConfig] = None
        if stats_result is not None and processed_df is not None:
            has_group = bool(plot_kwargs.get("group_col"))
            avail_charts = get_available_chart_types(active_test_type, has_group=has_group)

            with st.container(border=True):
                st.markdown(
                    '<div class="cb-panel-title"><span>03 圖表微調面板</span><span class="cb-panel-kicker">SEABORN</span></div>',
                    unsafe_allow_html=True,
                )

                with st.expander("圖表類型與誤差線", expanded=True):
                    chart_type = st.selectbox(
                        "圖表類型（依檢定自動對應）",
                        options=avail_charts,
                        key=f"chart_type_{active_test_type}_{has_group}",
                    )
                    error_bar = "SD"
                    if chart_type in ("Bar + Error Bar", "Paired Dot-Line Plot"):
                        error_bar = st.radio(
                            "誤差線類型 (Error Bar)",
                            options=["SD", "SEM", "95% CI"],
                            horizontal=True,
                            key="plot_error_bar",
                        )
                    show_points = True
                    if chart_type in ("Bar + Error Bar", "Boxplot + Stripplot", "Violin + Stripplot"):
                        show_points = st.checkbox("疊加個別樣本散佈點 (Stripplot)", value=True, key="plot_show_points")
                    show_sig = True
                    if active_test_type in (
                        "ttest_one_sample",
                        "ttest_independent",
                        "ttest_paired",
                        "anova_one_way",
                        "correlation",
                    ):
                        show_sig = st.checkbox("於圖面標註顯著性 / 統計值", value=True, key="plot_show_sig")

                    pc1, pc2 = st.columns(2)
                    with pc1:
                        point_size = st.slider("資料點大小", 2.0, 12.0, 5.0, 0.5, key="plot_pt_size")
                        bar_width = st.slider("長條 / 箱體寬度", 0.25, 0.85, 0.56, 0.02, key="plot_bar_w")
                    with pc2:
                        point_alpha = st.slider("資料點透明度", 0.20, 1.00, 0.75, 0.05, key="plot_pt_alpha")
                        capsize = st.slider("誤差線端帽寬度", 0.00, 0.35, 0.14, 0.02, key="plot_capsize")

                with st.expander("字型與字級控制", expanded=False):
                    font_family = st.selectbox(
                        "圖表字型家族（內建中英文安全備援）",
                        options=FONT_OPTIONS,
                        index=0,
                        key="plot_font_family",
                    )
                    fc1, fc2 = st.columns(2)
                    with fc1:
                        title_size = st.slider("標題字級 (pt)", 8.0, 26.0, 14.0, 0.5, key="plot_title_sz")
                        tick_size = st.slider("刻度字級 (pt)", 6.0, 20.0, 10.5, 0.5, key="plot_tick_sz")
                    with fc2:
                        axis_label_size = st.slider("X/Y 軸標題字級 (pt)", 8.0, 24.0, 12.0, 0.5, key="plot_axis_sz")
                        legend_size = st.slider("圖例字級 (pt)", 6.0, 20.0, 10.0, 0.5, key="plot_legend_sz")

                with st.expander("座標軸範圍、刻度與標籤", expanded=False):
                    dyn_ylabel = default_ylabel
                    if active_test_type == "chi_square":
                        if "Percentage" in chart_type or "100%" in chart_type:
                            dyn_ylabel = "Percentage (%)"
                        elif chart_type == "Contingency Heatmap":
                            dyn_ylabel = default_xlabel
                        else:
                            dyn_ylabel = "Count"

                    label_sig = f"{active_test_type}_{default_title}_{dyn_ylabel}"
                    custom_title = st.text_input("圖表標題 (Title)", value=default_title, key=f"title_{label_sig}")
                    lc1, lc2 = st.columns(2)
                    with lc1:
                        custom_xlabel = st.text_input("X 軸標籤", value=default_xlabel, key=f"xlabel_{label_sig}")
                    with lc2:
                        custom_ylabel = st.text_input("Y 軸標籤", value=dyn_ylabel, key=f"ylabel_{label_sig}")

                    custom_legend_title = ""
                    if active_test_type == "chi_square" and chart_type != "Contingency Heatmap":
                        custom_legend_title = st.text_input(
                            "圖例標題", value=default_legend_title, key=f"legend_{label_sig}"
                        )

                    st.caption("座標軸上下限與主刻度間隔（留白代表自動）")
                    ax1, ax2 = st.columns(2)
                    with ax1:
                        xmin_raw = st.text_input("X 軸最小值", value="", placeholder="自動", key="plot_xmin")
                        ymin_raw = st.text_input("Y 軸最小值", value="", placeholder="自動", key="plot_ymin")
                        xstep_raw = st.text_input("X 軸刻度間隔", value="", placeholder="自動", key="plot_xstep")
                    with ax2:
                        xmax_raw = st.text_input("X 軸最大值", value="", placeholder="自動", key="plot_xmax")
                        ymax_raw = st.text_input("Y 軸最大值", value="", placeholder="自動", key="plot_ymax")
                        ystep_raw = st.text_input("Y 軸刻度間隔", value="", placeholder="自動", key="plot_ystep")

                    x_tick_rotation = st.select_slider(
                        "X 軸標籤旋轉角度 (°)",
                        options=[0, 30, 45, 90],
                        value=0,
                        key="plot_xrot",
                    )

                    parse_errors: List[str] = []
                    x_min, err = _parse_optional_float(xmin_raw)
                    if err:
                        parse_errors.append(f"X 軸最小值：{err}")
                    x_max, err = _parse_optional_float(xmax_raw)
                    if err:
                        parse_errors.append(f"X 軸最大值：{err}")
                    y_min, err = _parse_optional_float(ymin_raw)
                    if err:
                        parse_errors.append(f"Y 軸最小值：{err}")
                    y_max, err = _parse_optional_float(ymax_raw)
                    if err:
                        parse_errors.append(f"Y 軸最大值：{err}")
                    x_tick_step, err = _parse_optional_float(xstep_raw)
                    if err:
                        parse_errors.append(f"X 軸刻度間隔：{err}")
                    y_tick_step, err = _parse_optional_float(ystep_raw)
                    if err:
                        parse_errors.append(f"Y 軸刻度間隔：{err}")
                    if parse_errors:
                        st.warning("；".join(parse_errors))

                with st.expander("配色、版面與解析度 (DPI)", expanded=False):
                    palette = st.selectbox(
                        "學術發表調色盤",
                        options=list(PALETTE_OPTIONS.keys()),
                        format_func=lambda k: PALETTE_OPTIONS[k],
                        index=0,
                        key="plot_palette",
                    )
                    sc1, sc2 = st.columns(2)
                    with sc1:
                        fig_width = st.slider("寬度 (inches)", 3.0, 14.0, 6.5, 0.25, key="plot_fig_w")
                    with sc2:
                        fig_height = st.slider("高度 (inches)", 2.5, 12.0, 4.8, 0.25, key="plot_fig_h")

                    despine = st.checkbox("移除上方與右側邊框 (sns.despine)", value=True, key="plot_despine")
                    grid_mode = st.radio(
                        "輔助網格線",
                        options=["none", "y", "both"],
                        format_func=lambda g: {"none": "無網格", "y": "Y 軸虛線", "both": "X/Y 雙軸"}[g],
                        horizontal=True,
                        key="plot_grid_mode",
                    )
                    dpi = st.select_slider(
                        "匯出解析度 (DPI)",
                        options=[150, 300, 450, 600],
                        value=300,
                        key="plot_dpi",
                    )

                plot_cfg = PlotConfig(
                    chart_type=chart_type,
                    error_bar=error_bar,
                    show_points=show_points,
                    show_sig=show_sig,
                    point_size=point_size,
                    point_alpha=point_alpha,
                    bar_width=bar_width,
                    capsize=capsize,
                    font_family=font_family,
                    title_size=title_size,
                    axis_label_size=axis_label_size,
                    tick_size=tick_size,
                    legend_size=legend_size,
                    title=custom_title,
                    xlabel=custom_xlabel,
                    ylabel=custom_ylabel,
                    legend_title=custom_legend_title,
                    x_tick_rotation=int(x_tick_rotation),
                    x_min=x_min,
                    x_max=x_max,
                    y_min=y_min,
                    y_max=y_max,
                    x_tick_step=x_tick_step,
                    y_tick_step=y_tick_step,
                    palette=palette,
                    fig_width=fig_width,
                    fig_height=fig_height,
                    despine=despine,
                    grid_mode=grid_mode,
                    dpi=int(dpi),
                )

    excluded_val = int(na_info["dropped_n"]) if na_info else 0
    included_val = int(na_info["included_n"]) if na_info else len(raw_df)
    na_note = (
        f"填補 {na_info['rows_with_na']} 列 ({na_strategy_short[na_strategy].split()[0]})"
        if (na_info and na_info["strategy"] != "drop")
        else "成對刪除 Drop NA"
    )
    with kpi_slot:
        render_kpi_cards(
            total_rows=len(raw_df),
            included_n=included_val,
            excluded_na=excluded_val,
            test_label=active_test_short_name or "待選擇",
            na_strategy_note=na_note,
        )

    with right_col:
        studio_audit = audit_dataset(raw_df, col_types)
        selected_analysis_cols: List[str] = []
        for k in ("value_col", "group_col", "x_col", "y_col"):
            v = plot_kwargs.get(k)
            if v:
                selected_analysis_cols.append(str(v))
        if plot_kwargs.get("paired_cols"):
            selected_analysis_cols.extend([str(c) for c in plot_kwargs["paired_cols"]])
        if active_test_type == "chi_square" and stats_result is not None:
            obs = stats_result.get("observed_table")
            if obs is not None:
                selected_analysis_cols.extend([str(obs.index.name), str(obs.columns.name)])

        with st.container(border=True):
            audit_tab_label = (
                f"資料品質診斷 ({studio_audit['error_count'] + studio_audit['warning_count']})"
                if (studio_audit["error_count"] + studio_audit["warning_count"]) > 0
                else "資料品質診斷"
            )
            stage_tab1, stage_tab2, stage_tab3, stage_tab4 = st.tabs(
                [
                    "分析舞台",
                    "完整統計報表",
                    audit_tab_label,
                    "資料預覽與前處理",
                ]
            )

            with stage_tab1:
                # Surface any data/format errors directly affecting the chosen analysis columns
                relevant_issues = [
                    iss
                    for iss in studio_audit["issues"]
                    if iss["等級"] in ("錯誤", "警告")
                    and (iss["欄位"] in selected_analysis_cols or iss["欄位"] == "全表")
                ]
                if relevant_issues:
                    msg_lines = [
                        f"- **[{iss['等級']}] {iss['欄位']}｜{iss['問題類型']}**：{iss['說明與位置']}"
                        + (f"（範例：`{iss['錯誤範例']}`）" if iss["錯誤範例"] else "")
                        for iss in relevant_issues[:5]
                    ]
                    st.warning(
                        "⚠️ 偵測到本次分析欄位含有數據或格式異常（詳細與一鍵清理請見「資料品質診斷」分頁）：\n"
                        + "\n".join(msg_lines)
                    )

                if analysis_error:
                    st.error(f"統計分析執行錯誤：{analysis_error}")
                elif analysis_notice:
                    st.info(analysis_notice)
                elif stats_result is not None and plot_cfg is not None and processed_df is not None:
                    is_sig, sig_headline, sig_detail = _extract_significance_banner(active_test_type, stats_result)
                    render_significance_badge(is_sig, sig_headline, sig_detail)

                    assumption_notes = audit_analysis_assumptions(
                        test_type=active_test_type,
                        processed_df=processed_df,
                        na_info=na_info or {},
                        stats_result=stats_result,
                        **plot_kwargs,
                    )
                    if assumption_notes:
                        bullet_txt = "\n".join(f"- **[{n['level']}]** {n['message']}" for n in assumption_notes)
                        st.info("📋 統計前置假設與樣本檢核提醒：\n" + bullet_txt)

                    if na_info and na_info.get("imputed_details"):
                        details_str = "；".join(f"`{k}`: {v}" for k, v in na_info["imputed_details"].items())
                        st.caption(f"缺失值填補明細：{details_str}")

                    try:
                        fig = create_publication_figure(
                            test_type=active_test_type,
                            df=processed_df,
                            stats_result=stats_result,
                            cfg=plot_cfg,
                            **plot_kwargs,
                        )
                        png_bytes = export_figure_bytes(fig, fmt="png", dpi=plot_cfg.dpi)
                        svg_bytes = export_figure_bytes(fig, fmt="svg")
                        plt.close(fig)

                        render_paper_figure_frame(
                            png_bytes=png_bytes,
                            fig_width=plot_cfg.fig_width,
                            fig_height=plot_cfg.fig_height,
                            dpi=plot_cfg.dpi,
                            font_family=plot_cfg.font_family,
                            chart_type=plot_cfg.chart_type,
                        )

                        dl1, dl2 = st.columns(2, gap="medium")
                        file_stem = f"ClarityBio_{active_test_type}_{plot_cfg.dpi}dpi"
                        with dl1:
                            st.download_button(
                                label=f"下載 PNG（{plot_cfg.dpi} DPI）",
                                data=png_bytes,
                                file_name=f"{file_stem}.png",
                                mime="image/png",
                                width="stretch",
                                type="primary",
                            )
                        with dl2:
                            st.download_button(
                                label="下載 SVG（向量圖）",
                                data=svg_bytes,
                                file_name=f"ClarityBio_{active_test_type}.svg",
                                mime="image/svg+xml",
                                width="stretch",
                            )
                    except Exception as exc:
                        st.error(f"繪圖過程發生錯誤：{exc}")

                    if active_test_type == "descriptive":
                        render_glass_stat_table(stats_result["table"], title="描述性統計摘要表 (ddof=1)")
                    elif active_test_type in ("ttest_one_sample", "ttest_independent", "ttest_paired"):
                        render_glass_stat_table(stats_result["result_table"], title="核心 t 檢定結果表")
                    elif active_test_type == "anova_one_way":
                        render_glass_stat_table(stats_result["anova_table"], title="單因子變異數分析表 (One-way ANOVA)")
                        render_glass_stat_table(stats_result["tukey_table"], title="Tukey HSD 事後檢定兩兩比較表")
                    elif active_test_type == "chi_square":
                        render_glass_stat_table(stats_result["result_table"], title="卡方與精確檢定結果表")
                    elif active_test_type == "correlation":
                        render_glass_stat_table(stats_result["result_table"], title="相關分析結果表")

                    st.markdown(
                        '<div class="cb-footnote">顯著性星號標記：<code>*</code> p &lt; 0.05，<code>**</code> p &lt; 0.01，<code>***</code> p &lt; 0.001，<code>ns</code> 未達顯著。所有數值以 <code>JetBrains Mono</code> 等寬對齊顯示，SD / SEM 採用無偏估計 <code>ddof=1</code>。</div>',
                        unsafe_allow_html=True,
                    )

            with stage_tab2:
                if analysis_error:
                    st.error(f"統計分析執行錯誤：{analysis_error}")
                elif analysis_notice:
                    st.info(analysis_notice)
                elif stats_result is not None:
                    export_df: Optional[pd.DataFrame] = None
                    if active_test_type == "descriptive":
                        export_df = stats_result["table"]
                        render_glass_stat_table(stats_result["table"], title="描述性統計完整報表")
                    elif active_test_type == "ttest_one_sample":
                        export_df = stats_result["result_table"]
                        render_glass_stat_table(stats_result["summary_table"], title="樣本描述摘要")
                        render_glass_stat_table(stats_result["result_table"], title="單一樣本 t 檢定結果")
                    elif active_test_type == "ttest_independent":
                        export_df = stats_result["result_table"]
                        render_glass_stat_table(stats_result["group_summary"], title="各組描述性統計（含 95% CI）")
                        render_glass_stat_table(stats_result["levene_table"], title="Levene 變異數同質性檢定（SPSS 預設）")
                        render_glass_stat_table(stats_result["result_table"], title="獨立樣本 t 檢定並列比較（Student's vs Welch's）")
                    elif active_test_type == "ttest_paired":
                        export_df = stats_result["result_table"]
                        render_glass_stat_table(stats_result["group_summary"], title="成對條件描述性統計")
                        render_glass_stat_table(stats_result["result_table"], title="成對樣本 t 檢定結果")
                    elif active_test_type == "anova_one_way":
                        export_df = stats_result["tukey_table"]
                        render_glass_stat_table(stats_result["group_summary"], title="各組描述性統計（含 95% CI）")
                        render_glass_stat_table(stats_result["anova_table"], title="單因子變異數分析表 (SS / df / MS / F / η²)")
                        render_glass_stat_table(stats_result["levene_table"], title="Levene 變異數同質性檢定")
                        render_glass_stat_table(stats_result["tukey_table"], title="Tukey HSD 事後檢定兩兩比較表")
                    elif active_test_type == "chi_square":
                        export_df = stats_result["result_table"]
                        render_glass_stat_table(stats_result["observed_with_margins"], title="列聯表 — 觀察次數 (Observed)", show_index=True)
                        render_glass_stat_table(stats_result["expected_table"], title="列聯表 — 期望次數 (Expected)", show_index=True)
                        render_glass_stat_table(stats_result["result_table"], title="Pearson / Yates / Fisher 檢定彙總表")
                        st.info(stats_result["assumption_note"])
                    elif active_test_type == "correlation":
                        export_df = stats_result["result_table"]
                        render_glass_stat_table(stats_result["result_table"], title="相關分析完整報表")

                    if export_df is not None:
                        st.download_button(
                            "匯出統計結果表 (CSV)",
                            data=export_df.to_csv(index=False).encode("utf-8-sig"),
                            file_name=f"ClarityBio_{active_test_type}_stats.csv",
                            mime="text/csv",
                        )

            with stage_tab3:
                _render_data_audit_panel(raw_df, col_types, dataset_key, btn_key_prefix="studio")

            with stage_tab4:
                st.markdown("#### 欄位型態自動辨識與手動修正")
                st.caption("直接點擊下方「判定型態」下拉選單即可切換 `Numeric`（連續數值）或 `Categorical`（類別變數），修正後將即時套用於左側統計分析。")
                summary_df = summarize_dataframe(raw_df, col_types)
                edited_summary = st.data_editor(
                    summary_df,
                    width="stretch",
                    hide_index=True,
                    disabled=["欄位名稱", "有效筆數 (Valid N)", "缺失值數量 (Missing)", "缺失比例 (%)", "不重複值數量"],
                    column_config={
                        "判定型態": st.column_config.SelectboxColumn(
                            "判定型態（可手動修正）",
                            options=[COLUMN_TYPE_NUMERIC, COLUMN_TYPE_CATEGORICAL],
                            required=True,
                        ),
                    },
                    key=f"schema_editor_{dataset_key}",
                )
                updated_types = dict(zip(edited_summary["欄位名稱"], edited_summary["判定型態"]))
                if updated_types != col_types:
                    st.session_state["col_types"] = updated_types
                    st.rerun()

                st.markdown("#### 原始資料預覽")
                st.dataframe(raw_df, width="stretch", height=320)

    # Bottom clean Back-navigation footer
    st.write("")
    fb1, fb2, fb_sp = st.columns([0.26, 0.22, 0.52], gap="medium")
    with fb1:
        if st.button("← 返回上一頁（資料與前處理）", key="studio_bottom_back_upload", width="stretch"):
            st.session_state["page"] = "upload"
            st.rerun()
    with fb2:
        if st.button("返回開場放大鏡", key="studio_bottom_back_intro", width="stretch"):
            st.session_state["page"] = "intro"
            st.rerun()


def main() -> None:
    st.set_page_config(
        page_title="ClarityBio Studio｜生統視覺化工作站",
        page_icon="◈",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_glassmorphism_theme()

    if "page" not in st.session_state:
        st.session_state["page"] = "intro"

    page = st.session_state["page"]
    if page == "intro":
        _render_intro_page()
    elif page == "upload":
        _render_upload_page()
    else:
        _render_studio_page()


if __name__ == "__main__":
    main()
