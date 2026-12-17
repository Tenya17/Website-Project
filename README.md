# ClarityBio Studio｜生統視覺化工作站

> **Interactive Biostatistics & Publication-Ready Plotting Workstation**  
> 使用 Python、Streamlit、SciPy、Statsmodels、Pingouin 與 Seaborn 打造的瀏覽器端生物統計分析與期刊級繪圖工具。

---

## 核心功能特色

### 01. 互動式開場與原始資料前處理
- **滿版液態玻璃放大鏡開場畫面**：結合 `hero_stickers.jpg` 與即時光學折射 Canvas 互動，移動滑鼠探索貼紙細節並可直接點擊進入對應頁面。
- **多格式檔案匯入**：支援 `.csv`（自動偵測 UTF-8 / Big5 編碼）與 `.xlsx` / `.xls`（支援多工作表下拉切換）。
- **自動欄位辨識與手動修正**：自動判定連續數值（`Numeric`）或類別變數（`Categorical`），並可即時手動切換。
- **數據錯誤與格式自動診斷引擎**：自動抓出 Excel 公式錯誤碼（`#DIV/0!`、`#N/A` 等）、文字型偽缺失標記、數值混雜單位文字、千分位逗號／全形數字、類別前後空白與大小寫不一致、重複列、疑似缺失編碼（`-999` / `9999`）、負數生理指標與 `3×IQR` 極端離群值，並提供**一鍵自動格式清理**。
- **缺失值處理**：支援成對刪除（Drop NA）、平均數、中位數與眾數填補，並明確顯示實際納入樣本數 $N$。

### 02. 生物統計引擎（與 SPSS / GraphPad Prism 邏輯一致）
- **描述性統計**：支援分組計算 $N$、Mean、SD（`ddof=1`）、SEM、95% CI、Median、Q1–Q3（IQR）、Min、Max。
- **t 檢定**：單一樣本 t 檢定、獨立樣本 t 檢定（含 SPSS 預設 `center='mean'` Levene 檢定，並列顯示 Student's 與 Welch's t-test 及 Cohen's $d$）、成對樣本 t 檢定（Cohen's $d_z$）。
- **單因子變異數分析（One-way ANOVA）**：完整組間／組內／總變異表（SS、df、MS、$F$、$p$、$\eta^2$）並自動附上 **Tukey HSD** 事後檢定兩兩比較表。
- **卡方檢定**：觀察值與期望值列聯表、Pearson 卡方值與 Cramér's V；2×2 列聯表額外提供 **Yates 連續性校正**與 **Fisher 精確檢定**（含 Odds Ratio 與 95% CI）。
- **相關分析**：支援 Pearson 積差相關（$r$）與 Spearman 等級相關（$\rho$），輸出相關係數、$R^2$、df、$p$ 值與 95% CI。
- **自動前置假設檢核**：針對選用檢定自動執行 Shapiro-Wilk 常態性、Levene 變異數齊一性與小樣本提醒。

### 03. Seaborn 可投稿等級（Publication-Ready）繪圖與即時微調
- 依檢定自動對應合適圖表（長條圖＋精確 `ddof=1` SD / SEM / t-分佈 95% CI 誤差線、箱型圖疊加散佈點、小提琴圖、成對前後連線圖、分組／100% 堆疊長條圖、列聯表熱圖、散佈圖＋迴歸線與 95% CI 帶）。
- 完整微調：字型（含中文字型安全備援無缺字警告）、標題／軸標題／刻度／圖例獨立字級、座標軸上下限與主刻度間隔、學術調色盤（含 `colorblind` 與灰階）、英吋寬高比、`sns.despine()`、150–600 DPI 調整。
- 內建純白紙張畫框保護，支援 **高解析度 PNG** 與 **可編輯向量 SVG**（`bbox_inches='tight'`）一鍵匯出。

---

## 本機安裝與啟動

```bash
# 1. 建立並啟用虛擬環境
python3 -m venv .venv
source .venv/bin/activate

# 2. 安裝相依套件
pip install -r requirements.txt

# 3. 啟動網頁應用程式
streamlit run app.py
```

啟動後於瀏覽器開啟 `http://localhost:8501` 即可使用。

---

## 專案結構

```text
├── app.py                        # Streamlit 主應用程式與三頁互動工作流
├── hero_stickers.jpg             # 開場主視覺貼紙圖檔
├── requirements.txt              # Python 套件清單
├── .streamlit/config.toml        # 深炭黑極簡主題設定
├── modules/
│   ├── data_handler.py           # 模組 01：檔案讀取、欄位型態辨識與缺失值處理
│   ├── data_validator.py         # 數據錯誤、格式診斷與一鍵自動清理引擎
│   ├── stats_engine.py           # 模組 02：SPSS / Prism 一致之生物統計引擎
│   ├── plot_engine.py            # 模組 03：Seaborn 期刊級繪圖與 PNG/SVG 匯出
│   ├── ui_theme.py               # 深炭黑毛玻璃介面樣式與純白圖表保護框
│   └── liquid_lens_intro.py      # 滿版液態玻璃放大鏡開場互動元件
├── sample_data/                  # 內建生物醫學測試資料（CSV & 多工作表 Excel）
└── tests/                        # 統計精度、資料診斷與 Streamlit UI 自動化測試
```

## 執行自動化測試

```bash
python tests/test_data_validator.py
python tests/test_biostat.py
python tests/test_streamlit_ui.py
```
