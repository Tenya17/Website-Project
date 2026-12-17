"""End-to-end Streamlit UI integration tests for full-bleed hero_stickers Liquid Glass intro & 3-view flow."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
APP_PATH = str(ROOT / "app.py")


def _all_markdown(at: AppTest) -> str:
    return "\n".join(m.value for m in at.markdown)


def test_full_streamlit_ui_flows() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    assert not at.exception, f"Initial load exception: {at.exception}"

    # 0. Full-bleed dark Liquid Glass intro with hero_stickers.jpg & all clickable triggers
    md_intro = _all_markdown(at)
    assert "100vw" in md_intro
    assert "#121212" in md_intro
    assert at.button(key="nav_trigger_upload") is not None
    assert at.button(key="nav_trigger_sample") is not None
    assert at.button(key="nav_trigger_anova") is not None
    assert at.button(key="nav_trigger_correlation") is not None
    assert at.button(key="nav_trigger_chisquare") is not None

    # 1. Click magnifying-glass Upload sticker -> Upload page -> Back to Intro
    at.button(key="nav_trigger_upload").click().run()
    assert not at.exception
    assert "上傳原始實驗資料" in _all_markdown(at)

    at.button(key="upload_back_intro").click().run()
    assert not at.exception
    assert at.button(key="nav_trigger_upload") is not None

    # 2. Enter Upload page, load sample, enter Studio
    at.button(key="nav_trigger_upload").click().run()
    at.button(key="upload_load_sample").click().run()
    at.button(key="upload_go_studio").click().run()
    assert not at.exception

    md_studio = _all_markdown(at)
    assert "cb-kpi-grid" in md_studio
    assert "cb-paper-shell" in md_studio
    assert "PURE WHITE (#FFFFFF)" in md_studio
    assert "cb-stat-table" in md_studio

    # 3. Studio Back button returns to Upload with dataset preserved
    at.button(key="studio_top_back_upload").click().run()
    assert not at.exception
    assert at.button(key="upload_go_studio") is not None
    at.button(key="upload_go_studio").click().run()
    assert not at.exception

    # 4. Return to Intro and test direct sticker jumps (ANOVA, Chi-square, Correlation)
    at.button(key="studio_bottom_back_intro").click().run()
    assert not at.exception

    at.button(key="nav_trigger_anova").click().run()
    assert not at.exception
    assert "cb-sig-pill-yes" in _all_markdown(at)
    assert ">87<" in _all_markdown(at)

    at.button(key="studio_top_back_intro").click().run()
    at.button(key="nav_trigger_chisquare").click().run()
    assert not at.exception
    assert "Fisher" in _all_markdown(at)

    at.button(key="studio_top_back_intro").click().run()
    at.button(key="nav_trigger_correlation").click().run()
    assert not at.exception

    # 5. Test Plot Fine-Tuning inside Studio
    at.selectbox(key="plot_font_family").select("Times New Roman").run()
    at.selectbox(key="plot_palette").select("Greys").run()
    at.slider(key="plot_title_sz").set_value(16.0).run()
    at.checkbox(key="plot_despine").set_value(False).run()
    assert not at.exception

    print("ALL FULL-BLEED HERO STICKERS LENS & 3-VIEW UI TESTS PASSED!")


if __name__ == "__main__":
    test_full_streamlit_ui_flows()
