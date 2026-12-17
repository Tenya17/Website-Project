"""Dark Charcoal Minimalist Frosted Glass Theme & Hero Section for ClarityBio / TenyaStat Studio."""

from __future__ import annotations

import base64
import html
import io
from pathlib import Path
from typing import List, Optional

import numpy as np
import pandas as pd
from PIL import Image
import streamlit as st


PRISM_LOGO_SVG = """
<svg width="36" height="36" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="TenyaStat Prism Logo">
  <defs>
    <linearGradient id="cbDarkFrame" x1="4" y1="4" x2="44" y2="44" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#27272A"/>
      <stop offset="100%" stop-color="#141416"/>
    </linearGradient>
    <linearGradient id="cbDarkFacetL" x1="24" y1="9" x2="11" y2="35" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#FAFAFA" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="#A1A1AA" stop-opacity="0.45"/>
    </linearGradient>
    <linearGradient id="cbDarkFacetR" x1="24" y1="9" x2="37" y2="35" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#E4E4E7" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#52525B" stop-opacity="0.22"/>
    </linearGradient>
  </defs>
  <rect x="2" y="2" width="44" height="44" rx="12" fill="url(#cbDarkFrame)" stroke="rgba(255,255,255,0.2)" stroke-width="1.2"/>
  <polygon points="24,10 11,35 24,29.5" fill="url(#cbDarkFacetL)"/>
  <polygon points="24,10 37,35 24,29.5" fill="url(#cbDarkFacetR)" stroke="rgba(255,255,255,0.35)" stroke-width="0.75"/>
  <polygon points="11,35 24,29.5 37,35 24,38.5" fill="#34D399" fill-opacity="0.22"/>
  <circle cx="24" cy="23.5" r="2.1" fill="#FAFAFA"/>
</svg>
""".strip()


CHARCOAL_GLASS_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&family=Noto+Sans+TC:wght@400;500;600;700&display=swap');

:root {
    --cb-bg: #121212;
    --cb-glass-bg: linear-gradient(145deg, rgba(255, 255, 255, 0.055) 0%, rgba(24, 24, 27, 0.72) 100%);
    --cb-glass-border: rgba(255, 255, 255, 0.14);
    --cb-glass-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18), 0 18px 42px rgba(0, 0, 0, 0.42);
    --cb-ink-primary: #F4F4F5;
    --cb-ink-secondary: #D4D4D8;
    --cb-ink-muted: #A1A1AA;
    --cb-mint: #34D399;
    --cb-font-ui: 'Inter', 'Noto Sans TC', -apple-system, BlinkMacSystemFont, sans-serif;
    --cb-font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}

/* ===== Smooth Scrolling Everywhere ===== */
html, body, .stApp, [data-testid="stAppViewContainer"], section.main {
    scroll-behavior: smooth !important;
}

/* ===== Hide Default Streamlit Chrome ===== */
#MainMenu,
footer,
[data-testid="stDecoration"],
[data-testid="stToolbar"],
[data-testid="stStatusWidget"] {
    display: none !important;
    visibility: hidden !important;
}

header[data-testid="stHeader"] {
    background: transparent !important;
    height: 0 !important;
    min-height: 0 !important;
    border: none !important;
}

[data-testid="collapsedControl"] {
    top: 16px !important;
    left: 16px !important;
    background: rgba(24, 24, 27, 0.85) !important;
    border: 1px solid rgba(255, 255, 255, 0.18) !important;
    border-radius: 12px !important;
    backdrop-filter: blur(16px) !important;
    -webkit-backdrop-filter: blur(16px) !important;
    color: #F4F4F5 !important;
    z-index: 999 !important;
}

/* ===== Deep Charcoal Matte Canvas Matching hero_stickers.jpg (#121212) ===== */
html, body, .stApp {
    background-color: #121212 !important;
    color: var(--cb-ink-primary) !important;
    font-family: var(--cb-font-ui) !important;
    -webkit-font-smoothing: antialiased;
}

.stApp {
    background:
        radial-gradient(ellipse 48% 36% at 50% 6%, rgba(255, 255, 255, 0.045) 0%, rgba(18, 18, 18, 0) 68%),
        radial-gradient(ellipse 40% 38% at 12% 72%, rgba(148, 163, 184, 0.05) 0%, rgba(18, 18, 18, 0) 68%),
        radial-gradient(ellipse 42% 38% at 88% 82%, rgba(52, 211, 153, 0.04) 0%, rgba(18, 18, 18, 0) 68%),
        #121212 !important;
    background-attachment: fixed !important;
}

[data-testid="stAppViewContainer"] {
    background: transparent !important;
}

.block-container {
    padding-top: 1.4rem !important;
    padding-bottom: 3rem !important;
    padding-left: 2.2rem !important;
    padding-right: 2.2rem !important;
    max-width: 1460px !important;
}

h1, h2, h3, h4, h5, h6,
p, label, button, input, textarea {
    font-family: var(--cb-font-ui);
}

