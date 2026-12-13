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

        section[data-testid="stSidebar"],
        section[data-testid="stSidebar"][aria-expanded="false"],
        section[data-testid="stSidebar"][aria-expanded="true"] {{
            background: linear-gradient(180deg, {c['bg_secondary']} 0%, {c['bg_primary']} 100%);
            border-right: 1px solid {c['border']};
            min-width: 290px !important;
            width: 290px !important;
            max-width: 320px !important;
            transform: none !important;
            margin-left: 0 !important;
            visibility: visible !important;
            display: block !important;
            position: relative !important;
            z-index: 999 !important;
        }}
        section[data-testid="stSidebar"] > div {{
            visibility: visible !important;
            opacity: 1 !important;
        }}
        section[data-testid="stSidebar"] .block-container {{
            padding-top: 1.2rem;
        }}
        /* Hide sidebar collapse/expand controls so the sidebar stays permanently open */
        [data-testid="stSidebarCollapseButton"],
        [data-testid="collapsedControl"],
        [data-testid="stExpandSidebarButton"] {{
            display: none !important;
        }}

        /* =====================================================================
           ZERO-FLICKER PERSISTENT LIVE ENGINE (Anti-Blink CSS)
           ===================================================================== */
        *, *::before, *::after {{
            -webkit-backface-visibility: hidden;
            backface-visibility: hidden;
        }}

        /* Suppress Streamlit fragment unmount/mount flashing & stale-element dimming */
        [data-stale="true"],
        [data-stale="false"],
        .stElementContainer,
        [data-testid="stElementContainer"],
        [data-testid="stFragment"],
        [data-testid="stVerticalBlock"],
        [data-testid="stHorizontalBlock"],
        [data-testid="stColumn"],
        [data-testid="element-container"],
        [data-testid="stDeckGlJsonChart"],
        [data-testid="stPlotlyChart"],
        div[data-testid="stMarkdownContainer"] {{
            opacity: 1 !important;
            animation: none !important;
            transition: none !important;
        }}
        [data-testid="stStatusWidget"] {{
            visibility: hidden !important;
        }}

        /* Solid Static Panel - Replaces GPU-heavy blur filters that cause blinking */
        .glass-panel {{
            background: #111927;
            border: 1px solid rgba(255, 255, 255, 0.09);
            border-radius: 12px;
            padding: 14px 16px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.30);
            /* Strictly no backdrop-filter and no transitions to prevent re-render flickering */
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

        /* ---------- KPI cards (Static, Persistent & Anti-Blink) ---------- */
        .kpi-row {{
            display: grid;
            gap: 8px;
            margin-bottom: 8px;
            width: 100%;
        }}
        .kpi-row-5 {{
            grid-template-columns: repeat(5, minmax(0, 1fr));
        }}
        .kpi-row-4 {{
            grid-template-columns: repeat(4, minmax(0, 1fr));
        }}
        .kpi-card {{
            background: #111927;
            border: 1px solid rgba(255, 255, 255, 0.09);
            border-left: 3px solid var(--kpi-accent, {c['accent_cyan']});
            border-radius: 10px;
            padding: 10px 12px;
            min-height: 76px;
            height: 100%;
            box-sizing: border-box;
            min-width: 0;
            display: flex;
            flex-direction: column;
            justify-content: center;
            /* Zero transitions or transforms to guarantee zero-flicker number updates */
        }}
        .kpi-label {{
            font-size: 10px;
            font-weight: 600;
            letter-spacing: 0.5px;
            text-transform: uppercase;
            line-height: 1.25;
            color: {c['text_muted']};
            margin-bottom: 3px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}
        .kpi-value {{
            font-size: 19px;
            font-weight: 800;
            color: {c['text_primary']};
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            line-height: 1.2;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}
        .kpi-unit {{
            font-size: 11px;
            color: {c['text_secondary']};
            font-weight: 500;
            margin-left: 3px;
            white-space: nowrap;
        }}
        .kpi-sub {{
            font-size: 10px;
            line-height: 1.3;
            color: {c['text_secondary']};
            margin-top: 3px;
            padding-bottom: 1px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}

        /* ---------- Operator Status Strip & Telemetry Containers ---------- */
        .operator-status-strip {{
            background: #111927;
            border: 1px solid rgba(255, 255, 255, 0.09);
            border-radius: 12px;
            padding: 12px 18px;
            margin-bottom: 12px;
        }}
        .signal-telemetry-container {{
            background: #111927;
            border: 1px solid rgba(255, 255, 255, 0.09);
            border-radius: 12px;
            padding: 12px 16px;
            margin-top: 12px;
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

        /* ---------- AI recommendation panel (Anti-flicker / Static Container) ---------- */
        .ai-panel-container {{
            background: #111927;
            border: 1px solid rgba(255, 255, 255, 0.09);
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.35);
            margin-bottom: 12px;
            /* Explicitly no backdrop-filter and no CSS transitions to prevent re-render blinking */
        }}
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
