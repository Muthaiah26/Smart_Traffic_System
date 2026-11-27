"""
AI Smart Traffic Management System
Final Year Project — PDF Report Generator
==========================================
Generates a professional multi-page PDF covering:
  1. Project Overview & Architecture
  2. End-to-End Data Flow
  3. AI / ML Model Integration & Output Impact
  4. File Responsibility Matrix (every source file)
  5. Simulation Engine Detail
  6. 3D Visualization Pipeline
  7. Signal Control System
  8. Operator Control Panel
  9. KPI & Telemetry Pipeline
 10. Deployment & Configuration Notes
"""

import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY

# ── Colour Palette (matches the dark dashboard) ──────────────────────
C_NAVY     = colors.HexColor("#070B14")
C_DARK     = colors.HexColor("#0D1420")
C_PANEL    = colors.HexColor("#111927")
C_CYAN     = colors.HexColor("#00E5FF")
C_BLUE     = colors.HexColor("#3B82F6")
C_VIOLET   = colors.HexColor("#8B5CF6")
C_GREEN    = colors.HexColor("#22C55E")
C_AMBER    = colors.HexColor("#F59E0B")
C_RED      = colors.HexColor("#EF4444")
C_WHITE    = colors.HexColor("#E8EDF5")
C_GREY     = colors.HexColor("#8B98AC")
C_MUTED    = colors.HexColor("#5A6478")
C_BORDER   = colors.HexColor("#1E2A3B")
C_TBLHDR   = colors.HexColor("#0A1628")

OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "AI_Smart_Traffic_Project_Report.pdf")

# ── Style Sheet ───────────────────────────────────────────────────────
styles = getSampleStyleSheet()
W = A4[0] - 3.2 * cm   # usable text width

def _style(name, **kw):
    base = kw.pop("parent", "Normal")
    s = ParagraphStyle(name, parent=styles[base], **kw)
    return s

H1  = _style("H1",  parent="Heading1", fontSize=22, textColor=C_CYAN,
             spaceAfter=6, spaceBefore=18, fontName="Helvetica-Bold")
H2  = _style("H2",  parent="Heading2", fontSize=14, textColor=C_BLUE,
             spaceAfter=4, spaceBefore=14, fontName="Helvetica-Bold")
H3  = _style("H3",  parent="Heading3", fontSize=11, textColor=C_VIOLET,
             spaceAfter=3, spaceBefore=10, fontName="Helvetica-Bold")
BODY = _style("BODY", fontSize=9.5, textColor=C_WHITE, leading=14,
              spaceAfter=5, fontName="Helvetica", alignment=TA_JUSTIFY)
BODY_L = _style("BODY_L", fontSize=9.5, textColor=C_WHITE, leading=14,
                spaceAfter=4, fontName="Helvetica", alignment=TA_LEFT)
BULLET = _style("BULLET", fontSize=9, textColor=C_WHITE, leading=13,
                leftIndent=14, spaceAfter=2, fontName="Helvetica",
                bulletFontName="Helvetica", bulletIndent=4)
CAPTION = _style("CAPTION", fontSize=8.5, textColor=C_GREY, leading=11,
                 alignment=TA_CENTER, fontName="Helvetica-Oblique")
MONO = _style("MONO", fontSize=8.5, textColor=C_CYAN, leading=12,
              fontName="Courier", spaceAfter=3)
NOTE = _style("NOTE", fontSize=8.5, textColor=C_AMBER, leading=12,
              spaceAfter=4, fontName="Helvetica-Oblique")
COVER_TITLE = _style("COVER_TITLE", fontSize=28, textColor=C_CYAN,
                     alignment=TA_CENTER, fontName="Helvetica-Bold",
                     spaceAfter=8, spaceBefore=60)
COVER_SUB   = _style("COVER_SUB", fontSize=14, textColor=C_GREY,
                     alignment=TA_CENTER, fontName="Helvetica", spaceAfter=6)
COVER_META  = _style("COVER_META", fontSize=10, textColor=C_MUTED,
                     alignment=TA_CENTER, fontName="Helvetica", spaceAfter=4)


def hr():  return HRFlowable(width="100%", thickness=0.6,
                              color=C_BORDER, spaceAfter=6, spaceBefore=4)