/* Protect Streamlit Material Symbols icon glyphs (fixes expander & dropdown chevron text overlap) */
[data-testid="stIconMaterial"],
.material-symbols-rounded,
.material-icons,
span[translate="no"] {
    font-family: 'Material Symbols Rounded', 'Material Icons' !important;
    font-feature-settings: 'liga' !important;
    -webkit-font-feature-settings: 'liga' !important;
}

code, pre, .cb-mono {
    font-family: var(--cb-font-mono) !important;
    font-variant-numeric: tabular-nums !important;
}

/* ===== Hero Section: Centered Stickers Showcase + Seamless Blending ===== */
.cb-hero-section {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 0.8rem 0 2.6rem 0;
    margin-bottom: 1.4rem;
}

.cb-hero-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.34rem 0.9rem;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.13);
    font-family: var(--cb-font-mono) !important;
    font-size: 0.72rem;
    font-weight: 500;
    letter-spacing: 0.08em;
    color: #D4D4D8;
    margin-bottom: 1.15rem;
}

.cb-hero-eyebrow-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #34D399;
    box-shadow: 0 0 10px rgba(52, 211, 153, 0.65);
}

@keyframes cbHeroFloat {
    0%   { transform: translateY(0px); }
    50%  { transform: translateY(-9px); }
    100% { transform: translateY(0px); }
}

.cb-hero-frame {
    position: relative;
    width: 100%;
    max-width: 980px;
    border-radius: 24px;
    background: #121212;
    padding: 12px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    backdrop-filter: blur(18px) saturate(135%);
    -webkit-backdrop-filter: blur(18px) saturate(135%);
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.24),
        0 0 44px rgba(255, 255, 255, 0.055),
        0 26px 64px rgba(0, 0, 0, 0.62);
    overflow: hidden;
    animation: cbHeroFloat 6.2s ease-in-out infinite;
    transition: border-color 0.45s ease, box-shadow 0.45s ease;
}

.cb-hero-frame::after {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: 24px;
    pointer-events: none;
    background: radial-gradient(ellipse 88% 84% at 50% 50%, rgba(18, 18, 18, 0) 64%, rgba(18, 18, 18, 0.72) 100%);
}

.cb-hero-frame:hover {
    border-color: rgba(255, 255, 255, 0.28);
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.34),
        0 0 60px rgba(255, 255, 255, 0.10),
        0 30px 72px rgba(0, 0, 0, 0.72);
}

.cb-hero-img-wrap {
    border-radius: 16px;
    overflow: hidden;
    background: #121212;
}

.cb-hero-img {
    display: block;
    width: 100%;
    height: auto;
    border-radius: 16px;
    mix-blend-mode: lighten;
    filter: contrast(1.06) brightness(0.98);
    transform: scale(1);
    transition: transform 0.55s cubic-bezier(0.22, 1, 0.36, 1);
}

.cb-hero-frame:hover .cb-hero-img {
    transform: scale(1.02);
}

.cb-hero-subtitle {
    margin: 1.35rem auto 1.45rem auto;
    max-width: 640px;
    font-size: 0.94rem;
    line-height: 1.7;
    color: #A1A1AA;
}

.cb-hero-cta {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.65rem;
    padding: 0.85rem 2.15rem;
    border-radius: 999px;
    text-decoration: none !important;
    font-size: 0.96rem;
    font-weight: 600;
    letter-spacing: 0.02em;
    white-space: nowrap;
    color: #FAFAFA !important;
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.14) 0%, rgba(255, 255, 255, 0.05) 100%);
    backdrop-filter: blur(20px) saturate(160%);
    -webkit-backdrop-filter: blur(20px) saturate(160%);
    border: 1px solid rgba(255, 255, 255, 0.28);
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.35),
        0 0 28px rgba(255, 255, 255, 0.08),
        0 14px 32px rgba(0, 0, 0, 0.45);
    transition: all 0.28s cubic-bezier(0.22, 1, 0.36, 1);
}

.cb-hero-cta:hover {
    color: #121212 !important;
    background: #F4F4F5;
    border-color: #FFFFFF;
    transform: translateY(-2px) scale(1.02);
    box-shadow:
        0 0 34px rgba(255, 255, 255, 0.24),
        0 18px 36px rgba(0, 0, 0, 0.52);
}

.cb-scroll-anchor {
    scroll-margin-top: 26px;
}

.cb-section-divider {
    height: 1px;
    width: 100%;
    background: linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.14) 50%, rgba(255,255,255,0) 100%);
    margin: 0.2rem 0 1.8rem 0;
}

/* ===== Sidebar Frosted Dark Glass ===== */
section[data-testid="stSidebar"] {
    background: transparent !important;
    border-right: none !important;
}

