"""Cosmic AI Glassmorphic SaaS UI theme, SVG illustrations, gauges, and Plotly helpers."""

from __future__ import annotations

import html
from typing import Any, Iterable

import plotly.graph_objects as go
import streamlit as st

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Caveat:wght@600;700&display=swap');

:root {
    --sia-bg-deep: #07091B;
    --sia-bg-card: rgba(16, 20, 48, 0.74);
    --sia-border: rgba(139, 92, 246, 0.26);
    --sia-purple: #7C3AED;
    --sia-indigo: #4F46E5;
    --sia-blue: #3B82F6;
    --sia-cyan: #38BDF8;
    --sia-green: #22C55E;
    --sia-amber: #F59E0B;
}

html, body, [class*="css"] {
    font-family: 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* Cosmic Nebula & Subtle Starfield Background */
.stApp {
    background:
        radial-gradient(circle at 15% 12%, rgba(124, 58, 237, 0.22) 0%, transparent 42%),
        radial-gradient(circle at 85% 18%, rgba(56, 189, 248, 0.16) 0%, transparent 38%),
        radial-gradient(circle at 78% 85%, rgba(99, 102, 241, 0.20) 0%, transparent 44%),
        radial-gradient(circle at 20% 80%, rgba(139, 92, 246, 0.12) 0%, transparent 40%),
        linear-gradient(155deg, #060818 0%, #0B0F29 48%, #101136 100%) !important;
    background-attachment: fixed !important;
}

.stApp::before {
    content: "";
    position: fixed;
    inset: 0;
    pointer-events: none;
    background-image:
        radial-gradient(rgba(255, 255, 255, 0.25) 1px, transparent 1px),
        radial-gradient(rgba(165, 180, 252, 0.18) 1px, transparent 1px);
    background-size: 68px 68px, 110px 110px;
    background-position: 0 0, 34px 48px;
    opacity: 0.35;
    z-index: 0;
}

.block-container {
    padding-top: 1.25rem;
    padding-bottom: 3rem;
    max-width: 1260px;
    position: relative;
    z-index: 1;
}

/* Hide Streamlit Deploy button, main menu, and footer clutter while keeping sidebar toggle */
#MainMenu {display: none !important;}
[data-testid="stMainMenu"] {display: none !important;}
[data-testid="stAppDeployButton"],
.stAppDeployButton,
[data-testid="stToolbarActions"] {display: none !important;}
footer {visibility: hidden !important;}
header[data-testid="stHeader"] {
    background: transparent !important;
}

/* ======================== PREMIUM BUTTONS ======================== */
.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button {
    border-radius: 12px !important;
    font-weight: 600 !important;
    font-size: 0.92rem !important;
    letter-spacing: 0.01em !important;
    padding: 0.62rem 1.2rem !important;
    min-height: 2.75rem !important;
    transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

.stButton > button[kind="primary"],
[data-testid="stFormSubmitButton"] > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"],
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #8B5CF6 0%, #6366F1 52%, #3B82F6 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(196, 181, 253, 0.45) !important;
    box-shadow: 0 8px 24px -4px rgba(124, 58, 237, 0.62) !important;
}
.stButton > button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover,
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"]:hover {
    background: linear-gradient(135deg, #9333EA 0%, #4F46E5 50%, #2563EB 100%) !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 12px 28px -4px rgba(124, 58, 237, 0.80) !important;
}

.stButton > button[kind="secondary"],
.stButton > button[data-testid="stBaseButton-secondary"],
.stDownloadButton > button {
    background: rgba(20, 26, 62, 0.78) !important;
    color: #E2E8F0 !important;
    border: 1px solid rgba(139, 92, 246, 0.34) !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.28) !important;
}
.stButton > button[kind="secondary"]:hover,
.stButton > button[data-testid="stBaseButton-secondary"]:hover,
.stDownloadButton > button:hover {
    background: rgba(38, 45, 96, 0.92) !important;
    border-color: rgba(167, 139, 250, 0.75) !important;
    color: #FFFFFF !important;
    transform: translateY(-1px) !important;
}

.stButton > button:active,
.stDownloadButton > button:active {
    transform: translateY(0px) scale(0.99) !important;
}

/* ======================== SIDEBAR NAVIGATION ======================== */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #090C24 0%, #0D1132 55%, #111138 100%) !important;
    border-right: 1px solid rgba(139, 92, 246, 0.24) !important;
    box-shadow: 8px 0 32px rgba(0, 0, 0, 0.35);
}
[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 0.35rem;
}
[data-testid="stSidebar"] [role="radiogroup"] label {
    border-radius: 12px !important;
    padding: 0.56rem 0.9rem !important;
    border: 1px solid transparent !important;
    transition: all 0.18s ease !important;
    margin-bottom: 3px;
    width: 100%;
}
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child {
    display: none !important;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: rgba(124, 58, 237, 0.18) !important;
    border-color: rgba(139, 92, 246, 0.36) !important;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(135deg, #7C3AED 0%, #4F46E5 55%, #3B82F6 100%) !important;
    border-color: rgba(196, 181, 253, 0.45) !important;
    box-shadow: 0 6px 20px -4px rgba(124, 58, 237, 0.65) !important;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
    color: #FFFFFF !important;
    font-weight: 700 !important;
}

.sia-sidebar-brand {
    display: flex;
    align-items: center;
    gap: 0.72rem;
    padding: 0.45rem 0.25rem 0.75rem 0.25rem;
}
.sia-sidebar-brand .t {
    font-size: 1.02rem;
    font-weight: 800;
    line-height: 1.22;
    color: #F8FAFC;
    letter-spacing: -0.01em;
}
.sia-sidebar-brand .s {
    font-size: 0.72rem;
    color: #A5B4FC;
    font-weight: 600;
    margin-top: 2px;
}
.sia-sidebar-promo {
    margin-top: 0.9rem;
    background: radial-gradient(circle at top right, rgba(124, 58, 237, 0.28), transparent 60%),
                linear-gradient(145deg, rgba(22, 26, 62, 0.92), rgba(14, 18, 44, 0.96));
    border: 1px solid rgba(139, 92, 246, 0.34);
    border-radius: 16px;
    padding: 0.85rem 0.95rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
    box-shadow: 0 10px 26px -12px rgba(124, 58, 237, 0.55);
}
.sia-sidebar-promo .title {
    font-family: 'Caveat', cursive, sans-serif;
    font-size: 1.28rem;
    font-weight: 700;
    color: #FDE68A;
    line-height: 1.1;
}
.sia-sidebar-promo .sub {
    font-size: 0.78rem;
    color: #CBD5E1;
    margin-top: 2px;
    font-weight: 600;
}

/* ======================== INPUTS, TABS & CARDS ======================== */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] > div > div {
    border-radius: 12px !important;
    border: 1px solid rgba(139, 92, 246, 0.28) !important;
    background-color: rgba(13, 17, 42, 0.85) !important;
    color: #F8FAFC !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: #8B5CF6 !important;
    box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.26) !important;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 0.5rem;
    background: rgba(14, 18, 46, 0.78);
    padding: 0.4rem;
    border-radius: 14px;
    border: 1px solid rgba(139, 92, 246, 0.24);
}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none !important;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 10px !important;
    padding: 0.55rem 1.25rem !important;
    min-height: 2.45rem !important;
    font-weight: 700 !important;
    white-space: nowrap !important;
    flex: 1 1 0% !important;
    justify-content: center !important;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #7C3AED 0%, #3B82F6 100%) !important;
    color: #FFFFFF !important;
}

