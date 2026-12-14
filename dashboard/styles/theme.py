"""
Theme
-----
Injects the dark, glassmorphism "traffic control center" visual
language into the Streamlit page. Pure presentation — no backend
logic lives here.
"""

import streamlit as st
from dashboard.config import get_colors


def inject_global_css():
    theme_mode = st.session_state.get("ui_theme", "dark")
    is_light = (theme_mode == "light")
    c = get_colors(theme_mode)
    input_bg = "#FFFFFF" if is_light else "rgba(255,255,255,0.04)"
    disabled_bg = "#F1F5F9" if is_light else "rgba(255,255,255,0.03)"
    tab_bg = "rgba(15,23,42,0.04)" if is_light else "rgba(255,255,255,0.03)"
    hover_bg = "rgba(2,132,199,0.08)" if is_light else "rgba(0,229,255,0.08)"
    hover_shadow = "0 4px 12px rgba(2,132,199,0.15)" if is_light else "0 0 12px rgba(0,229,255,0.20)"
    pulse_ring = "rgba(2,132,199,0.35)" if is_light else "rgba(0,229,255,0.42)"
    pulse_glow = "rgba(37,99,235,0.25)" if is_light else "rgba(0,229,255,0.35)"
    st.markdown(
        f"""
        <style>

        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            color: {c['text_primary']};
        }}

        .stApp {{
            background: {c['app_bg']};
            color: {c['text_primary']};
        }}

        /* Ensure Streamlit labels, markdown, and widget captions follow active theme */
        .stApp p, .stApp label, .stApp span, .stApp div[data-testid="stWidgetLabel"] p,
        section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] span {{
            color: {c['text_primary']};
        }}
        .stApp [data-testid="stCaptionContainer"] p,
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
            color: {c['text_secondary']} !important;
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
            background: {c['sidebar_bg']};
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
            background: {c['bg_panel']};
            border: 1px solid {c['border']};
            border-radius: 12px;
            padding: 14px 16px;
            box-shadow: {c['card_shadow']};
            /* Strictly no backdrop-filter and no transitions to prevent re-render flickering */
        }}

        /* ---------- Header ---------- */
        .app-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 14px 22px;
            border-radius: 16px;
            background: {c['header_grad']};
            border: 1px solid {c['border']};
            box-shadow: {c['card_shadow']};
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
            background: {c['bg_subtle']};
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
            background: {c['bg_chip']};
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
            background: {c['bg_panel']};
            border: 1px solid {c['border']};
            border-left: 3px solid var(--kpi-accent, {c['accent_cyan']});
            border-radius: 10px;
            padding: 10px 12px;
            min-height: 76px;
            height: 100%;
            box-sizing: border-box;
            box-shadow: {c['card_shadow']};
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
            background: {c['bg_panel']};
            border: 1px solid {c['border']};
            border-radius: 12px;
            padding: 12px 18px;
            box-shadow: {c['card_shadow']};
            margin-bottom: 12px;
        }}
        .operator-card-header {{
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.7px;
            text-transform: uppercase;
            color: {c['text_secondary']};
            padding-bottom: 8px;
            margin-bottom: 10px;
            border-bottom: 1px solid {c['border']};
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}
        .safety-pill {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 10.5px;
            color: {c['text_secondary']};
            background: {c['bg_subtle']};
            border: 1px solid {c['border']};
            border-radius: 6px;
            padding: 6px 10px;
            margin-top: 8px;
            text-align: center;
        }}
        .rl-meter-track {{
            width: 100%;
            height: 6px;
            background: {c['bg_subtle']};
            border: 1px solid {c['border']};
            border-radius: 999px;
            overflow: hidden;
            margin-top: 6px;
        }}
        .rl-meter-fill {{
            height: 100%;
            border-radius: 999px;
            background: linear-gradient(90deg, {c['accent_blue']}, {c['accent_cyan']});
        }}
        .signal-telemetry-container {{
            background: {c['bg_panel']};
            border: 1px solid {c['border']};
            border-radius: 12px;
            padding: 12px 16px;
            box-shadow: {c['card_shadow']};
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
            background: {c['bg_panel']};
            border: 1px solid {c['border']};
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: {c['shadow']};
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
            background: {c['bg_subtle']};
            border: 1px solid {c['border']};
            border-radius: 10px;
            padding: 12px 14px;
            margin-top: 10px;
        }}

        /* ---------- Buttons & Interactive Controls (Tactile Click Feedback) ---------- */
        @keyframes btnClickPulse {{
            0% {{
                box-shadow: 0 0 0 0 {pulse_ring}, 0 0 0 0 {pulse_glow};
            }}
            60% {{
                box-shadow: 0 0 0 6px rgba(0, 229, 255, 0), 0 0 16px 2px {pulse_glow};
            }}
            100% {{
                box-shadow: 0 0 0 0 rgba(0, 229, 255, 0), 0 0 0 0 rgba(0, 229, 255, 0);
            }}
        }}
        div[data-testid="stButton"] > button,
        div[data-testid="stDownloadButton"] > button,
        div[data-testid="stFormSubmitButton"] > button {{
            border-radius: 9px;
            border: 1px solid {c['border_strong']};
            background: {input_bg};
            color: {c['text_primary']};
            font-weight: 600;
            font-size: 12.5px;
            padding: 5px 12px;
            cursor: pointer;
            position: relative;
            transition: transform 0.12s cubic-bezier(0.22, 1, 0.36, 1),
                        background-color 0.15s ease,
                        border-color 0.15s ease,
                        box-shadow 0.18s ease !important;
        }}
        div[data-testid="stButton"] > button:hover:not(:disabled),
        div[data-testid="stDownloadButton"] > button:hover:not(:disabled),
        div[data-testid="stFormSubmitButton"] > button:hover:not(:disabled) {{
            border-color: {c['accent_cyan']};
            color: {c['accent_cyan']};
            background: {hover_bg};
            transform: translateY(-1px);
            box-shadow: {hover_shadow};
        }}
        div[data-testid="stButton"] > button:active:not(:disabled),
        div[data-testid="stDownloadButton"] > button:active:not(:disabled),
        div[data-testid="stFormSubmitButton"] > button:active:not(:disabled) {{
            transform: scale(0.93) translateY(1px) !important;
            border-color: {c['accent_cyan']} !important;
            background: {hover_bg} !important;
            box-shadow: 0 0 0 4px {pulse_ring}, 0 0 16px {pulse_glow} !important;
        }}
        div[data-testid="stButton"] > button:focus:not(:disabled),
        div[data-testid="stDownloadButton"] > button:focus:not(:disabled),
        div[data-testid="stFormSubmitButton"] > button:focus:not(:disabled) {{
            outline: none !important;
            border-color: {c['accent_cyan']} !important;
            animation: btnClickPulse 0.45s ease-out !important;
        }}
        div[data-testid="stButton"] > button[kind="primary"] {{
            background: linear-gradient(135deg, {c['accent_blue']}, {c['accent_cyan']}) !important;
            color: #FFFFFF !important;
            border: none !important;
            font-weight: 700 !important;
            box-shadow: 0 4px 14px rgba(37, 99, 235, 0.28) !important;
        }}
        div[data-testid="stButton"] > button[kind="primary"]:hover:not(:disabled) {{
            opacity: 0.95;
            color: #FFFFFF !important;
            transform: translateY(-1px);
            box-shadow: 0 6px 20px rgba(37, 99, 235, 0.42) !important;
        }}
        div[data-testid="stButton"] > button[kind="primary"]:active:not(:disabled) {{
            transform: scale(0.93) translateY(1px) !important;
            box-shadow: 0 0 0 4px {pulse_ring}, 0 4px 20px {pulse_glow} !important;
        }}

        /* ---------- Segmented Radio Pills ---------- */
        div[data-testid="stRadio"] > div[role="radiogroup"] {{
            gap: 6px;
        }}
        div[data-testid="stRadio"] > div[role="radiogroup"] label {{
            background: {c['bg_subtle']};
            border: 1px solid {c['border']};
            border-radius: 8px;
            padding: 4px 10px;
            margin-right: 0 !important;
            cursor: pointer;
            transition: transform 0.12s ease, border-color 0.15s ease, box-shadow 0.15s ease !important;
        }}
        div[data-testid="stRadio"] > div[role="radiogroup"] label:hover {{
            border-color: {c['accent_cyan']};
            transform: translateY(-1px);
        }}
        div[data-testid="stRadio"] > div[role="radiogroup"] label:active {{
            transform: scale(0.94) !important;
            box-shadow: 0 0 0 3px {pulse_ring} !important;
        }}

        /* ---------- Inputs, Selectboxes & Tabs ---------- */
        .stApp [data-baseweb="select"] > div,
        section[data-testid="stSidebar"] [data-baseweb="select"] > div,
        [data-baseweb="base-input"],
        [data-baseweb="input"],
        [data-baseweb="input"] > div,
        .stDateInput [data-baseweb="input"],
        .stTimeInput [data-baseweb="select"] > div,
        .stDateInput input,
        .stTimeInput input {{
            background-color: {input_bg} !important;
            color: {c['text_primary']} !important;
            border: 1px solid {c['border_strong']} !important;
            border-radius: 8px !important;
        }}
        .stApp [data-baseweb="select"] [aria-disabled="true"],
        section[data-testid="stSidebar"] [data-baseweb="select"] > div[aria-disabled="true"],
        .stSelectbox [aria-disabled="true"] {{
            background-color: {disabled_bg} !important;
            color: {c['text_secondary']} !important;
            border-color: {c['border']} !important;
            opacity: 1 !important;
        }}
        .stApp [data-baseweb="select"] > div > div,
        section[data-testid="stSidebar"] [data-baseweb="select"] > div > div,
        [data-baseweb="select"] span {{
            background-color: transparent !important;
            color: {c['text_primary']} !important;
        }}
        [data-baseweb="select"] [aria-disabled="true"] span,
        [data-baseweb="select"] [aria-disabled="true"] div {{
            color: {c['text_secondary']} !important;
            -webkit-text-fill-color: {c['text_secondary']} !important;
        }}
        [data-baseweb="select"] svg,
        [data-baseweb="input"] svg {{
            fill: {c['text_secondary']} !important;
            color: {c['text_secondary']} !important;
        }}
        [data-baseweb="popover"],
        [data-baseweb="popover"] ul,
        [role="listbox"],
        [role="option"] {{
            background-color: {c['bg_panel']} !important;
            color: {c['text_primary']} !important;
        }}
        button[data-baseweb="tab"] {{
            background: {tab_bg} !important;
            color: {c['text_secondary']} !important;
            border-radius: 8px 8px 0 0 !important;
            font-weight: 600 !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: {c['accent_cyan']} !important;
            border-bottom: 2px solid {c['accent_cyan']} !important;
        }}

        /* ---------- Custom Expander & Selectbox ---------- */
        div[data-testid="stExpander"] {{
            border: 1px solid {c['border']};
            border-radius: 10px;
            background: {c['bg_panel']};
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