section[data-testid="stSidebar"] > div:first-child {
    background: linear-gradient(160deg, rgba(255, 255, 255, 0.05) 0%, rgba(20, 20, 22, 0.82) 100%) !important;
    backdrop-filter: blur(22px) saturate(140%) !important;
    -webkit-backdrop-filter: blur(22px) saturate(140%) !important;
    border: 1px solid rgba(255, 255, 255, 0.13) !important;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18), 0 20px 44px rgba(0, 0, 0, 0.45) !important;
    border-radius: 20px !important;
    margin: 14px 8px 14px 14px !important;
    height: calc(100vh - 28px) !important;
    padding: 1.2rem 1rem !important;
}

/* ===== 4 Balanced KPI Frosted Glass Cards ===== */
.cb-kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 1rem;
    margin-bottom: 1.25rem;
}

@media (max-width: 980px) {
    .cb-kpi-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

.cb-kpi-card {
    padding: 1rem 1.2rem;
    border-radius: 18px;
    background: var(--cb-glass-bg);
    backdrop-filter: blur(20px) saturate(140%);
    -webkit-backdrop-filter: blur(20px) saturate(140%);
    border: 1px solid var(--cb-glass-border);
    box-shadow: var(--cb-glass-shadow);
}

.cb-kpi-label {
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.03em;
    color: var(--cb-ink-muted);
    margin-bottom: 0.38rem;
    display: flex;
    align-items: center;
    gap: 0.42rem;
}

.cb-kpi-dot {
    display: inline-block;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    flex-shrink: 0;
}

.cb-kpi-value {
    font-family: var(--cb-font-mono) !important;
    font-variant-numeric: tabular-nums !important;
    font-size: 1.48rem;
    font-weight: 600;
    color: #FAFAFA;
    line-height: 1.2;
}

.cb-kpi-value.cb-kpi-text {
    font-family: var(--cb-font-ui) !important;
    font-size: 1.02rem;
    font-weight: 600;
    color: #F4F4F5;
    line-height: 1.38;
}

.cb-kpi-sub {
    margin-top: 0.34rem;
    font-size: 0.73rem;
    color: var(--cb-ink-muted);
}

/* ===== Bordered Streamlit Containers -> Dark Charcoal Glass Cards ===== */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--cb-glass-bg) !important;
    backdrop-filter: blur(20px) saturate(140%) !important;
    -webkit-backdrop-filter: blur(20px) saturate(140%) !important;
    border: 1px solid var(--cb-glass-border) !important;
    border-radius: 20px !important;
    box-shadow: var(--cb-glass-shadow) !important;
    padding: 1.2rem 1.3rem !important;
    margin-bottom: 1rem !important;
}

.cb-panel-title {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.6rem;
    font-size: 0.96rem;
    font-weight: 600;
    color: #FAFAFA;
    margin: 0 0 0.85rem 0;
    padding-bottom: 0.6rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.cb-panel-kicker {
    font-family: var(--cb-font-mono) !important;
    font-size: 0.7rem;
    font-weight: 600;
    padding: 0.16rem 0.55rem;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #D4D4D8;
    letter-spacing: 0.05em;
}

/* ===== Rounded Frosted Expanders (Clean Icon Alignment, No Overlap) ===== */
[data-testid="stExpander"] {
    background: rgba(255, 255, 255, 0.035) !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    border-radius: 14px !important;
    margin-bottom: 0.65rem !important;
    overflow: visible !important;
}

[data-testid="stExpander"] summary {
    padding: 0.72rem 0.95rem !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
    line-height: 1.45 !important;
    color: #F4F4F5 !important;
    background: rgba(255, 255, 255, 0.025) !important;
    border-radius: 14px !important;
    display: flex !important;
    align-items: center !important;
    gap: 0.5rem !important;
}

[data-testid="stExpander"] summary > span {
    display: inline-flex !important;
    align-items: center !important;
    gap: 0.45rem !important;
}

[data-testid="stExpander"] summary:hover {
    background: rgba(255, 255, 255, 0.07) !important;
}

[data-testid="stExpanderDetails"] {
    padding: 0.65rem 0.95rem 0.95rem 0.95rem !important;
    border-top: 1px solid rgba(255, 255, 255, 0.07);
}

/* ===== Capsule Tabs ===== */
.stTabs [data-baseweb="tab-list"] {
    gap: 0.35rem !important;
    background: rgba(255, 255, 255, 0.05) !important;
    padding: 0.28rem !important;
    border-radius: 999px !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    margin-bottom: 1.05rem !important;
    width: fit-content;
}

.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none !important;
}

.stTabs button[data-baseweb="tab"] {
    border-radius: 999px !important;
    padding: 0.42rem 1.05rem !important;
    font-size: 0.84rem !important;
    font-weight: 500 !important;
    color: #A1A1AA !important;
    background: transparent !important;
    border: 1px solid transparent !important;
    white-space: nowrap !important;
    transition: all 0.18s ease !important;
}

.stTabs button[data-baseweb="tab"]:hover {
    color: #FAFAFA !important;
    background: rgba(255, 255, 255, 0.07) !important;
}

.stTabs button[data-baseweb="tab"][aria-selected="true"] {
    background: #F4F4F5 !important;
    color: #121212 !important;
    font-weight: 600 !important;
}