/* Colorful Glassmorphic Metric Cards (matching the 4 colored KPI cards in mockup) */
div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > div[data-testid="stColumn"]:nth-child(1) [data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(120, 74, 24, 0.42) 0%, rgba(20, 22, 52, 0.88) 72%) !important;
    border: 1px solid rgba(245, 158, 11, 0.40) !important;
    border-top: 3px solid #F59E0B !important;
}
div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > div[data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(37, 99, 235, 0.38) 0%, rgba(20, 22, 52, 0.88) 72%) !important;
    border: 1px solid rgba(59, 130, 246, 0.42) !important;
    border-top: 3px solid #3B82F6 !important;
}
div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > div[data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.34) 0%, rgba(20, 22, 52, 0.88) 72%) !important;
    border: 1px solid rgba(34, 197, 94, 0.42) !important;
    border-top: 3px solid #10B981 !important;
}
div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > div[data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(139, 92, 246, 0.36) 0%, rgba(20, 22, 52, 0.88) 72%) !important;
    border: 1px solid rgba(167, 139, 250, 0.42) !important;
    border-top: 3px solid #A855F7 !important;
}

[data-testid="stMetric"] {
    border-radius: 16px !important;
    padding: 1rem 1.15rem !important;
    box-shadow: 0 12px 28px -12px rgba(0, 0, 0, 0.60) !important;
    backdrop-filter: blur(12px);
}
[data-testid="stMetricValue"] {
    font-variant-numeric: tabular-nums;
    font-weight: 800 !important;
    font-size: 1.75rem !important;
    color: #FFFFFF !important;
}
[data-testid="stMetricLabel"] p {
    color: #CBD5E1 !important;
    font-weight: 600 !important;
    font-size: 0.84rem !important;
}

[data-testid="stExpander"] {
    background: rgba(14, 18, 48, 0.68) !important;
    border: 1px solid rgba(139, 92, 246, 0.24) !important;
    border-radius: 14px !important;
}