def tbl_style(hdr_bg=C_TBLHDR, row_bg=C_PANEL, alt_bg=C_DARK):
    return TableStyle([
        # Header
        ("BACKGROUND",  (0, 0), (-1, 0), hdr_bg),
        ("TEXTCOLOR",   (0, 0), (-1, 0), C_CYAN),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, 0), 8.5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ("TOPPADDING",  (0, 0), (-1, 0), 6),
        # Data rows
        ("BACKGROUND",  (0, 1), (-1, -1), row_bg),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [row_bg, alt_bg]),
        ("TEXTCOLOR",   (0, 1), (-1, -1), C_WHITE),
        ("FONTNAME",    (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",    (0, 1), (-1, -1), 8),
        ("TOPPADDING",  (0, 1), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        # Grid
        ("GRID",        (0, 0), (-1, -1), 0.4, C_BORDER),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
    ])


def p(text, style=BODY_L):
    return Paragraph(text, style)


def b(text, style=BULLET):
    return Paragraph(f"• {text}", style)


def section(title, level=2):
    s = H2 if level == 2 else H3
    return [Paragraph(title, s), hr()]


# ─────────────────────────────────────────────────────────────────────
#   PAGE HEADER / FOOTER CANVAS CALLBACK
# ─────────────────────────────────────────────────────────────────────
def _page_deco(canvas, doc):
    canvas.saveState()
    pw, ph = A4
    # Top bar
    canvas.setFillColor(C_TBLHDR)
    canvas.rect(0, ph - 22, pw, 22, fill=1, stroke=0)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(C_CYAN)
    canvas.drawString(1.4 * cm, ph - 14, "AI Smart Traffic Management System")
    canvas.setFillColor(C_GREY)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawRightString(pw - 1.4 * cm, ph - 14,
                           "Final Year Project — Technical Report")
    # Bottom bar
    canvas.setFillColor(C_TBLHDR)
    canvas.rect(0, 0, pw, 18, fill=1, stroke=0)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(C_GREY)
    canvas.drawString(1.4 * cm, 5,
                      f"Generated {datetime.now().strftime('%d %B %Y, %H:%M')}")
    canvas.drawCentredString(pw / 2, 5, "CONFIDENTIAL — Project Documentation")
    canvas.setFillColor(C_CYAN)
    canvas.drawRightString(pw - 1.4 * cm, 5, f"Page {doc.page}")
    canvas.restoreState()


# ─────────────────────────────────────────────────────────────────────
#   CONTENT BUILDERS
# ─────────────────────────────────────────────────────────────────────

def cover_page():
    items = [
        Spacer(1, 2 * cm),
        Paragraph("🚦  AI Smart Traffic", COVER_TITLE),
        Paragraph("Management System", COVER_TITLE),
        Spacer(1, 0.4 * cm),
        Paragraph("Final Year Engineering Project", COVER_SUB),
        Spacer(1, 0.3 * cm),
        HRFlowable(width="60%", thickness=1.5, color=C_CYAN,
                   hAlign="CENTER", spaceAfter=10, spaceBefore=10),
        Spacer(1, 0.3 * cm),
        Paragraph("Technical Architecture, Data Flow &amp; Model Impact Report", COVER_SUB),
        Spacer(1, 2 * cm),
        Paragraph("Project Domain: Intelligent Transportation Systems (ITS)", COVER_META),
        Paragraph("Simulation Engine: Eclipse SUMO + TraCI", COVER_META),
        Paragraph("Frontend: Streamlit + PyDeck 3D Digital Twin", COVER_META),
        Paragraph("AI Models: XGBoost Congestion Classifier · LSTM Time-Series Predictor", COVER_META),
        Spacer(1, 2.5 * cm),
        Paragraph("Anna University — B.E. / B.Tech Final Year Project", COVER_META),
        Paragraph(f"Report Date: {datetime.now().strftime('%d %B %Y')}", COVER_META),
        PageBreak(),
    ]
    return items


def toc_page():
    rows = [
        ["#", "Section", "Page"],
        ["1", "Project Overview", "3"],
        ["2", "System Architecture", "3"],
        ["3", "End-to-End Data Flow", "4"],
        ["4", "AI / ML Models & Output Impact", "5"],
        ["5", "File Responsibility Matrix", "7"],
        ["6", "Simulation Engine (SUMO + TraCI)", "10"],
        ["7", "3D Visualization Pipeline", "11"],
        ["8", "Traffic Signal Control System", "12"],
        ["9", "Operator Control Panel", "13"],
        ["10", "KPI & Telemetry Pipeline", "13"],
        ["11", "Configuration & Deployment", "14"],
        ["12", "Key Design Decisions", "15"],
    ]
    tbl = Table(rows, colWidths=[1.2 * cm, 11 * cm, 2 * cm])
    tbl.setStyle(tbl_style())
    return [
        Paragraph("Table of Contents", H1),
        hr(),
        Spacer(1, 0.3 * cm),
        tbl,
        PageBreak(),
    ]


def section_overview():
    return [
        *section("1. Project Overview"),
        p(
            "The <b>AI Smart Traffic Management System</b> is a real-time, AI-driven Intelligent "
            "Transportation Systems (ITS) platform that simulates, monitors, and actively optimises "
            "urban traffic at four major Chennai junctions — <b>Gemini, Central, Kathipara, and Saidapet</b>. "
            "It combines a physics-accurate SUMO traffic simulation with deep-learning predictions, "
            "XGBoost congestion classification, and a professional Streamlit control-room dashboard "
            "featuring a live PyDeck 3D digital twin of the road network."
        ),
        Spacer(1, 0.2 * cm),
        p("Core capabilities:"),
        b("Real-time simulation of ~1,000 vehicles across the junction corridor."),
        b("Diurnal demand curves (peak morning/evening, low night) with rain weather effects."),
        b("Chennai vehicle mix: Two-Wheeler 40%, Car 25%, Auto-Rickshaw 15%, Bus 8%, Truck 7%, Emergency &lt;1%."),
        b("XGBoost model classifies congestion level per step; LSTM predicts future delays."),
        b("AI-adaptive signal timing: green extension applied once per phase entry based on queue/speed."),
        b("3D digital twin: ScenegraphLayer with real low-poly GLB models (Kenney CC0 licensed)."),
        b("Operator control panel: AI ADAPTIVE / FIXED-TIME / MANUAL / FLASHING / ALL-RED modes."),
        b("Safety interlocks: min green 15s, max green 90s, amber fixed 4s, all-red clearance 2s."),
        Spacer(1, 0.3 * cm),
    ]


def section_architecture():
    return [
        *section("2. System Architecture"),
        p(
            "The system follows a strict <b>5-layer architecture</b>. Each layer communicates only "
            "with its immediate neighbour — no layer skips another. This guarantees testability, "
            "separation of concerns, and thread safety."
        ),
        Spacer(1, 0.2 * cm),
        # Architecture flow table
        Table(
            [
                ["Layer", "Component", "Technology", "Role"],
                ["L1 — Presentation",    "dashboard/app.py\ndashboard/components/",
                 "Streamlit\nPyDeck",
                 "Renders live dashboard, 3D map,\nKPI cards, charts, operator panel"],
                ["L2 — API Bridge",      "dashboard/utils/api_client.py",
                 "Python module\n(cached resource)",
                 "Single entry point; frontend talks\nonly through here — no direct imports"],
                ["L3 — Service",         "simulation/services/simulation_service.py",
                 "Python + threading.Lock",
                 "Thread-safe orchestration; AI model\nlookup; response assembly"],
                ["L4 — Controller",      "simulation/controller/simulation_controller.py\n"
                                         "simulation/controller/traci_controller.py",
                 "Wall-clock pacing\nTraCI TCP",
                 "Step pacing at real-time ratio;\nSUMO TraCI command gateway"],
                ["L5 — Simulator",       "Eclipse SUMO sumo.exe\nnetwork *.net.xml / *.rou.xml",
                 "SUMO 1.19+\nTraCI protocol",
                 "Physics engine; vehicle dynamics,\nsignal phases, junction geometry"],
            ],
            colWidths=[3.8 * cm, 4.5 * cm, 2.8 * cm, 5.5 * cm],
        ).setStyle(tbl_style()),
        Spacer(1, 0.4 * cm),
        p("<b>Golden rule:</b> The frontend talks to the backend <i>only</i> through "
          "<code>api_client.py</code>. The step-response payload is strictly additive "
          "(fields are never renamed or removed) to preserve backward compatibility."),
        Spacer(1, 0.3 * cm),
    ]


def section_dataflow():
    rows = [
        ["Step", "From → To", "What Happens", "Key File"],
        ["1", "User → Sidebar",
         "Selects junction, speed multiplier, weather, signal mode",
         "sidebar.py"],
        ["2", "Sidebar → app.py",
         "Writes choice to st.session_state; calls api_client.start_simulation()",
         "app.py"],
        ["3", "app.py → api_client",
         "Calls step_simulation(num_steps, scenario_time, rain_flag) every 250 ms",
         "api_client.py"],
        ["4", "api_client → SimulationService",
         "Calls service.run_step(); acquires thread-safe lock",
         "simulation_service.py"],
        ["5", "Service → SimulationController",
         "Delegates advance; wall-clock pacing determines how many 0.25s steps to run",
         "simulation_controller.py"],
        ["6", "Controller → TraciController",
         "Calls traci_step(); manages demand injection, weather, preemption, incidents",
         "traci_controller.py"],
        ["7", "TraciController → SUMO",
         "TraCI socket: vehicle subscriptions, signal state read/write, lane stats",
         "SUMO sumo.exe"],
        ["8", "SUMO → TraciController",
         "Returns vehicle positions, speeds, angles, road IDs, signal states",
         "traci_controller.py"],
        ["9", "TraciController → Service",
         "get_vehicle_data() + get_traffic_light_data() — vectorised NumPy transform",
         "traci_controller.py"],
        ["10", "Service → AI Models",
         "Loads CSV row for scenario_time; runs XGBoost predict_proba; LSTM inference",
         "simulation_service.py\nmodels/*.pkl / *.keras"],
        ["11", "Service → response.py",
         "Assembles unified JSON: vehicles[], traffic_lights[], metrics{}, decision{}",
         "response.py"],
        ["12", "api_client → app.py",
         "Returns response dict; stored in st.session_state.latest_response",
         "app.py"],
        ["13", "app.py → Components",
         "render_kpi_cards(), render_map(), render_ai_panel(), render_operator_panel()",
         "kpi_cards.py\nmap_view.py\nai_panel.py\noperator_panel.py"],
        ["14", "map_view → PyDeck",
         "Builds ScenegraphLayer (3D GLB models), ColumnLayer (poles), PathLayer (stop-bars)",
         "map_view.py"],
        ["15", "PyDeck → Browser",
         "deck.gl renders 3D scene; signals shown as coloured lamps + countdown HUD",
         "Browser (WebGL)"],
    ]
    tbl = Table(rows, colWidths=[0.8 * cm, 3.6 * cm, 7.0 * cm, 4.6 * cm])
    tbl.setStyle(tbl_style())
    return [
        *section("3. End-to-End Data Flow"),
        p(
            "Every 250 ms (configurable) the Streamlit live fragment wakes up and triggers the "
            "15-step round-trip described below. Steps 1–2 happen only on user interaction; "
            "Steps 3–15 repeat every polling cycle while the simulation is running."
        ),
        Spacer(1, 0.2 * cm),
        tbl,
        Spacer(1, 0.3 * cm),
    ]


def section_models():
    items = [
        *section("4. AI / ML Models & Output Impact"),
        p(
            "Three AI/ML artefacts drive the intelligence layer of the system. Each is loaded once "
            "at service startup and queried every simulation step."
        ),
        Spacer(1, 0.3 * cm),
    ]

    # ── Model 1: XGBoost ──
    items += [
        Paragraph("4.1  XGBoost Congestion Classifier", H3),
        hr(),
        p("<b>File:</b> <code>models/xgboost_congestion_model.pkl</code>"),
        p("<b>Training data:</b> <code>data/traffic_weather_full2020.csv</code> — "
          "Chennai 2020 traffic logs with weather, time-of-day, junction identifiers."),
        p("<b>Input features (per step):</b>"),
        b("Vehicle count, average speed (km/h), stopped vehicle ratio."),
        b("Time-of-day (hour), day-of-week, weather factor (rain 0–1)."),
        b("Junction identifier (encoded)."),
        p("<b>Output:</b> Multi-class label — LOW / MODERATE / HIGH / SEVERE / CRITICAL — "
          "plus a confidence probability score."),
        p("<b>Impact on the system:</b>"),
        b("The congestion label is shown in the <b>Congestion KPI card</b> on the dashboard."),
        b("It feeds the AI signal-time recommendation: higher congestion → longer green phases."),
        b("Approach lane congestion tint on the 3D map (green = FREE FLOW, amber = DENSE, red = QUEUED)."),
        b("The operator panel uses the congestion classification to suggest which junction needs attention."),
        Spacer(1, 0.3 * cm),
    ]

    # ── Model 2: LSTM ──
    items += [
        Paragraph("4.2  LSTM Time-Series Delay Predictor", H3),
        hr(),
        p("<b>File:</b> <code>models/lstm_model.keras</code>"),
        p("<b>Architecture:</b> 2-layer LSTM with dropout regularisation trained on "
          "rolling 60-step windows of vehicle count, average speed, and signal state."),
        p("<b>Input:</b> Sequence of recent traffic metrics collected by the simulation."),
        p("<b>Output:</b> Predicted corridor delay in minutes for the next 5 minutes."),
        p("<b>Impact on the system:</b>"),
        b("Displayed as <b>Est. Delay (min)</b> in the KPI cards."),
        b("Feeds the AI Recommendation panel with estimated wait time and corridor status."),
        b("Used by the AI signal actuator to decide when to extend green phases "
          "ahead of an approaching wave of vehicles."),
        Spacer(1, 0.3 * cm),
    ]

    # ── Model 3: CSV Decision Table ──
    items += [
        Paragraph("4.3  CSV-Based Signal Timing Decision Table", H3),
        hr(),
        p("<b>Files:</b> <code>outputs/traffic_decision_output.csv</code>, "
          "<code>outputs/predictions.csv</code>"),
        p(
            "A pre-computed look-up table mapping (junction, hour, congestion_class) → "
            "(recommended_signal_time, action_label, reason_string). Generated offline by the "
            "GRU/XGBoost ensemble notebooks and loaded at service startup."
        ),
        p("<b>Impact on the system:</b>"),
        b("Provides <b>Recommended Signal Time (s)</b> shown in the KPI and AI panel."),
        b("Gives the human-readable explanation string shown in the AI Recommendation panel."),
        b("Acts as a fast fallback when LSTM inference is slower than the polling interval."),
        Spacer(1, 0.3 * cm),
    ]

    # ── Combined AI signal actuation ──
    items += [
        Paragraph("4.4  How AI Actuates the Real Signal Controller", H3),
        hr(),
        p(
            "The simulation service calls <code>traci_controller.apply_ai_signal_timing(tl_id, green_time)</code> "
            "once per green phase entry — never on every step — to avoid signal hunting. "
            "The actuation flow is:"
        ),
        b("Service reads recommended green time from the decision table."),
        b("Clamps value to safety limits: 15s ≤ green ≤ 90s."),
        b("Calls TraciController which modifies the SUMO traffic light programme via TraCI."),
        b("SUMO updates the phase duration; vehicles in-simulation respond immediately."),
        b("The phase switch is confirmed and the AI override flag is set for that junction."),
        b("The 3D map HUD shows <b>⚡ AI</b> tag above the affected signal heads."),
        Spacer(1, 0.3 * cm),
    ]

    # ── Notebooks ──
    items += [
        Paragraph("4.5  Training Notebooks", H3),
        hr(),
        Table(
            [
                ["Notebook", "Purpose", "Output Artefact"],
                ["LSTM_train.ipynb",    "Trains LSTM on rolling traffic sequences",
                 "models/lstm_model.keras"],
                ["ZGBoost_Train.ipynb", "Trains XGBoost congestion classifier",
                 "models/xgboost_congestion_model.pkl"],
                ["GRU_Train.ipynb",     "Trains GRU for auxiliary short-horizon prediction",
                 "outputs/predictions.csv"],
                ["Engine.ipynb",        "Assembles decision table from all model outputs",
                 "outputs/traffic_decision_output.csv"],
            ],
            colWidths=[5 * cm, 7 * cm, 5 * cm],
        ).setStyle(tbl_style()),
        Spacer(1, 0.4 * cm),
    ]
    return items


def section_files():
    items = [
        *section("5. File Responsibility Matrix"),
        p("Every source file in the project and its single-sentence responsibility."),
        Spacer(1, 0.2 * cm),
    ]

    # ── Dashboard ──
    dash_rows = [
        ["File", "Layer", "Responsibility"],
        ["dashboard/app.py", "Presentation",
         "Streamlit entry point. Mounts sidebar/header outside the live fragment; "
         "runs @st.fragment live polling loop every 250 ms; calls all component renderers."],
        ["dashboard/config.py", "Config",
         "Single source of truth for paths, polling constants, colour palette, "
         "vehicle colours, and traffic light state colours."],
        ["dashboard/styles/theme.py", "Presentation",
         "Injects global dark-mode CSS (glassmorphism, KPI grid, AI panel, button styles) "
         "into the Streamlit page via st.markdown."],
        ["dashboard/components/header.py", "Presentation",
         "Renders the top header bar: app title, live status pill, simulation clock, "
         "junction badge, and weather indicator."],
        ["dashboard/components/sidebar.py", "Presentation",
         "Renders the control sidebar: junction selector, start/pause/stop/reset buttons, "
         "speed multiplier, weather toggle, render-quality switch."],
        ["dashboard/components/kpi_cards.py", "Presentation",
         "Renders 9 live KPI cards (Vehicles, Speed, Congestion, Signal Time, Delay, "
         "Stopped Ratio, Queue, Moving, Throughput) in a single auto-fit flex row."],
        ["dashboard/components/map_view.py", "Presentation",
         "Builds the PyDeck 3D digital twin: ScenegraphLayer (GLB vehicle models), "
         "ColumnLayer (signal poles), ScatterplotLayer (3-lamp heads + halos), "
         "PathLayer (stop-bars + congestion tint), TextLayer (countdown HUD)."],
        ["dashboard/components/ai_panel.py", "Presentation",
         "Renders the flicker-free AI Recommendation panel: congestion badge, "
         "recommended signal time, estimated delay, action label, and reason explanation."],
        ["dashboard/components/operator_panel.py", "Presentation",
         "Renders the Traffic Management Centre (TMC) operator control panel: "
         "junction selector, mode switcher (AI/FIXED/MANUAL/FLASHING/ALL-RED), "
         "phase controls, extend/shorten green, emergency preemption, incident injection."],
        ["dashboard/components/charts.py", "Presentation",
         "Renders live Plotly line charts: vehicle count history, average speed history, "
         "inflow/outflow rolling window."],
        ["dashboard/utils/api_client.py", "API Bridge",
         "The ONLY module the frontend imports from the simulation package. "
         "Provides initialize/start/stop/reset/step/operator-action functions. "
         "Uses @st.cache_resource to hold a single SimulationService instance."],
        ["dashboard/utils/formatting.py", "Utility",
         "fmt_number() with comma separators; safe_get() for null-safe dict access; "
         "level_color() congestion-to-hex mapping; clean() string sanitiser."],
        ["dashboard/utils/icons.py", "Utility",
         "build_vehicle_polygon() — generates lat/lon polygon vertices for each vehicle type "
         "at real-world metric scale (1.0×) for PolygonLayer fallback rendering."],
        ["dashboard/utils/session_state.py", "Utility",
         "init_session_state() initialises all Streamlit session keys; push_history() "
         "appends a metrics snapshot to the rolling chart history buffer."],
    ]
    items.append(
        Table(dash_rows, colWidths=[4.8 * cm, 2.4 * cm, 9.8 * cm])
        .setStyle(tbl_style())
    )
    items.append(Spacer(1, 0.4 * cm))

    # ── Simulation ──
    items.append(Paragraph("Simulation Package", H3))
    items.append(hr())
    sim_rows = [
        ["File", "Layer", "Responsibility"],
        ["simulation/services/simulation_service.py", "Service",
         "Thread-safe service layer. Holds threading.Lock around every SUMO call. "
         "Loads AI models at startup. Assembles the step-response dict. "
         "Exposes operator APIs: set_signal_mode, force_phase, extend_green, preemption, incident."],
        ["simulation/controller/simulation_controller.py", "Controller",
         "Wall-clock pacing engine. Calculates how many 0.25s SUMO steps to advance "
         "based on elapsed real time × speed multiplier. Handles start/stop/reset lifecycle."],
        ["simulation/controller/traci_controller.py", "Controller",
         "Full TraCI gateway (1,094 lines). Manages SUMO process, vehicle subscriptions, "
         "coordinate transforms, signal geometry cache, demand injection, weather friction, "
         "emergency preemption, incident injection, operator safety interlocks."],
        ["simulation/metrics/metrics.py", "Metrics",
         "Computes vehicle_count, average_speed, moving/stopped counts, inflow/outflow "
         "per-minute rolling counters, stopped_percent from raw TraCI subscription data."],
        ["simulation/common/response.py", "Common",
         "build_response() assembles the canonical step-response dict: "
         "{vehicles, traffic_lights, metrics, decision, incidents, timestamp}."],
        ["simulation/networks/chennai/*/simulation.sumocfg", "Config",
         "Per-junction SUMO configuration: network file, route file, begin/end time, "
         "step length (0.25s), collision action, max vehicles, teleport timeout."],
        ["simulation/test_service.py", "Test",
         "Integration test: starts simulation, runs 20 steps, verifies 900–1,100 "
         "active vehicles and correct response schema (20/20 assertions)."],
    ]
    items.append(
        Table(sim_rows, colWidths=[5.8 * cm, 2.4 * cm, 8.8 * cm])
        .setStyle(tbl_style())
    )
    items.append(Spacer(1, 0.4 * cm))

    # ── AI Models / Data ──
    items.append(Paragraph("Models, Data & Outputs", H3))
    items.append(hr())
    model_rows = [
        ["File / Path", "Type", "Responsibility"],
        ["models/xgboost_congestion_model.pkl", "ML Model",
         "XGBoost multi-class congestion classifier. Loaded once; queried every step."],
        ["models/lstm_model.keras", "ML Model",
         "LSTM delay predictor. Estimates corridor wait in minutes."],
        ["data/traffic_weather_full2020.csv", "Dataset",
         "Chennai 2020 traffic + weather data used for model training and decision table generation."],
        ["outputs/traffic_decision_output.csv", "Output",
         "Pre-computed (junction, hour, class) → (signal_time, action, reason) look-up table."],
        ["outputs/predictions.csv", "Output",
         "GRU predictions used to build the decision table."],
        ["static/models/*.glb", "Asset",
         "Kenney CC0 low-poly 3D vehicle models served via /app/static/models/ URL."],
        ["notebooks/*.ipynb", "Training",
         "Jupyter notebooks for training LSTM, XGBoost, GRU and assembling the decision engine."],
    ]
    items.append(
        Table(model_rows, colWidths=[5.0 * cm, 2.2 * cm, 9.8 * cm])
        .setStyle(tbl_style())
    )
    items.append(Spacer(1, 0.4 * cm))

    # ── Config ──
    items.append(Paragraph("Configuration & Infrastructure Files", H3))
    items.append(hr())
    cfg_rows = [
        ["File", "Responsibility"],
        [".streamlit/config.toml",
         "Streamlit server config: enableStaticServing=true (required for 3D model URLs), "
         "port, theme dark base."],
        ["requirements.txt",
         "Python package dependencies: streamlit, pydeck, plotly, traci, sumolib, "
         "xgboost, tensorflow, reportlab, numpy, pandas, pyproj."],
        ["packages.txt", "System-level apt packages for Streamlit Cloud deployment."],
        [".gitignore", "Excludes __pycache__, .venv, *.pyc, SUMO temp files, model binaries."],
        ["test_operator_lifecycle.py",
         "Integration test for operator panel: 10 lifecycle steps — "
         "set_mode, force_phase, extend_green, preemption, incident, release (10/10 pass)."],
    ]
    items.append(
        Table(cfg_rows, colWidths=[5.0 * cm, 12 * cm])
        .setStyle(tbl_style())
    )
    items.append(PageBreak())
    return items


def section_simulation():
    return [
        *section("6. Simulation Engine — SUMO + TraCI"),
        p(
            "Eclipse SUMO (Simulation of Urban MObility) provides the physics engine. "
            "The Python TraCI (Traffic Control Interface) protocol controls it at runtime "
            "over a local TCP socket."
        ),
        Spacer(1, 0.2 * cm),
        Paragraph("Vehicle Types & Chennai Mix", H3), hr(),
        Table(
            [
                ["Type", "Max Speed", "Accel", "Decel", "Min Gap", "Mix %", "Model File"],
                ["Motorcycle",    "45 km/h", "2.5", "4.0", "0.8m", "40%", "motorcycle.glb"],
                ["Car",           "45 km/h", "2.0", "4.5", "1.5m", "25%", "car.glb"],
                ["Auto-Rickshaw", "36 km/h", "1.8", "3.5", "1.2m", "15%", "auto.glb (taxi)"],
                ["Bus",           "35 km/h", "1.0", "3.0", "2.5m",  "8%", "bus.glb (van)"],
                ["Truck",         "30 km/h", "0.8", "3.0", "3.0m",  "7%", "truck.glb"],
                ["Emergency",     "60 km/h", "3.0", "5.0", "1.0m", "<1%", "ambulance.glb"],
            ],
            colWidths=[3.0 * cm, 2.2 * cm, 1.6 * cm, 1.6 * cm, 1.8 * cm, 1.6 * cm, 3.2 * cm],
        ).setStyle(tbl_style()),
        Spacer(1, 0.3 * cm),
        Paragraph("Demand Control", H3), hr(),
        b("Warm start: ~1,000 vehicles pre-loaded via SUMO --load-state before first step."),
        b("Diurnal curve: inflow target varies from ~700 (night) to ~1,400 (peak hour)."),
        b("Rain effect: speedFactor reduced by rain_factor × 0.3 on all vehicle types."),
        b("Step length: 0.25s for smooth physics. Wall-clock pacing via SimulationController."),
        b("Speed ratios: 0.5×, 1.0×, 2.0×, 5.0× selected from sidebar."),
        b("Boundary injection: vehicles spawned at network edge inflow points, not centre."),
        Spacer(1, 0.4 * cm),
    ]


def section_3d_viz():
    return [
        *section("7. 3D Visualization Pipeline"),
        p(
            "The 3D Digital Twin renders in the browser via <b>deck.gl</b> (WebGL) driven by "
            "<b>PyDeck</b>. All layer data is assembled in <code>map_view.py</code> and passed "
            "as columnar Python lists — never as base64 or DataURI strings."
        ),
        Spacer(1, 0.2 * cm),
        Table(
            [
                ["Layer", "deck.gl Type", "What It Shows", "Scale / Units"],
                ["Vehicle models",   "ScenegraphLayer",  "Real low-poly GLB (car/bus/truck/moto/auto/ambulance)",
                 "size_scale per type; real-world metric"],
                ["Polygon fallback", "PolygonLayer",     "Extruded rectangles when WebGL unavailable",
                 "Real lane width (~1.5–2.5m)"],
                ["Signal poles",     "ColumnLayer",      "Steel mast columns at stop-line curb",
                 "radius 0.55m, height 6.5m"],
                ["Lamp heads (×3)",  "ScatterplotLayer", "Red/Amber/Green lamps — lit = full colour, off = dim",
                 "5.5 px radius (screen-space)"],
                ["Lamp halos",       "ScatterplotLayer", "Glow circle around active illuminated lamp",
                 "14 px radius (screen-space)"],
                ["Stop bars",        "PathLayer",        "White painted line across lane at stop line",
                 "3 px width_min_pixels"],
                ["Congestion tint",  "PathLayer",        "35m approach lane coloured by queue/speed",
                 "Green / Amber / Red RGBA"],
                ["Countdown HUD",    "TextLayer",        "⚡AI 42s | Q:7 floating above each head",
                 "12 pt, bottom-aligned"],
                ["Incident markers", "ScatterplotLayer", "Red hazard dots at incident locations",
                 "10 px core, 22 px halo"],
            ],
            colWidths=[3.2 * cm, 3.2 * cm, 6.5 * cm, 4.1 * cm],
        ).setStyle(tbl_style()),
        Spacer(1, 0.3 * cm),
        p("<b>Model orientation fix:</b> Kenney GLB models use +Z forward, +Y up. "
          "deck.gl maps +Z to geographic South (180°). Corrected yaw formula: "
          "<code>yaw = (540 - heading) % 360</code>."),
        p("<b>Static serving:</b> Models served from <code>static/models/*.glb</code> via "
          "Streamlit's built-in static file server as <code>/app/static/models/car.glb</code>. "
          "Leading slash is mandatory for iframe origin resolution."),
        Spacer(1, 0.3 * cm),
    ]


def section_signals():
    return [
        *section("8. Traffic Signal Control System"),
        p(
            "Signal geometry is computed <b>once at startup</b> in "
            "<code>_cache_signal_geometry()</code> and cached in "
            "<code>self._signal_geometry</code> per junction. Each head records "
            "stop-bar coordinates, approach path, pole lat/lon, and lane heading."
        ),
        Spacer(1, 0.2 * cm),
        Paragraph("SUMO State → Lamp Mapping", H3), hr(),
        Table(
            [
                ["SUMO Char", "Lamp Red", "Lamp Amber", "Lamp Green", "Meaning"],
                ["r / R", "✓", "—", "—", "Red — vehicles must stop"],
                ["y / Y", "—", "✓", "—", "Amber — clearance phase"],
                ["g / G", "—", "—", "✓", "Green — vehicles may proceed"],
                ["u",     "✓", "✓", "—", "Red + Amber — transition to green (UK/EU style)"],
                ["o / O", "—", "—", "—", "Off / Flashing — signal inactive"],
            ],
            colWidths=[2.5 * cm, 2.2 * cm, 2.5 * cm, 2.5 * cm, 7.3 * cm],
        ).setStyle(tbl_style()),
        Spacer(1, 0.3 * cm),
        Paragraph("Safety Interlocks (enforced in TraciController)", H3), hr(),
        b("Minimum green: 15s — cannot force a shorter green phase."),
        b("Maximum green: 90s — AI and manual extensions clamped here."),
        b("Amber fixed: 4s — always inserted between green and red; not skippable."),
        b("All-red clearance: 2s — mandatory after amber before next green activates."),
        b("No conflicting greens: TraCI validates phase before writing to SUMO."),
        b("Override auto-expiry: 120s — after which manual/emergency control reverts to AI."),
        Spacer(1, 0.3 * cm),
    ]


def section_operator():
    return [
        *section("9. Operator Control Panel"),
        p(
            "Rendered by <code>operator_panel.py</code> below the 3D map. Provides "
            "five control modes and direct phase manipulation. All commands pass through "
            "the full architecture stack — no shortcuts."
        ),
        Table(
            [
                ["Control Mode", "Behaviour", "Safety"],
                ["AI ADAPTIVE (default)", "AI reads model output and adjusts green timing once per phase entry",
                 "Full interlocks active"],
                ["FIXED-TIME",  "Reverts to the original SUMO baseline programme timing",
                 "Full interlocks active"],
                ["MANUAL",      "Operator selects phase, can extend/shorten (±5s), or force-switch",
                 "120s auto-expiry → AI"],
                ["FLASHING",    "Sets all lamps to amber flashing — intersection caution mode",
                 "Emergency use only"],
                ["ALL-RED",     "Forces all approaches to red — emergency vehicle hold or accident clearance",
                 "Emergency use only"],
            ],
            colWidths=[3.5 * cm, 8.0 * cm, 5.5 * cm],
        ).setStyle(tbl_style()),
        Spacer(1, 0.3 * cm),
        b("Emergency preemption: selects approach direction; sets that approach green, all others red."),
        b("Incident injection: marks a lane blocked; reduces SUMO lane speed; shown as hazard marker on map."),
        b("Command log: every operator action is timestamped and shown in the panel audit trail."),
        Spacer(1, 0.3 * cm),
    ]


def section_kpi():
    return [
        *section("10. KPI & Telemetry Pipeline"),
        p("Nine live KPI cards are assembled every polling cycle from raw TraCI subscription data."),
        Spacer(1, 0.2 * cm),
        Table(
            [
                ["KPI Card", "Source", "Computation", "AI Model Involved"],
                ["Vehicles",      "TraCI subscription",
                 "len(active_vehicle_ids)",       "—"],
                ["Avg Speed",     "TraCI VAR_SPEED",
                 "mean(speeds) × 3.6 → km/h",    "—"],
                ["Congestion",    "XGBoost output",
                 "predict_proba → argmax class",  "XGBoost"],
                ["Signal Time",   "Decision table",
                 "CSV row lookup by hour + class", "Decision Table"],
                ["Est. Delay",    "LSTM output",
                 "LSTM sequence inference → min",  "LSTM"],
                ["Stopped Ratio", "TraCI VAR_SPEED",
                 "count(speed<0.1) / total × 100%","—"],
                ["Queue Length",  "TraCI VAR_SPEED",
                 "count(speed<0.1) vehicles",      "—"],
                ["Moving",        "TraCI VAR_SPEED",
                 "count(speed≥0.1) vehicles",      "—"],
                ["Throughput",    "Outflow counter",
                 "departed vehicles per 60s window","—"],
            ],
            colWidths=[2.8 * cm, 3.2 * cm, 5.5 * cm, 5.5 * cm],
        ).setStyle(tbl_style()),
        Spacer(1, 0.4 * cm),
    ]


def section_config():
    return [
        *section("11. Configuration & Deployment"),
        Paragraph("Key Configuration Constants", H3), hr(),
        Table(
            [
                ["Constant / Setting", "File", "Value", "Effect"],
                ["POLL_INTERVAL_MS", "config.py", "250 ms",
                 "Dashboard refresh rate — 4 FPS live update loop"],
                ["step_length",      "*.sumocfg",  "0.25 s",
                 "SUMO physics time step — smooth vehicle motion"],
                ["MAX_SIMULATION_STEPS", "config.py", "100,000",
                 "Auto-stop guard for unattended continuous runs"],
                ["MAX_HISTORY_POINTS",   "config.py", "300",
                 "Rolling window for Plotly chart history buffers"],
                ["enableStaticServing",  "config.toml", "true",
                 "Required for /app/static/models/*.glb to load in browser"],
                ["min_green",   "traci_controller.py", "15s",
                 "Safety interlock — cannot set green below this"],
                ["max_green",   "traci_controller.py", "90s",
                 "Safety interlock — AI and manual clamped here"],
                ["override_expiry", "traci_controller.py", "120s",
                 "Manual/emergency override auto-reverts to AI after this"],
            ],
            colWidths=[4.0 * cm, 4.0 * cm, 2.2 * cm, 6.8 * cm],
        ).setStyle(tbl_style()),
        Spacer(1, 0.3 * cm),
        Paragraph("How to Run the Project", H3), hr(),
        p("1. Install SUMO and set SUMO_HOME environment variable."),
        Paragraph("1. Install SUMO and set SUMO_HOME environment variable.", MONO),
        Paragraph("2. Install Python dependencies:  pip install -r requirements.txt", MONO),
        Paragraph("3. Activate virtual environment:  .venv\\Scripts\\activate", MONO),
        Paragraph("4. Launch dashboard:  streamlit run dashboard/app.py", MONO),
        Paragraph("5. Select junction in sidebar, choose speed, click Start.", MONO),
        Spacer(1, 0.4 * cm),
    ]


def section_design():
    return [
        *section("12. Key Design Decisions"),
        Paragraph("Why TraCI over SUMO's built-in runner?", H3), hr(),
        p(
            "TraCI gives step-level control, allowing the system to pause, reset, inject vehicles, "
            "read individual vehicle states, and change signal programmes mid-run — all in real-time. "
            "The built-in runner only produces log files after a full run."
        ),
        Spacer(1, 0.2 * cm),
        Paragraph("Why PyDeck / deck.gl for the map?", H3), hr(),
        p(
            "deck.gl is WebGL-accelerated and handles 1,000+ ScenegraphLayer objects at interactive "
            "frame rates (40–60 FPS). Folium and Leaflet cannot render 3D extruded objects or GLB models. "
            "Plotly's map layers lack 3D model support."
        ),
        Spacer(1, 0.2 * cm),
        Paragraph("Why a single SimulationService singleton?", H3), hr(),
        p(
            "Streamlit re-runs the script on every user interaction. Using @st.cache_resource ensures "
            "a single SimulationService (and thus a single SUMO process) is shared across all reruns "
            "and all browser sessions. Without this, each rerun would spawn a new SUMO instance."
        ),
        Spacer(1, 0.2 * cm),
        Paragraph("Why AI signal actuation only on phase entry?", H3), hr(),
        p(
            "Applying a new green-time duration every 250ms step causes the SUMO programme to reset "
            "every step — vehicles never see a stable signal and the junction deadlocks. The fix: "
            "track the last seen phase index and apply AI timing only when the phase index changes "
            "to a new green phase."
        ),
        Spacer(1, 0.2 * cm),
        Paragraph("Why repr() was replaced with quoted string literals in PyDeck?", H3), hr(),
        p(
            "<code>repr('pixels')</code> produces the string <code>\"'pixels'\"</code> (with inner "
            "quotes). deck.gl's JSON parser does not recognise this as a valid radiusUnits enum value "
            "and silently falls back to 'meters'. With radius=14, that rendered 14-metre circles — "
            "the giant coloured donut visible on the map. Fix: pass the string as "
            "<code>\"'pixels'\"</code> directly so deck.gl receives the correct enum."
        ),
        Spacer(1, 0.4 * cm),
        HRFlowable(width="100%", thickness=1.0, color=C_CYAN, spaceAfter=10),
        Paragraph(
            "End of Report — AI Smart Traffic Management System — Final Year Engineering Project",
            CAPTION,
        ),
        Spacer(1, 0.2 * cm),
    ]


# ─────────────────────────────────────────────────────────────────────
#   BUILD PDF
# ─────────────────────────────────────────────────────────────────────

def build_pdf():
    doc = SimpleDocTemplate(
        OUT_PATH,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.4 * cm,
        title="AI Smart Traffic Management System — Technical Report",
        author="Final Year Project",
        subject="Project Architecture, Data Flow & Model Impact",
    )

    story = []
    story += cover_page()
    story += toc_page()
    story += section_overview()
    story += section_architecture()
    story += section_dataflow()
    story += [PageBreak()]
    story += section_models()
    story += [PageBreak()]
    story += section_files()
    story += section_simulation()
    story += section_3d_viz()
    story += section_signals()
    story += section_operator()
    story += section_kpi()
    story += section_config()
    story += section_design()

    doc.build(story, onFirstPage=_page_deco, onLaterPages=_page_deco)
    size_kb = os.path.getsize(OUT_PATH) // 1024
    print(f"[OK] PDF saved → {OUT_PATH}  ({size_kb} KB)")


if __name__ == "__main__":
    build_pdf()