.stTabs button[data-baseweb="tab"][aria-selected="true"] p {
    color: #121212 !important;
    font-weight: 600 !important;
}

/* ===== Crisp Buttons (Zero Text Overlap) ===== */
.stButton > button,
.stDownloadButton > button {
    border-radius: 12px !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    line-height: 1.4 !important;
    padding: 0.56rem 1.05rem !important;
    min-height: 40px !important;
    white-space: nowrap !important;
    transition: all 0.18s ease !important;
}

.stButton > button p,
.stDownloadButton > button p {
    margin: 0 !important;
    line-height: 1.4 !important;
    white-space: nowrap !important;
}

.stButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"] {
    background: #F4F4F5 !important;
    color: #121212 !important;
    border: 1px solid #FFFFFF !important;
    box-shadow: 0 4px 16px rgba(255, 255, 255, 0.1) !important;
}

.stButton > button[kind="primary"] p,
.stDownloadButton > button[kind="primary"] p {
    color: #121212 !important;
    font-weight: 600 !important;
}

.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover {
    background: #FFFFFF !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 22px rgba(255, 255, 255, 0.18) !important;
}

.stButton > button[kind="secondary"],
.stDownloadButton > button[kind="secondary"] {
    background: rgba(255, 255, 255, 0.06) !important;
    color: #F4F4F5 !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
}

.stButton > button[kind="secondary"]:hover,
.stDownloadButton > button[kind="secondary"]:hover {
    background: rgba(255, 255, 255, 0.12) !important;
    border-color: rgba(255, 255, 255, 0.34) !important;
}

/* ===== High-Contrast Dark Inputs & Uploader ===== */
[data-testid="stFileUploader"] section {
    background: rgba(255, 255, 255, 0.03) !important;
    border: 1px dashed rgba(255, 255, 255, 0.24) !important;
    border-radius: 14px !important;
    padding: 0.9rem !important;
}

[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-testid="stNumberInput"] input {
    background-color: rgba(24, 24, 27, 0.9) !important;
    border-color: rgba(255, 255, 255, 0.16) !important;
    border-radius: 10px !important;
    color: #F4F4F5 !important;
    min-height: 40px !important;
    line-height: 1.45 !important;
}

/* Prevent text overlapping chevron or other items in selectbox & dropdown menus */
[data-baseweb="select"] [value],
[data-baseweb="select"] div[aria-selected="true"],
[data-baseweb="select"] > div > div:first-child {
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    white-space: nowrap !important;
    line-height: 1.45 !important;
}

[data-baseweb="popover"] ul[role="listbox"],
[data-baseweb="menu"] {
    background-color: #18191C !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
    border-radius: 12px !important;
    padding: 0.3rem !important;
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.62) !important;
}

[data-baseweb="popover"] li[role="option"],
[data-baseweb="menu"] li {
    color: #F4F4F5 !important;
    font-family: var(--cb-font-ui) !important;
    font-size: 0.85rem !important;
    line-height: 1.48 !important;
    padding: 0.48rem 0.8rem !important;
    border-radius: 8px !important;
    white-space: normal !important;
    word-break: break-word !important;
}

[data-baseweb="popover"] li[role="option"]:hover,
[data-baseweb="popover"] li[role="option"][aria-selected="true"] {
    background-color: rgba(255, 255, 255, 0.12) !important;
    color: #FFFFFF !important;
}

/* ===== Data Quality Audit Badges ===== */
.cb-audit-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.7rem;
    padding: 0.78rem 1rem;
    border-radius: 14px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.12);
    margin-bottom: 0.85rem;
}

.cb-audit-pills {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
}

.cb-pill-err {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.24rem 0.72rem;
    border-radius: 999px;
    background: rgba(239, 68, 68, 0.16);
    border: 1px solid rgba(248, 113, 113, 0.52);
    color: #FCA5A5;
    font-family: var(--cb-font-mono) !important;
    font-size: 0.76rem;
    font-weight: 600;
}

.cb-pill-warn {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.24rem 0.72rem;
    border-radius: 999px;
    background: rgba(245, 158, 11, 0.16);
    border: 1px solid rgba(251, 191, 36, 0.48);
    color: #FCD34D;
    font-family: var(--cb-font-mono) !important;
    font-size: 0.76rem;
    font-weight: 600;
}

.cb-pill-info {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.24rem 0.72rem;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.14);
    border: 1px solid rgba(125, 211, 252, 0.42);
    color: #BAE6FD;
    font-family: var(--cb-font-mono) !important;
    font-size: 0.76rem;
    font-weight: 600;
}

.cb-pill-ok {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.26rem 0.8rem;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(52, 211, 153, 0.5);
    color: #34D399;
    font-family: var(--cb-font-mono) !important;
    font-size: 0.78rem;
    font-weight: 600;
}

[data-testid="stWidgetLabel"] p {
    color: #D4D4D8 !important;
    font-weight: 500 !important;
    font-size: 0.83rem !important;
}