/* ======================== TOP GREETING HEADER ======================== */
.sia-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.85rem;
    padding: 0.72rem 1.15rem;
    margin-bottom: 1rem;
    border-radius: 16px;
    background: rgba(14, 18, 48, 0.76);
    border: 1px solid rgba(139, 92, 246, 0.26);
    box-shadow: 0 10px 28px -16px rgba(124, 58, 237, 0.5);
    backdrop-filter: blur(12px);
}
.sia-topbar-left .greet {
    font-size: 1.08rem;
    font-weight: 800;
    color: #F8FAFC;
    letter-spacing: -0.01em;
}
.sia-topbar-left .sub {
    font-size: 0.79rem;
    color: #94A3B8;
    margin-top: 1px;
}
.sia-topbar-right {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    flex-wrap: wrap;
}
.sia-avatar-chip {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.26rem 0.72rem 0.26rem 0.32rem;
    border-radius: 999px;
    background: rgba(124, 58, 237, 0.24);
    border: 1px solid rgba(167, 139, 250, 0.42);
    color: #F8FAFC;
    font-size: 0.8rem;
    font-weight: 700;
}
.sia-avatar-dot {
    width: 24px;
    height: 24px;
    border-radius: 50%;
    background: linear-gradient(135deg, #8B5CF6, #38BDF8);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 0.74rem;
    font-weight: 800;
    color: #FFFFFF;
}

/* ======================== HERO BANNER WITH AI ROBOT ======================== */
.sia-hero {
    position: relative;
    overflow: hidden;
    background:
        radial-gradient(circle at 82% 45%, rgba(56, 189, 248, 0.24), transparent 45%),
        radial-gradient(circle at 18% 15%, rgba(139, 92, 246, 0.32), transparent 55%),
        linear-gradient(135deg, rgba(16, 20, 56, 0.94) 0%, rgba(28, 24, 72, 0.90) 60%, rgba(18, 28, 68, 0.94) 100%);
    border: 1px solid rgba(139, 92, 246, 0.38);
    border-radius: 22px;
    padding: 1.55rem 2rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 22px 48px -20px rgba(99, 102, 241, 0.62);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1.5rem;
    flex-wrap: wrap;
}
.sia-hero-content {
    flex: 1 1 420px;
}
.sia-hero-visual {
    display: flex;
    align-items: center;
    gap: 0.8rem;
    flex-shrink: 0;
}
.sia-handwritten {
    font-family: 'Caveat', cursive, sans-serif;
    font-size: 1.45rem;
    font-weight: 700;
    color: #E0E7FF;
    line-height: 1.15;
    transform: rotate(-4deg);
    text-shadow: 0 0 18px rgba(139, 92, 246, 0.65);
}
.sia-hero-badge {
    display: inline-block;
    font-size: 0.73rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #C4B5FD;
    background: rgba(124, 58, 237, 0.26);
    border: 1px solid rgba(167, 139, 250, 0.42);
    border-radius: 999px;
    padding: 0.26rem 0.85rem;
    margin-bottom: 0.65rem;
}
.sia-hero h1 {
    font-size: 2.02rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: #FFFFFF;
    margin: 0.1rem 0 0.45rem 0;
    line-height: 1.18;
}
.sia-hero h1 span.accent {
    background: linear-gradient(90deg, #C4B5FD, #60A5FA);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.sia-hero p {
    margin: 0;
    font-size: 0.96rem;
    color: #CBD5E1;
    line-height: 1.58;
    max-width: 640px;
}

/* ======================== GLASS CARDS & ACTIVITY ======================== */
.sia-glass-card {
    background: rgba(14, 18, 48, 0.74);
    border: 1px solid rgba(139, 92, 246, 0.28);
    border-radius: 18px;
    padding: 1.25rem 1.35rem;
    box-shadow: 0 14px 34px -18px rgba(0, 0, 0, 0.65);
    backdrop-filter: blur(12px);
    margin-bottom: 1rem;
}
.sia-card-title {
    font-size: 1.04rem;
    font-weight: 700;
    color: #F8FAFC;
    margin-bottom: 0.75rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.sia-activity-item {
    display: flex;
    align-items: center;
    gap: 0.85rem;
    padding: 0.72rem 0.85rem;
    border-radius: 13px;
    background: rgba(23, 28, 66, 0.68);
    border: 1px solid rgba(148, 163, 184, 0.14);
    margin-bottom: 0.62rem;
}
.sia-activity-icon {
    width: 36px;
    height: 36px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    flex-shrink: 0;
}
.sia-act-green { background: rgba(16, 185, 129, 0.20); border: 1px solid rgba(52, 211, 153, 0.40); color: #6EE7B7; }
.sia-act-blue  { background: rgba(59, 130, 246, 0.22); border: 1px solid rgba(96, 165, 250, 0.40); color: #93C5FD; }
.sia-act-purple{ background: rgba(139, 92, 246, 0.24); border: 1px solid rgba(167, 139, 250, 0.42); color: #C4B5FD; }
.sia-activity-title { font-size: 0.88rem; font-weight: 700; color: #F1F5F9; }
.sia-activity-sub { font-size: 0.77rem; color: #94A3B8; margin-top: 2px; }

.sia-feature-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.95rem;
    margin: 0.9rem 0 1.25rem 0;
}
@media (max-width: 820px) {
    .sia-feature-grid { grid-template-columns: 1fr; }
}
.sia-feature-card {
    background: linear-gradient(155deg, rgba(20, 25, 62, 0.80), rgba(12, 16, 40, 0.88));
    border: 1px solid rgba(139, 92, 246, 0.26);
    border-radius: 16px;
    padding: 1.05rem 1.2rem;
    transition: transform 0.18s ease, border-color 0.18s ease;
}
.sia-feature-card:hover {
    transform: translateY(-2px);
    border-color: rgba(167, 139, 250, 0.55);
}
.sia-feature-card .title {
    font-size: 0.96rem;
    font-weight: 700;
    color: #F8FAFC;
    margin-bottom: 0.32rem;
}
.sia-feature-card .desc {
    font-size: 0.84rem;
    color: #94A3B8;
    line-height: 1.5;
}

/* ======================== MOCK INTERVIEW STUDIO ======================== */
.sia-live-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.75rem;
    background: rgba(14, 18, 48, 0.82);
    border: 1px solid rgba(139, 92, 246, 0.30);
    border-radius: 16px;
    padding: 0.72rem 1.15rem;
    margin-bottom: 1rem;
}
.sia-live-dot {
    display: inline-flex;
    align-items: center;
    gap: 0.42rem;
    background: rgba(220, 38, 38, 0.22);
    border: 1px solid rgba(248, 113, 113, 0.5);
    color: #FCA5A5;
    padding: 0.24rem 0.72rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
}
.sia-live-pulse {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #EF4444;
    box-shadow: 0 0 10px #EF4444;
    animation: siaPulse 1.3s infinite ease-in-out;
}
@keyframes siaPulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.45; transform: scale(1.25); }
}

.sia-question-card {
    background:
        radial-gradient(circle at 50% 0%, rgba(56, 189, 248, 0.16), transparent 55%),
        linear-gradient(145deg, rgba(22, 27, 68, 0.94), rgba(12, 16, 42, 0.96));
    border: 1px solid rgba(139, 92, 246, 0.38);
    border-left: 5px solid #8B5CF6;
    border-radius: 18px;
    padding: 1.35rem 1.55rem;
    margin: 0.75rem 0 1rem 0;
    box-shadow: 0 16px 38px -16px rgba(99, 102, 241, 0.55);
}
.sia-question-text {
    font-size: 1.32rem;
    font-weight: 800;
    color: #FFFFFF;
    line-height: 1.44;
    margin: 0.55rem 0 0.75rem 0;
}

/* ======================== PILLS & SCORE RESULT SHOWCASE ======================== */
.sia-pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
    margin: 0.25rem 0 0.55rem 0;
}
.sia-pill {
    display: inline-block;
    font-size: 0.78rem;
    font-weight: 600;
    border-radius: 999px;
    padding: 0.25rem 0.78rem;
    border: 1px solid rgba(148, 163, 184, 0.30);
    background: rgba(148, 163, 184, 0.14);
    color: #E2E8F0;
}
.sia-pill-blue   { color: #93C5FD; border-color: rgba(59, 130, 246, 0.48); background: rgba(37, 99, 235, 0.22); }
.sia-pill-green  { color: #86EFAC; border-color: rgba(34, 197, 94, 0.48);  background: rgba(22, 163, 74, 0.22); }
.sia-pill-amber  { color: #FCD34D; border-color: rgba(245, 158, 11, 0.48); background: rgba(217, 119, 6, 0.22); }
.sia-pill-purple { color: #C4B5FD; border-color: rgba(139, 92, 246, 0.48); background: rgba(124, 58, 237, 0.24); }

.sia-score-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 1.2rem;
    border-radius: 18px;
    padding: 1.15rem 1.45rem;
    background: linear-gradient(135deg, rgba(24, 28, 68, 0.92), rgba(13, 17, 44, 0.96));
    border: 1px solid rgba(139, 92, 246, 0.38);
    margin-bottom: 1.1rem;
    box-shadow: 0 14px 32px -14px rgba(124, 58, 237, 0.55);
}
.sia-ring-wrap {
    display: flex;
    align-items: center;
    gap: 1.1rem;
}
.sia-ring-label {
    font-size: 0.80rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #A5B4FC;
    font-weight: 700;
}
.sia-ring-title {
    font-size: 1.32rem;
    font-weight: 800;
    color: #F8FAFC;
    margin-top: 0.1rem;
}

.sia-result-showcase {
    display: grid;
    grid-template-columns: 230px 1.25fr 1fr;
    gap: 1.15rem;
    background:
        radial-gradient(circle at 12% 45%, rgba(16, 185, 129, 0.14), transparent 40%),
        radial-gradient(circle at 88% 20%, rgba(139, 92, 246, 0.22), transparent 45%),
        linear-gradient(145deg, rgba(16, 20, 52, 0.95), rgba(11, 14, 38, 0.98));
    border: 1px solid rgba(139, 92, 246, 0.38);
    border-radius: 22px;
    padding: 1.4rem 1.5rem;
    margin-bottom: 1rem;
    box-shadow: 0 20px 44px -18px rgba(0, 0, 0, 0.72);
}
@media (max-width: 960px) {
    .sia-result-showcase { grid-template-columns: 1fr; }
}
.sia-result-gauge-col {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 16px;
    padding: 1.1rem 0.9rem;
}
.sia-ribbon {
    display: inline-block;
    margin-top: 0.55rem;
    padding: 0.3rem 1.15rem;
    background: linear-gradient(135deg, #FBBF24, #D97706);
    color: #1E1B4B;
    font-weight: 800;
    font-size: 0.88rem;
    border-radius: 999px;
    box-shadow: 0 6px 16px rgba(245, 158, 11, 0.45);
}
.sia-bar-row {
    margin-bottom: 0.82rem;
}
.sia-bar-meta {
    display: flex;
    justify-content: space-between;
    font-size: 0.85rem;
    font-weight: 600;
    color: #E2E8F0;
    margin-bottom: 0.32rem;
}
.sia-bar-track {
    height: 10px;
    border-radius: 999px;
    background: rgba(148, 163, 184, 0.16);
    overflow: hidden;
}
.sia-bar-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #38BDF8 0%, #22C55E 100%);
    box-shadow: 0 0 12px rgba(34, 197, 94, 0.55);
}

.sia-suggestion-strip {
    display: flex;
    align-items: center;
    gap: 0.85rem;
    background: rgba(22, 26, 62, 0.86);
    border: 1px solid rgba(251, 191, 36, 0.35);
    border-radius: 14px;
    padding: 0.85rem 1.15rem;
    margin-bottom: 1.1rem;
    color: #E2E8F0;
    font-size: 0.9rem;
}

.sia-motivation-banner {
    text-align: center;
    background: linear-gradient(90deg, rgba(16, 185, 129, 0.14), rgba(59, 130, 246, 0.18), rgba(124, 58, 237, 0.16));
    border: 1px solid rgba(56, 189, 248, 0.32);
    border-radius: 14px;
    padding: 0.8rem 1.1rem;
    color: #E0F2FE;
    font-weight: 600;
    font-size: 0.92rem;
    margin: 0.85rem 0 1.1rem 0;
}

/* ======================== RESUME DROPZONE CARD ======================== */
.sia-resume-drop-hero {
    background: radial-gradient(circle at top center, rgba(56, 189, 248, 0.16), transparent 60%),
                rgba(14, 18, 48, 0.78);
    border: 2px dashed rgba(96, 165, 250, 0.45);
    border-radius: 18px;
    padding: 1.35rem 1.2rem;
    text-align: center;
    margin-bottom: 0.85rem;
}
.sia-resume-drop-hero h3 {
    margin: 0.45rem 0 0.2rem 0;
    font-size: 1.06rem;
    font-weight: 700;
    color: #F8FAFC;
}
.sia-resume-drop-hero p {
    margin: 0;
    font-size: 0.82rem;
    color: #94A3B8;
}

/* ======================== AUTH STUDIO (COHESIVE COSMIC GLASSMORPHISM) ======================== */
@keyframes siaFloat {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-6px); }
}
.sia-robot-float {
    animation: siaFloat 4s ease-in-out infinite;
    filter: drop-shadow(0 14px 28px rgba(56, 189, 248, 0.28));
}
.sia-auth-brand {
    background:
        radial-gradient(circle at 20% 48%, rgba(56, 189, 248, 0.22), transparent 48%),
        radial-gradient(circle at 85% 15%, rgba(139, 92, 246, 0.36), transparent 55%),
        linear-gradient(155deg, rgba(13, 17, 48, 0.94) 0%, rgba(24, 21, 70, 0.92) 100%);
    border: 1px solid rgba(139, 92, 246, 0.42);
    border-radius: 26px;
    padding: 2rem 2rem;
    min-height: 490px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 26px 58px -20px rgba(79, 70, 229, 0.65);
    backdrop-filter: blur(14px);
}
.sia-auth-brand h2 {
    font-size: 2.02rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: #FFFFFF;
    margin: 0.45rem 0 0.3rem 0;
    line-height: 1.15;
}
.sia-auth-brand h2 span.grad {
    background: linear-gradient(90deg, #C4B5FD 0%, #38BDF8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.sia-auth-brand p.lead {
    font-size: 0.96rem;
    color: #CBD5E1;
    font-weight: 500;
    margin: 0 0 1.05rem 0;
    line-height: 1.5;
}
.sia-auth-feature-tile {
    display: flex;
    align-items: center;
    gap: 0.72rem;
    padding: 0.62rem 0.85rem;
    border-radius: 14px;
    background: rgba(15, 20, 54, 0.68);
    border: 1px solid rgba(139, 92, 246, 0.24);
    margin-bottom: 0.58rem;
    transition: transform 0.18s ease, border-color 0.18s ease;
}
.sia-auth-feature-tile:hover {
    transform: translateX(3px);
    border-color: rgba(56, 189, 248, 0.52);
}
.sia-auth-feature-tile .ic {
    width: 30px;
    height: 30px;
    border-radius: 10px;
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.35), rgba(56, 189, 248, 0.30));
    border: 1px solid rgba(167, 139, 250, 0.45);
    color: #E0F2FE;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 0.88rem;
    flex-shrink: 0;
}
.sia-auth-feature-tile .t {
    font-size: 0.88rem;
    font-weight: 700;
    color: #F8FAFC;
}
.sia-auth-feature-tile .s {
    font-size: 0.75rem;
    color: #94A3B8;
}

/* Cohesive Cosmic Glassmorphic Auth Form Panel */
div[data-testid="stColumn"]:has(.sia-auth-glass-anchor) {
    background:
        radial-gradient(circle at top right, rgba(124, 58, 237, 0.24), transparent 55%),
        radial-gradient(circle at bottom left, rgba(56, 189, 248, 0.14), transparent 55%),
        linear-gradient(155deg, rgba(16, 20, 54, 0.92) 0%, rgba(10, 13, 38, 0.96) 100%) !important;
    border-radius: 26px !important;
    padding: 1.9rem 2rem 1.85rem 2rem !important;
    box-shadow: 0 28px 64px -16px rgba(0, 0, 0, 0.78), 0 0 46px rgba(124, 58, 237, 0.32) !important;
    border: 1px solid rgba(139, 92, 246, 0.44) !important;
    backdrop-filter: blur(16px);
}
div[data-testid="stColumn"]:has(.sia-auth-glass-anchor) [data-testid="stTextInput"] [data-baseweb="input"] {
    background-color: rgba(7, 10, 28, 0.85) !important;
    border: 1.5px solid rgba(139, 92, 246, 0.34) !important;
    border-radius: 12px !important;
    box-shadow: none !important;
}
div[data-testid="stColumn"]:has(.sia-auth-glass-anchor) [data-testid="stTextInput"] [data-baseweb="base-input"] {
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
}
div[data-testid="stColumn"]:has(.sia-auth-glass-anchor) [data-testid="stTextInput"] input {
    background-color: transparent !important;
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
    border: none !important;
    padding-top: 0.6rem !important;
    padding-bottom: 0.6rem !important;
}
div[data-testid="stColumn"]:has(.sia-auth-glass-anchor) [data-testid="stTextInput"] input::placeholder {
    color: #94A3B8 !important;
    -webkit-text-fill-color: #94A3B8 !important;
    opacity: 1 !important;
}
div[data-testid="stColumn"]:has(.sia-auth-glass-anchor) [data-testid="stTextInput"] button {
    background-color: transparent !important;
    color: #A5B4FC !important;
    border: none !important;
}
div[data-testid="stColumn"]:has(.sia-auth-glass-anchor) [data-testid="stTextInput"] button svg {
    fill: #A5B4FC !important;
    color: #A5B4FC !important;
}
div[data-testid="stColumn"]:has(.sia-auth-glass-anchor) [data-testid="stTextInput"] [data-baseweb="input"]:focus-within {
    border-color: #38BDF8 !important;
    box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.22) !important;
}
div[data-testid="stColumn"]:has(.sia-auth-glass-anchor) [data-testid="stForm"] {
    border: none !important;
    padding: 0.25rem 0 0 0 !important;
    background: transparent !important;
}
.sia-auth-card-hdr {
    text-align: center;
    margin-bottom: 0.95rem;
}
.sia-auth-icon-ring {
    width: 48px;
    height: 48px;
    border-radius: 15px;
    margin: 0 auto 0.65rem auto;
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.35), rgba(56, 189, 248, 0.28));
    border: 1px solid rgba(167, 139, 250, 0.50);
    box-shadow: 0 8px 24px -6px rgba(124, 58, 237, 0.65);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.35rem;
}
.sia-auth-card-hdr .h {
    font-size: 1.48rem;
    font-weight: 800;
    color: #FFFFFF !important;
    letter-spacing: -0.015em;
}
.sia-auth-card-hdr .s {
    font-size: 0.85rem;
    color: #A5B4FC !important;
    margin-top: 3px;
}
.sia-auth-footer-note {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.55rem;
    flex-wrap: wrap;
    margin-top: 0.95rem;
    padding-top: 0.9rem;
    border-top: 1px solid rgba(139, 92, 246, 0.22);
    font-size: 0.78rem;
    color: #94A3B8;
    font-weight: 600;
}
.sia-auth-mini-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.32rem;
    padding: 0.24rem 0.68rem;
    border-radius: 999px;
    background: rgba(20, 26, 66, 0.82);
    border: 1px solid rgba(139, 92, 246, 0.32);
    color: #CBD5E1;
    font-size: 0.75rem;
    font-weight: 600;
}
</style>
"""


def compact_html(raw: str) -> str:
    """Strip leading indentation from multiline HTML so CommonMark never parses it as a code block."""
    return " ".join(line.strip() for line in raw.splitlines() if line.strip())


def inject_custom_theme() -> None:
    """Inject cohesive cosmic glassmorphic SaaS CSS styling once per render."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def get_brand_logo_svg() -> str:
    """Glowing microphone-AI emblem SVG for the sidebar brand header."""
    return compact_html("""
    <svg width="44" height="44" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="siaBrandGrad" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#8B5CF6"/>
          <stop offset="55%" stop-color="#4F46E5"/>
          <stop offset="100%" stop-color="#38BDF8"/>
        </linearGradient>
      </defs>
      <rect x="2" y="2" width="44" height="44" rx="14" fill="url(#siaBrandGrad)" fill-opacity="0.24" stroke="url(#siaBrandGrad)" stroke-width="2"/>
      <rect x="19" y="10" width="10" height="17" rx="5" fill="#E0E7FF"/>
      <path d="M14 23C14 28.5228 18.4772 33 24 33C29.5228 33 34 28.5228 34 23" stroke="#38BDF8" stroke-width="2.5" stroke-linecap="round"/>
      <path d="M24 33V38M19 38H29" stroke="#A5B4FC" stroke-width="2.5" stroke-linecap="round"/>
      <circle cx="36" cy="12" r="2.5" fill="#38BDF8"/>
    </svg>
    """)


