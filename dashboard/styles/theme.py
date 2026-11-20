"""
Theme
-----
Injects the dark, glassmorphism "traffic control center" visual
language into the Streamlit page. Pure presentation — no backend
logic lives here.
"""

import streamlit as st
from dashboard.config import COLORS


def inject_global_css():
    c = COLORS
    st.markdown(
        f"""
        <style>

        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}

        .stApp {{
            background:
                radial-gradient(circle at 15% 0%, rgba(59,130,246,0.10) 0%, transparent 45%),
                radial-gradient(circle at 85% 10%, rgba(139,92,246,0.10) 0%, transparent 45%),
                linear-gradient(180deg, {c['bg_primary']} 0%, {c['bg_secondary']} 100%);
        }}

        #MainMenu, footer, header {{visibility: hidden;}}
        .block-container {{
            padding-top: 0.8rem;
            padding-bottom: 1.5rem;
            max-width: 1600px;
        }}

        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, {c['bg_secondary']} 0%, {c['bg_primary']} 100%);
            border-right: 1px solid {c['border']};
        }}
        section[data-testid="stSidebar"] .block-container {{
            padding-top: 1.2rem;
        }}

        /* ---------- Glass panel ---------- */
        .glass-panel {{
            background: {c['bg_glass']};
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
            border: 1px solid {c['border']};
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.35);
            transition: border-color 0.25s ease, transform 0.25s ease;
        }}
        .glass-panel:hover {{
            border-color: {c['border_strong']};
        }}

        /* ---------- Header ---------- */
        .app-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 14px 22px;
            border-radius: 16px;
            background: linear-gradient(120deg, rgba(0,229,255,0.08), rgba(139,92,246,0.08));
            border: 1px solid {c['border']};
            margin-bottom: 16px;
        }}
        .app-title {{
            font-size: 21px;
            font-weight: 800;
            letter-spacing: 0.3px;
            color: {c['text_primary']};
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .app-subtitle {{
            font-size: 12.5px;
            color: {c['text_secondary']};
            font-weight: 500;
            margin-top: 2px;
        }}
        .status-pill {{
            display: inline-flex;
            align-items: center;
            gap: 7px;
            padding: 6px 13px;
            border-radius: 999px;
            font-size: 12.5px;
            font-weight: 600;
            border: 1px solid {c['border_strong']};
            background: rgba(255,255,255,0.03);
            color: {c['text_secondary']};
        }}
        .status-dot {{
            width: 8px; height: 8px; border-radius: 50%;
            box-shadow: 0 0 8px currentColor;
        }}
        .header-meta {{
            display: flex;
            gap: 10px;
            align-items: center;
        }}
        .meta-chip {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 12.5px;
            color: {c['text_primary']};
            background: rgba(255,255,255,0.04);
            border: 1px solid {c['border']};
            padding: 6px 12px;
            border-radius: 8px;
        }}

        /* ---------- KPI cards ---------- */
        .kpi-card {{
            background: {c['bg_glass']};
            backdrop-filter: blur(14px);
            border: 1px solid {c['border']};
            border-left: 3px solid var(--kpi-accent, {c['accent_cyan']});
            border-radius: 12px;
            padding: 13px 16px;
            transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
            height: 100%;
        }}
        .kpi-card:hover {{
            transform: translateY(-3px);
            box-shadow: 0 10px 24px rgba(0,0,0,0.4);
            border-color: {c['border_strong']};
        }}
        .kpi-label {{
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.6px;
            text-transform: uppercase;
            color: {c['text_muted']};
            margin-bottom: 6px;
        }}
        .kpi-value {{
            font-size: 25px;
            font-weight: 800;
            color: {c['text_primary']};
            font-family: 'JetBrains Mono', monospace;
            line-height: 1.1;
        }}
        .kpi-unit {{
            font-size: 13px;
            color: {c['text_secondary']};
            font-weight: 500;
            margin-left: 4px;
        }}
        .kpi-sub {{
            font-size: 11.5px;
            color: {c['text_secondary']};
            margin-top: 5px;
        }}

        /* ---------- Section titles ---------- */
        .section-title {{
            font-size: 13px;
            font-weight: 700;
            letter-spacing: 0.8px;
            text-transform: uppercase;
            color: {c['text_secondary']};
            margin: 4px 0 10px 2px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .section-title::before {{
            content: '';
            width: 3px;
            height: 13px;
            background: {c['accent_cyan']};
            border-radius: 2px;
            display: inline-block;
        }}

        /* ---------- AI recommendation panel ---------- */
        .ai-row {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 9px 0;
            border-bottom: 1px solid {c['border']};
        }}
        .ai-row:last-child {{ border-bottom: none; }}
        .ai-row-label {{
            font-size: 12px;
            color: {c['text_secondary']};
            font-weight: 500;
        }}
        .ai-row-value {{
            font-size: 13px;
            font-weight: 700;
            color: {c['text_primary']};
            font-family: 'JetBrains Mono', monospace;
        }}
        .badge {{
            display: inline-block;
            padding: 3px 11px;
            border-radius: 999px;
            font-size: 11.5px;
            font-weight: 700;
            letter-spacing: 0.3px;
        }}
        .ai-explanation {{
            font-size: 12.5px;
            line-height: 1.55;
            color: {c['text_secondary']};
            background: rgba(255,255,255,0.03);
            border: 1px solid {c['border']};
            border-radius: 10px;
            padding: 12px 14px;
            margin-top: 10px;
        }}

        /* ---------- Buttons & Interactive Controls ---------- */
        div[data-testid="stButton"] > button {{
            border-radius: 9px;
            border: 1px solid {c['border_strong']};
            background: rgba(255,255,255,0.03);
            color: {c['text_primary']};
            font-weight: 600;
            font-size: 12.5px;
            padding: 5px 12px;
            transition: all 0.18s ease;
        }}
        div[data-testid="stButton"] > button:hover {{
            border-color: {c['accent_cyan']};
            color: {c['accent_cyan']};
            background: rgba(0,229,255,0.08);
            box-shadow: 0 0 12px rgba(0,229,255,0.20);
        }}
        div[data-testid="stButton"] > button:active {{
            transform: scale(0.98);
        }}

        /* ---------- Custom Expander & Selectbox ---------- */
        div[data-testid="stExpander"] {{
            border: 1px solid {c['border']};
            border-radius: 10px;
            background: {c['bg_glass']};
        }}

        /* ---------- Misc ---------- */
        hr {{ border-color: {c['border']}; }}
        .legend-row {{
            display: flex; align-items: center; gap: 7px;
            font-size: 12px; color: {c['text_secondary']};
        }}
        .legend-dot {{ width: 9px; height: 9px; border-radius: 50%; }}

        [data-testid="stMetricValue"] {{
            font-family: 'JetBrains Mono', monospace;
        }}

        </style>
        """,
        unsafe_allow_html=True,
    )