/* ===== Significance Mint Capsule Badge ===== */
.cb-sig-banner {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    padding: 0.74rem 1rem;
    border-radius: 14px;
    margin-bottom: 0.95rem;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.1);
}

.cb-sig-pill-yes {
    display: inline-flex;
    align-items: center;
    gap: 0.42rem;
    padding: 0.32rem 0.88rem;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(52, 211, 153, 0.55);
    color: #34D399 !important;
    font-weight: 600;
    font-size: 0.8rem;
    font-family: var(--cb-font-mono) !important;
    font-variant-numeric: tabular-nums !important;
}

.cb-sig-pill-no {
    display: inline-flex;
    align-items: center;
    gap: 0.42rem;
    padding: 0.32rem 0.88rem;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.16);
    color: #D4D4D8 !important;
    font-weight: 600;
    font-size: 0.8rem;
    font-family: var(--cb-font-mono) !important;
    font-variant-numeric: tabular-nums !important;
}

.cb-sig-summary {
    font-size: 0.82rem;
    color: #D4D4D8;
}

.cb-sig-summary code {
    color: #FAFAFA;
    background: rgba(255, 255, 255, 0.09);
    padding: 0.12rem 0.42rem;
    border-radius: 6px;
}

/* ===== Glass Statistical Tables (JetBrains Mono + Tabular Nums) ===== */
.cb-table-caption {
    font-size: 0.85rem;
    font-weight: 600;
    color: #F4F4F5;
    margin: 0.9rem 0 0.45rem 0;
}

.cb-table-wrap {
    width: 100%;
    overflow-x: auto;
    border-radius: 14px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background: rgba(14, 14, 16, 0.78);
    margin-bottom: 0.8rem;
}

table.cb-stat-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.82rem;
    color: #E4E4E7;
}

table.cb-stat-table thead th {
    background: rgba(255, 255, 255, 0.05);
    color: #A1A1AA;
    font-weight: 600;
    font-size: 0.74rem;
    padding: 0.62rem 0.8rem;
    text-align: left;
    border-bottom: 1px solid rgba(255, 255, 255, 0.12);
    white-space: nowrap;
}

table.cb-stat-table thead th.cb-num-col {
    text-align: right;
}

table.cb-stat-table tbody td {
    padding: 0.56rem 0.8rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    white-space: nowrap;
}

table.cb-stat-table tbody tr:last-child td {
    border-bottom: none;
}

table.cb-stat-table tbody tr:hover td {
    background: rgba(255, 255, 255, 0.04);
}

table.cb-stat-table td.cb-num-cell {
    font-family: var(--cb-font-mono) !important;
    font-variant-numeric: tabular-nums !important;
    text-align: right;
    color: #FAFAFA;
}

.cb-star-sig {
    display: inline-block;
    padding: 0.12rem 0.52rem;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.18);
    border: 1px solid rgba(52, 211, 153, 0.5);
    color: #34D399;
    font-family: var(--cb-font-mono) !important;
    font-weight: 600;
    font-size: 0.74rem;
}

.cb-star-ns {
    display: inline-block;
    padding: 0.12rem 0.52rem;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.07);
    color: #A1A1AA;
    font-family: var(--cb-font-mono) !important;
    font-size: 0.74rem;
}

/* ===== Pure White Paper Publication Frame (#FFFFFF Safeguard) ===== */
.cb-paper-shell {
    background: #FFFFFF !important;
    color: #111827 !important;
    border-radius: 18px;
    padding: 1.25rem 1.4rem 1.05rem 1.4rem;
    border: 1px solid rgba(255, 255, 255, 0.25);
    box-shadow: 0 24px 54px rgba(0, 0, 0, 0.52);
    margin-top: 0.35rem;
    margin-bottom: 0.95rem;
}

.cb-paper-meta-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid #E5E7EB;
    padding-bottom: 0.55rem;
    margin-bottom: 0.9rem;
    font-size: 0.74rem;
    color: #4B5563 !important;
}

.cb-paper-badge {
    font-family: var(--cb-font-mono) !important;
    font-weight: 600;
    font-size: 0.71rem;
    color: #111827 !important;
    background: #F3F4F6;
    border: 1px solid #D1D5DB;
    padding: 0.15rem 0.55rem;
    border-radius: 999px;
}

.cb-paper-img-box {
    display: flex;
    justify-content: center;
    align-items: center;
    background: #FFFFFF !important;
    padding: 0.25rem 0;
}

.cb-paper-img-box img {
    max-width: 100%;
    height: auto;
    display: block;
}

.cb-paper-meta-bottom {
    margin-top: 0.75rem;
    padding-top: 0.55rem;
    border-top: 1px solid #F3F4F6;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 0.5rem;
    font-family: var(--cb-font-mono) !important;
    font-size: 0.72rem;
    color: #6B7280 !important;
}