def get_rocket_svg() -> str:
    """Cute glowing rocket SVG for the sidebar motivational card."""
    return compact_html("""
    <svg width="40" height="40" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M28 6C35 6 41 11 41 18C41 25 32 33 24 35L13 24C15 16 21 6 28 6Z" fill="#6366F1" stroke="#C4B5FD" stroke-width="2"/>
      <circle cx="29" cy="18" r="4" fill="#38BDF8" stroke="#FFFFFF" stroke-width="1.5"/>
      <path d="M14 25L8 28L12 34L17 31" fill="#A855F7"/>
      <path d="M23 34L20 40L14 36L17 31" fill="#A855F7"/>
      <path d="M11 33C8 36 7 40 7 41C8 41 12 40 15 37" fill="#FBBF24"/>
    </svg>
    """)


def get_ai_robot_svg(width: int = 165) -> str:
    """Cute glossy AI Robot Buddy with glowing cyan eyes and laptop."""
    return compact_html(f"""
    <svg width="{width}" height="{int(width * 0.88)}" viewBox="0 0 220 194" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="roboGlow" cx="50%" cy="45%" r="50%">
          <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.45"/>
          <stop offset="65%" stop-color="#7C3AED" stop-opacity="0.22"/>
          <stop offset="100%" stop-color="#0B0F29" stop-opacity="0"/>
        </radialGradient>
        <linearGradient id="roboBody" x1="60" y1="20" x2="160" y2="160" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#FFFFFF"/>
          <stop offset="100%" stop-color="#C7D2FE"/>
        </linearGradient>
        <linearGradient id="laptopLid" x1="55" y1="120" x2="165" y2="175" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#4F46E5"/>
          <stop offset="100%" stop-color="#1E1B4B"/>
        </linearGradient>
      </defs>
      <circle cx="110" cy="96" r="88" fill="url(#roboGlow)"/>
      <line x1="110" y1="16" x2="110" y2="30" stroke="#A5B4FC" stroke-width="4" stroke-linecap="round"/>
      <circle cx="110" cy="13" r="5" fill="#38BDF8"/>
      <rect x="46" y="54" width="14" height="32" rx="7" fill="#6366F1"/>
      <rect x="160" y="54" width="14" height="32" rx="7" fill="#6366F1"/>
      <rect x="58" y="30" width="104" height="76" rx="34" fill="url(#roboBody)"/>
      <rect x="70" y="46" width="80" height="44" rx="18" fill="#090D24" stroke="#6366F1" stroke-width="2"/>
      <circle cx="94" cy="64" r="7" fill="#38BDF8"/>
      <circle cx="126" cy="64" r="7" fill="#38BDF8"/>
      <circle cx="92" cy="62" r="2.2" fill="#FFFFFF"/>
      <circle cx="124" cy="62" r="2.2" fill="#FFFFFF"/>
      <path d="M100 77C104 82 116 82 120 77" stroke="#38BDF8" stroke-width="3" stroke-linecap="round"/>
      <rect x="74" y="109" width="72" height="46" rx="20" fill="url(#roboBody)"/>
      <circle cx="110" cy="126" r="6" fill="#38BDF8" opacity="0.8"/>
      <rect x="48" y="114" width="24" height="14" rx="7" transform="rotate(24 48 114)" fill="#E0E7FF"/>
      <rect x="148" y="124" width="24" height="14" rx="7" transform="rotate(-24 148 124)" fill="#E0E7FF"/>
      <rect x="58" y="130" width="104" height="46" rx="8" fill="url(#laptopLid)" stroke="#818CF8" stroke-width="2"/>
      <path d="M46 176H174L168 184H52L46 176Z" fill="#6366F1"/>
      <circle cx="110" cy="153" r="6" fill="#38BDF8" opacity="0.9"/>
    </svg>
    """)