/* ===== Footnote, Inline Brand & Smooth Back Links ===== */
.cb-footnote {
    margin-top: 0.7rem;
    padding: 0.65rem 0.95rem;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-left: 3px solid #34D399;
    font-size: 0.79rem;
    color: #D4D4D8;
}

.cb-footnote code {
    color: #34D399;
    background: rgba(16, 185, 129, 0.14);
    padding: 0.08rem 0.36rem;
    border-radius: 5px;
}

.cb-inline-brand {
    display: inline-flex;
    align-items: center;
    gap: 0.72rem;
    padding: 0.15rem 0;
}

.cb-inline-brand-title {
    font-size: 1.05rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #FAFAFA;
    line-height: 1.3;
}

.cb-inline-brand-sub {
    font-size: 0.76rem;
    color: #A1A1AA;
    line-height: 1.35;
    margin-top: 2px;
}

.cb-sidebar-meta {
    font-size: 0.8rem;
    color: #D4D4D8;
    line-height: 1.75;
    padding: 0.75rem 0.85rem;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.1);
}

.cb-sidebar-meta strong {
    color: #FAFAFA;
    font-weight: 600;
}

.cb-back-links-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.8rem;
    margin-top: 1rem;
}

.cb-glass-link {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.5rem 1.05rem;
    border-radius: 12px;
    text-decoration: none !important;
    font-size: 0.84rem;
    font-weight: 600;
    white-space: nowrap;
    color: #F4F4F5 !important;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.15);
    transition: all 0.2s ease;
}

.cb-glass-link:hover {
    background: rgba(255, 255, 255, 0.13);
    border-color: rgba(255, 255, 255, 0.32);
    transform: translateY(-1px);
}

.cb-page-heading {
    margin: 0.45rem 0 1rem 0;
}

.cb-page-heading h2 {
    margin: 0 0 0.25rem 0 !important;
    font-size: 1.42rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em;
    color: #FAFAFA !important;
    line-height: 1.35 !important;
}

.cb-page-heading p {
    margin: 0 !important;
    font-size: 0.88rem !important;
    color: #A1A1AA !important;
    line-height: 1.55 !important;
}

/* Hide off-screen navigation trigger buttons used by the Liquid Glass canvas */
.st-key-nav_trigger_upload,
.st-key-nav_trigger_sample,
.st-key-nav_trigger_anova,
.st-key-nav_trigger_correlation,
.st-key-nav_trigger_chisquare {
    position: fixed !important;
    left: -9999px !important;
    top: -9999px !important;
    width: 1px !important;
    height: 1px !important;
    opacity: 0 !important;
    overflow: hidden !important;
}
</style>
""".strip()


FULLBLEED_DARK_INTRO_CSS = """
<style>
section[data-testid="stSidebar"],
[data-testid="collapsedControl"] {
    display: none !important;
    visibility: hidden !important;
}

html, body, .stApp {
    overflow: hidden !important;
    height: 100vh !important;
    width: 100vw !important;
    background-color: #121212 !important;
}

.block-container {
    padding: 0 !important;
    margin: 0 !important;
    max-width: 100vw !important;
}

[data-testid="stIFrame"],
iframe[title="streamlit_components_v1.html"] {
    position: fixed !important;
    inset: 0 !important;
    width: 100vw !important;
    height: 100vh !important;
    border: none !important;
    margin: 0 !important;
    padding: 0 !important;
    z-index: 100 !important;
    display: block !important;
    background: #121212 !important;
}
</style>
""".strip()


@st.cache_data(show_spinner=False)
def load_hero_image_b64(image_path_str: str) -> str:
    """Load and resize hero_stickers.jpg for crisp, fast retina web rendering."""
    path = Path(image_path_str)
    with Image.open(path) as img:
        rgb = img.convert("RGB")
        max_w = 1600
        if rgb.width > max_w:
            new_h = int(round(rgb.height * (max_w / rgb.width)))
            rgb = rgb.resize((max_w, new_h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=90, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("ascii")


def inject_glassmorphism_theme() -> None:
    """Inject the Dark Charcoal Minimalist Frosted Glass CSS & Google Fonts."""
    st.markdown(CHARCOAL_GLASS_CSS, unsafe_allow_html=True)


def inject_fullbleed_intro_css() -> None:
    """Force edge-to-edge 100vw × 100vh dark charcoal viewport for the Liquid Glass opening screen."""
    st.markdown(FULLBLEED_DARK_INTRO_CSS, unsafe_allow_html=True)


def render_hero_stickers_section(image_path: Path) -> None:
    """
    Render the centered top Hero Section featuring hero_stickers.jpg:
      - #121212 charcoal container + mix-blend-mode: lighten + 24px rounded glowing frosted frame
      - Gentle floating breathing animation + smooth scale(1.02) on hover
      - Prominent frosted glass CTA button smoothly scrolling to #section-01-upload
    """
    if not image_path.exists():
        st.warning(f"找不到主視覺圖片：{image_path.name}")
        return

    b64_img = load_hero_image_b64(str(image_path))
    hero_html = f"""
    <div id="hero-top" class="cb-scroll-anchor"></div>
    <section class="cb-hero-section">
        <div class="cb-hero-eyebrow">
            <span class="cb-hero-eyebrow-dot"></span>
            <span>TENYASTAT · CLARITYBIO STUDIO · BIOSTATISTICS WORKSTATION</span>
        </div>
        <div class="cb-hero-frame">
            <div class="cb-hero-img-wrap">
                <img
                    class="cb-hero-img"
                    src="data:image/jpeg;base64,{b64_img}"
                    alt="TenyaStat Biostatistics Stickers Hero Visual"
                />
            </div>
        </div>
        <p class="cb-hero-subtitle">
            專為生醫實驗與論文發表打造的互動式生物統計分析與 Seaborn 期刊級繪圖工作站。<br/>
            從原始資料清理、SPSS / GraphPad Prism 一致統計檢定，到 300–600 DPI PNG 與向量 SVG 匯出一次完成。
        </p>
        <a href="#section-01-upload" class="cb-hero-cta">
            <span>開始分析 / 上傳資料</span>
            <span aria-hidden="true">↓</span>
        </a>
    </section>
    <div class="cb-section-divider"></div>
    """
    st.markdown(hero_html, unsafe_allow_html=True)


def render_inline_brand(subtitle: str = "生統視覺化工作站") -> None:
    """Render a clean inline brand mark for the sidebar."""
    st.markdown(
        f"""
        <div class="cb-inline-brand">
            {PRISM_LOGO_SVG}
            <div>
                <div class="cb-inline-brand-title">ClarityBio Studio</div>
                <div class="cb-inline-brand-sub">{html.escape(subtitle)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_cards(
    total_rows: int,
    included_n: int,
    excluded_na: int,
    test_label: str,
    na_strategy_note: str = "Drop NA",
) -> None:
    """Render 4 balanced dark charcoal frosted glass KPI mini-cards."""
    kpi_html = f"""
    <div class="cb-kpi-grid">
        <div class="cb-kpi-card">
            <div class="cb-kpi-label"><span class="cb-kpi-dot" style="background:#F4F4F5;"></span>總筆數 · Total Rows</div>
            <div class="cb-kpi-value">{total_rows:,}</div>
            <div class="cb-kpi-sub">原始資料觀測列數</div>
        </div>
        <div class="cb-kpi-card">
            <div class="cb-kpi-label"><span class="cb-kpi-dot" style="background:#34D399;"></span>納入分析樣本數 · N</div>
            <div class="cb-kpi-value">{included_n:,}</div>
            <div class="cb-kpi-sub">實際參與檢定與繪圖</div>
        </div>
        <div class="cb-kpi-card">
            <div class="cb-kpi-label"><span class="cb-kpi-dot" style="background:#A1A1AA;"></span>排除缺失值數 · Excluded NA</div>
            <div class="cb-kpi-value">{excluded_na:,}</div>
            <div class="cb-kpi-sub">策略：{html.escape(na_strategy_note)}</div>
        </div>
        <div class="cb-kpi-card">
            <div class="cb-kpi-label"><span class="cb-kpi-dot" style="background:#71717A;"></span>選用檢定方法 · Active Test</div>
            <div class="cb-kpi-value cb-kpi-text">{html.escape(test_label)}</div>
            <div class="cb-kpi-sub">SPSS / Prism 一致運算</div>
        </div>
    </div>
    """
    st.markdown(kpi_html, unsafe_allow_html=True)


def render_significance_badge(
    is_significant: Optional[bool],
    headline: str,
    detail_html: str,
) -> None:
    """Render a glowing mint-green capsule badge when p < 0.05 (or calm neutral pill otherwise)."""
    if is_significant is True:
        pill_html = f'<span class="cb-sig-pill-yes">● {html.escape(headline)}</span>'
    elif is_significant is False:
        pill_html = f'<span class="cb-sig-pill-no">○ {html.escape(headline)}</span>'
    else:
        pill_html = f'<span class="cb-sig-pill-no">◇ {html.escape(headline)}</span>'

    st.markdown(
        f"""
        <div class="cb-sig-banner">
            {pill_html}
            <div class="cb-sig-summary">{detail_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _is_numeric_like_column(col_name: str, series: pd.Series) -> bool:
    """Determine if a table column should use right-aligned JetBrains Mono tabular numerals."""
    if pd.api.types.is_numeric_dtype(series):
        return True
    mono_keywords = ("p ", "p-value", "p (", "ci", "iqr", "df", "n (", "統計量", "效果量", "勝算比")
    lower = str(col_name).lower()
    return any(k in lower for k in mono_keywords)


def render_glass_stat_table(
    df: pd.DataFrame,
    title: Optional[str] = None,
    show_index: bool = False,
) -> None:
    """Render a high-contrast dark frosted HTML table with JetBrains Mono tabular numerals."""
    if title:
        st.markdown(f'<div class="cb-table-caption">{html.escape(title)}</div>', unsafe_allow_html=True)

    table_df = df.reset_index() if show_index else df.copy()
    numeric_flags = [_is_numeric_like_column(str(col), table_df[col]) for col in table_df.columns]

    header_cells = []
    for col, is_num in zip(table_df.columns, numeric_flags):
        cls = ' class="cb-num-col"' if is_num else ""
        header_cells.append(f"<th{cls}>{html.escape(str(col))}</th>")

    body_rows = []
    for _, row in table_df.iterrows():
        cells = []
        for col, is_num in zip(table_df.columns, numeric_flags):
            val = row[col]
            col_str = str(col)
            if col_str == "等級" and isinstance(val, str):
                if val == "錯誤":
                    cell_html = '<td><span class="cb-pill-err">錯誤</span></td>'
                elif val == "警告":
                    cell_html = '<td><span class="cb-pill-warn">警告</span></td>'
                else:
                    cell_html = f'<td><span class="cb-pill-info">{html.escape(val)}</span></td>'
            elif col_str == "顯著性" and isinstance(val, str):
                if val in ("*", "**", "***"):
                    cell_html = f'<td><span class="cb-star-sig">{html.escape(val)}</span></td>'
                elif val == "ns":
                    cell_html = '<td><span class="cb-star-ns">ns</span></td>'
                else:
                    cell_html = f'<td class="cb-num-cell">{html.escape(val)}</td>'
            elif pd.isna(val):
                cell_html = '<td class="cb-num-cell" style="color:#71717A;">—</td>'
            elif isinstance(val, (int, np.integer)):
                cell_html = f'<td class="cb-num-cell">{int(val):,}</td>'
            elif isinstance(val, (float, np.floating)):
                fval = float(val)
                if fval.is_integer() and col_str.lower() in ("df", "df1", "df2", "n"):
                    formatted = f"{int(fval)}"
                else:
                    formatted = f"{fval:.4f}"
                cell_html = f'<td class="cb-num-cell">{formatted}</td>'
            else:
                cls = ' class="cb-num-cell"' if is_num else ""
                cell_html = f"<td{cls}>{html.escape(str(val))}</td>"
            cells.append(cell_html)
        body_rows.append("<tr>" + "".join(cells) + "</tr>")

    table_html = (
        '<div class="cb-table-wrap">'
        '<table class="cb-stat-table">'
        f'<thead><tr>{"".join(header_cells)}</tr></thead>'
        f'<tbody>{"".join(body_rows)}</tbody>'
        "</table>"
        "</div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


def render_audit_summary_banner(
    error_count: int,
    warning_count: int,
    info_count: int,
) -> None:
    """Render a compact glass status banner summarizing data quality & format audit findings."""
    if error_count == 0 and warning_count == 0 and info_count == 0:
        st.markdown(
            """
            <div class="cb-audit-bar">
                <div class="cb-audit-pills">
                    <span class="cb-pill-ok">✓ 資料格式與數值品質檢核通過</span>
                </div>
                <span style="font-size:0.8rem; color:#A1A1AA;">未偵測到格式錯誤、混雜非數值文字、偽缺失值或極端異常編碼</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    pills: List[str] = []
    if error_count > 0:
        pills.append(f'<span class="cb-pill-err">● 嚴重錯誤 {error_count} 項</span>')
    if warning_count > 0:
        pills.append(f'<span class="cb-pill-warn">▲ 格式警告 {warning_count} 項</span>')
    if info_count > 0:
        pills.append(f'<span class="cb-pill-info">◆ 異常提醒 {info_count} 項</span>')

    st.markdown(
        f"""
        <div class="cb-audit-bar">
            <div class="cb-audit-pills">{"".join(pills)}</div>
            <span style="font-size:0.8rem; color:#D4D4D8;">請檢視下方明細，避免錯誤格式或異常值影響統計 p 值與繪圖</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_paper_figure_frame(
    png_bytes: bytes,
    fig_width: float,
    fig_height: float,
    dpi: int,
    font_family: str,
    chart_type: str,
) -> None:
    """Render the publication-ready Seaborn chart inside an isolated pure-white (#FFFFFF) gallery sheet."""
    b64_png = base64.b64encode(png_bytes).decode("ascii")
    frame_html = f"""
    <div class="cb-paper-shell">
        <div class="cb-paper-meta-top">
            <span class="cb-paper-badge">PUBLICATION CANVAS · PURE WHITE (#FFFFFF)</span>
            <span>{html.escape(chart_type)}</span>
        </div>
        <div class="cb-paper-img-box">
            <img src="data:image/png;base64,{b64_png}" alt="Publication-Ready Seaborn Figure"/>
        </div>
        <div class="cb-paper-meta-bottom">
            <span>SIZE {fig_width:.2f} × {fig_height:.2f} in</span>
            <span>RESOLUTION {dpi} DPI</span>
            <span>FONT {html.escape(font_family)}</span>
            <span>EXPORT bbox_inches='tight'</span>
        </div>
    </div>
    """
    st.markdown(frame_html, unsafe_allow_html=True)