def get_waveform_svg() -> str:
    """Glowing cyan/purple audio waveform strip for the Interview Room."""
    heights = [12, 24, 16, 34, 22, 42, 28, 48, 30, 44, 18, 36, 26, 46, 32, 20, 38, 24, 14, 28, 40, 22, 16, 12]
    bars = []
    for idx, h in enumerate(heights):
        x = 6 + idx * 14
        y = (54 - h) / 2
        color = "#38BDF8" if idx % 3 != 0 else "#A78BFA"
        bars.append(f'<rect x="{x}" y="{y:.1f}" width="6" height="{h}" rx="3" fill="{color}" opacity="0.9"/>')
    return (
        '<svg width="100%" height="54" viewBox="0 0 348 54" preserveAspectRatio="none" '
        'xmlns="http://www.w3.org/2000/svg">' + "".join(bars) + "</svg>"
    )


def render_sidebar_brand() -> None:
    """Render the glowing sidebar brand header."""
    st.markdown(
        compact_html(f"""
        <div class="sia-sidebar-brand">
            {get_brand_logo_svg()}
            <div>
                <div class="t">Smart Interview<br/>Practice Assistant</div>
                <div class="s">AI Interview Studio</div>
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )


def render_sidebar_promo() -> None:
    """Render the motivational Dream Big card at the bottom of the sidebar."""
    st.markdown(
        compact_html(f"""
        <div class="sia-sidebar-promo">
            {get_rocket_svg()}
            <div>
                <div class="title">Dream Big</div>
                <div class="sub">Prepare Smart!</div>
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )


def score_band(score: float) -> tuple[str, str]:
    """Return a neutral practice-band label and pill color class for a 0-100 score."""
    if score >= 80:
        return "Strong Practice", "sia-pill-green"
    if score >= 55:
        return "Good Foundation", "sia-pill-blue"
    return "Needs Review", "sia-pill-amber"


def render_pills(items: Iterable[tuple[str, str]]) -> str:
    """Build safe HTML pill badges from (text, css_variant) pairs."""
    spans = []
    for text, variant in items:
        safe = html.escape(str(text))
        spans.append(f'<span class="sia-pill {variant}">{safe}</span>')
    return f'<div class="sia-pill-row">{"".join(spans)}</div>'


def render_hero(badge: str, title: str, subtitle: str) -> None:
    """Render a cosmic hero banner with the glowing AI Robot Buddy."""
    st.markdown(
        compact_html(f"""
        <div class="sia-hero">
            <div class="sia-hero-content">
                <div class="sia-hero-badge">{html.escape(badge)}</div>
                <h1>{html.escape(title)}</h1>
                <p>{html.escape(subtitle)}</p>
            </div>
            <div class="sia-hero-visual">
                <div class="sia-handwritten">Be Confident,<br/>Be Prepared!</div>
                {get_ai_robot_svg(155)}
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )


def render_topbar(page_name: str, username: str | None, is_guest: bool, proctor_active: bool) -> None:
    """Render the greeting header bar with user avatar & status badges."""
    signed_in = bool(username and not is_guest)
    greeting = f"Hello, {username}! 👋" if signed_in else "Welcome to Smart Interview! 👋"
    subtext = (
        f"Ready to ace your next interview? • {page_name}"
        if signed_in
        else f"Sign in or create an account to unlock AI mock interviews • {page_name}"
    )
    avatar_initial = (username[0].upper() if signed_in and username else "?")
    avatar_label = username if signed_in and username else "Sign In Required"
    mode_pill = (
        '<span class="sia-pill sia-pill-green">● Live Proctor Armed</span>'
        if proctor_active
        else '<span class="sia-pill sia-pill-blue">● AI Studio Ready</span>'
    )
    st.markdown(
        compact_html(f"""
        <div class="sia-topbar">
            <div class="sia-topbar-left">
                <div class="greet">{html.escape(greeting)}</div>
                <div class="sub">{html.escape(subtext)}</div>
            </div>
            <div class="sia-topbar-right">
                {mode_pill}
                <span class="sia-avatar-chip">
                    <span class="sia-avatar-dot">{html.escape(avatar_initial)}</span>
                    {html.escape(avatar_label)}
                </span>
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )


def render_feature_grid(cards: list[tuple[str, str]]) -> None:
    """Render a 3-column feature highlight strip."""
    items_html = []
    for title, desc in cards:
        items_html.append(
            f'<div class="sia-feature-card"><div class="title">{html.escape(title)}</div>'
            f'<div class="desc">{html.escape(desc)}</div></div>'
        )
    st.markdown(f'<div class="sia-feature-grid">{"".join(items_html)}</div>', unsafe_allow_html=True)


def render_recent_activity(items: list[dict[str, str]]) -> None:
    """Render the Recent Activity card with glowing icon badges."""
    rows_html = []
    for item in items:
        tone = item.get("tone", "blue")
        cls = "sia-act-green" if tone == "green" else ("sia-act-purple" if tone == "purple" else "sia-act-blue")
        icon = html.escape(item.get("icon", "✓"))
        title = html.escape(item.get("title", ""))
        sub = html.escape(item.get("subtitle", ""))
        rows_html.append(
            f'<div class="sia-activity-item"><div class="sia-activity-icon {cls}">{icon}</div>'
            f'<div><div class="sia-activity-title">{title}</div><div class="sia-activity-sub">{sub}</div></div></div>'
        )
    st.markdown(
        compact_html(f"""
        <div class="sia-glass-card">
            <div class="sia-card-title"><span>📋 Recent Activity</span></div>
            {"".join(rows_html)}
        </div>
        """),
        unsafe_allow_html=True,
    )


def render_score_banner(
    score: float,
    caption: str,
    title: str,
    pills: Iterable[tuple[str, str]],
) -> None:
    """Render a circular SVG progress ring paired with score metadata pills."""
    clamped = max(0.0, min(100.0, float(score)))
    radius = 34
    circumference = 2 * 3.14159265 * radius
    offset = circumference * (1.0 - clamped / 100.0)
    stroke_color = "#22C55E" if clamped >= 80 else ("#38BDF8" if clamped >= 55 else "#F59E0B")

    svg = compact_html(f"""
    <svg width="86" height="86" viewBox="0 0 86 86" aria-label="Practice score {clamped:.1f} out of 100">
      <circle cx="43" cy="43" r="{radius}" fill="none" stroke="rgba(148,163,184,0.20)" stroke-width="8"/>
      <circle cx="43" cy="43" r="{radius}" fill="none" stroke="{stroke_color}" stroke-width="8"
              stroke-linecap="round" stroke-dasharray="{circumference:.2f}"
              stroke-dashoffset="{offset:.2f}" transform="rotate(-90 43 43)"/>
      <text x="43" y="48" text-anchor="middle" fill="#FFFFFF" font-size="18" font-weight="800">{clamped:.0f}</text>
    </svg>
    """)
    st.markdown(
        compact_html(f"""
        <div class="sia-score-banner">
            <div class="sia-ring-wrap">
                {svg}
                <div>
                    <div class="sia-ring-label">{html.escape(caption)}</div>
                    <div class="sia-ring-title">{html.escape(title)} ({clamped:.1f} / 100)</div>
                </div>
            </div>
            <div>{render_pills(pills)}</div>
        </div>
        """),
        unsafe_allow_html=True,
    )


def render_result_showcase(
    overall_score: float,
    rubric_avgs: dict[str, float],
    strengths: list[str],
    improvements: list[str],
    suggestion: str,
) -> None:
    """Render the 3-column 'Your Interview Result' panel matching the cosmic UI mockup."""
    clamped = max(0.0, min(100.0, float(overall_score)))
    ribbon = "Excellent!" if clamped >= 80 else ("Great Progress!" if clamped >= 65 else ("Good Foundation" if clamped >= 50 else "Keep Practicing"))
    stroke = "#22C55E" if clamped >= 80 else ("#38BDF8" if clamped >= 55 else "#F59E0B")
    r = 46
    c = 2 * 3.14159265 * r
    off = c * (1.0 - clamped / 100.0)

    ring_svg = compact_html(f"""
    <svg width="118" height="118" viewBox="0 0 118 118">
      <circle cx="59" cy="59" r="{r}" fill="none" stroke="rgba(148,163,184,0.18)" stroke-width="11"/>
      <circle cx="59" cy="59" r="{r}" fill="none" stroke="{stroke}" stroke-width="11"
              stroke-linecap="round" stroke-dasharray="{c:.2f}" stroke-dashoffset="{off:.2f}"
              transform="rotate(-90 59 59)"/>
      <text x="59" y="57" text-anchor="middle" fill="#FFFFFF" font-size="25" font-weight="800">{clamped:.0f}</text>
      <text x="59" y="74" text-anchor="middle" fill="#94A3B8" font-size="11" font-weight="600">/ 100 Overall</text>
    </svg>
    """)

    bars_html = []
    for label, val in rubric_avgs.items():
        v = max(0.0, min(100.0, float(val)))
        bars_html.append(
            f'<div class="sia-bar-row"><div class="sia-bar-meta"><span>{html.escape(label)}</span><span>{v:.0f}%</span></div>'
            f'<div class="sia-bar-track"><div class="sia-bar-fill" style="width:{v:.1f}%;"></div></div></div>'
        )

    strength_lines = "".join(
        f'<div style="display:flex;gap:8px;align-items:flex-start;margin-bottom:6px;font-size:0.85rem;color:#E2E8F0;">'
        f'<span style="color:#22C55E;font-weight:800;">✔</span><span>{html.escape(s)}</span></div>'
        for s in strengths[:4]
    ) or '<div style="font-size:0.84rem;color:#94A3B8;">Complete more questions to surface strengths.</div>'

    improve_lines = "".join(
        f'<div style="display:flex;gap:8px;align-items:flex-start;margin-bottom:5px;font-size:0.84rem;color:#FDE68A;">'
        f'<span>▲</span><span>{html.escape(m)}</span></div>'
        for m in improvements[:4]
    ) or '<div style="font-size:0.84rem;color:#86EFAC;">No major concept gaps detected!</div>'

    st.markdown(
        compact_html(f"""
        <div class="sia-result-showcase">
            <div class="sia-result-gauge-col">
                {ring_svg}
                <div class="sia-ribbon">{html.escape(ribbon)}</div>
            </div>
            <div>
                <div style="font-size:0.98rem;font-weight:700;color:#F8FAFC;margin-bottom:0.8rem;">Detailed Analysis</div>
                {"".join(bars_html)}
            </div>
            <div>
                <div style="font-size:0.95rem;font-weight:700;color:#F8FAFC;margin-bottom:0.55rem;">★ Strengths</div>
                {strength_lines}
                <div style="font-size:0.92rem;font-weight:700;color:#FCD34D;margin:0.85rem 0 0.45rem 0;">⚠ Areas to Improve</div>
                {improve_lines}
            </div>
        </div>
        <div class="sia-suggestion-strip">
            <span style="font-size:1.25rem;">💡</span>
            <div><strong>Smart Suggestion:</strong> {html.escape(suggestion)}</div>
        </div>
        """),
        unsafe_allow_html=True,
    )


def render_interview_header(title: str, q_num: int, total_q: int, is_live: bool = True) -> None:
    """Render the live interview header bar with pulsing live badge and question progress."""
    live_badge = (
        '<span class="sia-live-dot"><span class="sia-live-pulse"></span> Live</span>'
        if is_live
        else '<span class="sia-pill sia-pill-blue">Practice Mode</span>'
    )
    st.markdown(
        compact_html(f"""
        <div class="sia-live-bar">
            <div style="display:flex;align-items:center;gap:0.75rem;">
                <span style="font-size:1.05rem;font-weight:800;color:#FFFFFF;">🎯 {html.escape(title)}</span>
                <span class="sia-pill sia-pill-purple">Question {q_num} / {total_q}</span>
            </div>
            <div style="display:flex;align-items:center;gap:0.6rem;">
                {live_badge}
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )


def render_motivational_banner(text: str) -> None:
    """Render a glowing bottom motivational analytics banner."""
    st.markdown(f'<div class="sia-motivation-banner">📈 {html.escape(text)}</div>', unsafe_allow_html=True)


def render_resume_upload_hero() -> None:
    """Render the glowing cloud upload dropzone banner for Resume Analyzer."""
    st.markdown(
        compact_html("""
        <div class="sia-resume-drop-hero">
            <svg width="56" height="44" viewBox="0 0 64 48" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M20 38H47C52.5228 38 57 33.5228 57 28C57 22.845 53.099 18.601 48.09 18.06C46.37 11.14 40.12 6 32.66 6C23.83 6 16.67 13.16 16.67 22C16.67 22.42 16.69 22.83 16.72 23.24C12.39 24.16 9.14 28.01 9.14 32.62C9.14 35.6 11.55 38 14.52 38H20Z" fill="rgba(56,189,248,0.22)" stroke="#38BDF8" stroke-width="2.5"/>
              <path d="M32 34V19M32 19L26 25M32 19L38 25" stroke="#E0F2FE" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            <h3>Upload Your Resume (PDF / DOCX / TXT)</h3>
            <p>Drop your resume below or enter skills manually to tailor your interview questions</p>
        </div>
        """),
        unsafe_allow_html=True,
    )


def build_donut_gauge(percentage: float, label: str = "Avg Score") -> go.Figure:
    """Build a glowing donut ring gauge chart for Performance Analytics."""
    val = max(0.0, min(100.0, float(percentage)))
    fig = go.Figure(
        data=[
            go.Pie(
                values=[val, max(0.0, 100.0 - val)],
                hole=0.74,
                sort=False,
                direction="clockwise",
                textinfo="none",
                marker=dict(colors=["#22C55E", "rgba(148, 163, 184, 0.14)"]),
                hoverinfo="skip",
            )
        ]
    )
    fig.update_layout(
        annotations=[
            dict(
                text=f"<b>{val:.0f}%</b><br><span style='font-size:12px;color:#94A3B8'>{html.escape(label)}</span>",
                x=0.5,
                y=0.5,
                font=dict(size=26, color="#FFFFFF"),
                showarrow=False,
            )
        ],
        showlegend=False,
        margin=dict(l=15, r=15, t=20, b=20),
        height=265,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def build_rubric_radar_chart(
    rubric_scores: dict[str, float],
    title: str = "Rubric Profile",
) -> go.Figure:
    """Create a Plotly radar/polar chart across the 4 evaluation dimensions."""
    categories = list(rubric_scores.keys())
    values = [float(rubric_scores[k]) for k in categories]
    closed_cats = categories + [categories[0]]
    closed_vals = values + [values[0]]

    fig = go.Figure(
        data=go.Scatterpolar(
            r=closed_vals,
            theta=closed_cats,
            fill="toself",
            fillcolor="rgba(124, 58, 237, 0.28)",
            line=dict(color="#38BDF8", width=2.8),
            marker=dict(size=7, color="#A78BFA"),
            name="Score",
        )
    )
    fig.update_layout(
        title=dict(text=title, font=dict(color="#F8FAFC", size=15)),
        polar=dict(
            bgcolor="rgba(14, 18, 48, 0.52)",
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                tickfont=dict(size=10, color="#94A3B8"),
                gridcolor="rgba(139, 92, 246, 0.20)",
            ),
            angularaxis=dict(
                tickfont=dict(size=11, color="#E2E8F0"),
                gridcolor="rgba(139, 92, 246, 0.20)",
            ),
        ),
        showlegend=False,
        margin=dict(l=45, r=45, t=50, b=30),
        height=340,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig
