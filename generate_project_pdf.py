"""
AI Smart Traffic Management System — Project Summary PDF Generator
Generates a professional A4 PDF covering system architecture, workflows,
file reference, AI decision engine, and all major components.
"""

import os
import sys
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.colors import (
    Color, HexColor, white, black
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether
)
from reportlab.platypus.flowables import Flowable
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.lib import colors

# ─────────────────────────── BRAND PALETTE ───────────────────────────
BG_DARK    = HexColor("#070B14")
BG_MID     = HexColor("#0D1420")
BG_PANEL   = HexColor("#111927")
CYAN       = HexColor("#00E5FF")
BLUE       = HexColor("#3B82F6")
VIOLET     = HexColor("#8B5CF6")
SUCCESS    = HexColor("#22C55E")
WARNING    = HexColor("#F59E0B")
DANGER     = HexColor("#EF4444")
TEXT_LIGHT = HexColor("#E8EDF5")
TEXT_MID   = HexColor("#8B98AC")
TEXT_MUTED = HexColor("#5A6478")
WHITE      = white
BLACK      = black

PAGE_W, PAGE_H = A4   # 595.28 × 841.89 pt

OUT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "Smart_Traffic_System_Project_Summary.pdf"
)

# ─────────────────────────── CUSTOM FLOWABLES ────────────────────────

class ColorBar(Flowable):
    """Full-width horizontal color accent bar."""
    def __init__(self, color=CYAN, height=3, width=None):
        super().__init__()
        self.color  = color
        self.height = height
        self._w     = width

    def wrap(self, aW, aH):
        self.width = self._w or aW
        return self.width, self.height

    def draw(self):
        self.canv.setFillColor(self.color)
        self.canv.rect(0, 0, self.width, self.height, stroke=0, fill=1)


class SectionHeader(Flowable):
    """Styled section header with cyan accent left-border."""
    def __init__(self, number, title, color=CYAN):
        super().__init__()
        self.number = number
        self.title  = title
        self.color  = color
        self.height = 32

    def wrap(self, aW, aH):
        self.width = aW
        return aW, self.height

    def draw(self):
        c = self.canv
        # Dark background strip
        c.setFillColor(BG_PANEL)
        c.roundRect(0, 0, self.width, self.height, 4, stroke=0, fill=1)
        # Cyan left accent
        c.setFillColor(self.color)
        c.rect(0, 0, 4, self.height, stroke=0, fill=1)
        # Number badge
        c.setFillColor(self.color)
        c.roundRect(10, 6, 20, 20, 3, stroke=0, fill=1)
        c.setFillColor(BLACK)
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(20, 11, str(self.number))
        # Title
        c.setFillColor(TEXT_LIGHT)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(38, 10, self.title)


class SubHeader(Flowable):
    """Small sub-section heading with colored dot."""
    def __init__(self, title, color=CYAN):
        super().__init__()
        self.title  = title
        self.color  = color
        self.height = 20

    def wrap(self, aW, aH):
        self.width = aW
        return aW, self.height

    def draw(self):
        c = self.canv
        c.setFillColor(self.color)
        c.circle(5, 10, 4, stroke=0, fill=1)
        c.setFillColor(TEXT_LIGHT)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(14, 6, self.title)


class InfoBox(Flowable):
    """Highlighted info / note box."""
    def __init__(self, text, color=BLUE, label="NOTE", width=None, height=None):
        super().__init__()
        self._text   = text
        self.color   = color
        self._label  = label
        self._w      = width
        self._h      = height or 48

    def wrap(self, aW, aH):
        self.width  = self._w or aW
        self.height = self._h
        return self.width, self.height

    def draw(self):
        c = self.canv
        # Panel background
        c.setFillColor(Color(
            self.color.red, self.color.green, self.color.blue, alpha=0.12
        ))
        c.roundRect(0, 0, self.width, self.height, 5, stroke=0, fill=1)
        # Left border
        c.setFillColor(self.color)
        c.rect(0, 0, 3, self.height, stroke=0, fill=1)
        # Label
        c.setFillColor(self.color)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(10, self.height - 12, self._label)
        # Body text
        c.setFillColor(TEXT_LIGHT)
        c.setFont("Helvetica", 8.5)
        # Simple word-wrap
        words = self._text.split()
        line, lines, limit = [], [], self.width - 20
        for w in words:
            test = " ".join(line + [w])
            if c.stringWidth(test, "Helvetica", 8.5) < limit:
                line.append(w)
            else:
                lines.append(" ".join(line))
                line = [w]
        if line:
            lines.append(" ".join(line))
        y = self.height - 24
        for ln in lines:
            if y < 4:
                break
            c.drawString(10, y, ln)
            y -= 11


# ─────────────────────────── PAGE TEMPLATE ───────────────────────────

def _header_footer(canv, doc):
    """Draw header logo strip and footer on every page."""
    canv.saveState()
    # ── Top bar ──
    canv.setFillColor(BG_DARK)
    canv.rect(0, PAGE_H - 36, PAGE_W, 36, stroke=0, fill=1)
    canv.setFillColor(CYAN)
    canv.rect(0, PAGE_H - 36, PAGE_W, 2, stroke=0, fill=1)
    canv.setFillColor(TEXT_LIGHT)
    canv.setFont("Helvetica-Bold", 9)
    canv.drawString(28, PAGE_H - 23, "🚦  AI Smart Traffic Management System")
    canv.setFillColor(TEXT_MID)
    canv.setFont("Helvetica", 8)
    canv.drawRightString(PAGE_W - 28, PAGE_H - 23, "Urban Traffic Authority Control Center")

    # ── Bottom bar ──
    canv.setFillColor(BG_DARK)
    canv.rect(0, 0, PAGE_W, 28, stroke=0, fill=1)
    canv.setFillColor(CYAN)
    canv.rect(0, 28, PAGE_W, 1, stroke=0, fill=1)
    canv.setFillColor(TEXT_MID)
    canv.setFont("Helvetica", 7.5)
    canv.drawString(28, 10, f"Generated: {datetime.now().strftime('%d %B %Y')}")
    canv.drawCentredString(PAGE_W / 2, 10, "CONFIDENTIAL — FINAL YEAR PROJECT")
    canv.drawRightString(PAGE_W - 28, 10, f"Page {doc.page}")
    canv.restoreState()


# ─────────────────────────── STYLES ──────────────────────────────────

def build_styles():
    base = getSampleStyleSheet()

    normal = ParagraphStyle(
        "NormalDark", parent=base["Normal"],
        fontName="Helvetica", fontSize=9.5, leading=15,
        textColor=TEXT_LIGHT, spaceAfter=6
    )
    body_j = ParagraphStyle(
        "BodyJ", parent=normal,
        alignment=TA_JUSTIFY, spaceAfter=8
    )
    code = ParagraphStyle(
        "Code", parent=base["Code"],
        fontName="Courier", fontSize=8, leading=12,
        textColor=CYAN, backColor=BG_MID,
        leftIndent=10, rightIndent=10, spaceAfter=8
    )
    bullet = ParagraphStyle(
        "Bullet", parent=normal,
        leftIndent=16, bulletIndent=6,
        spaceAfter=4
    )
    caption = ParagraphStyle(
        "Caption", parent=normal,
        fontSize=8, textColor=TEXT_MUTED,
        alignment=TA_CENTER, spaceAfter=4
    )
    return dict(normal=normal, body=body_j, code=code, bullet=bullet, caption=caption)


# ─────────────────────────── TABLE HELPER ────────────────────────────

def styled_table(data, col_widths, header_bg=BG_MID, header_fg=CYAN,
                 stripe=True, font_size=8.5):
    tbl = Table(data, colWidths=col_widths)
    cmds = [
        ("BACKGROUND",  (0, 0), (-1,  0),  header_bg),
        ("TEXTCOLOR",   (0, 0), (-1,  0),  header_fg),
        ("FONTNAME",    (0, 0), (-1,  0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1),  font_size),
        ("FONTNAME",    (0, 1), (-1, -1),  "Helvetica"),
        ("TEXTCOLOR",   (0, 1), (-1, -1),  TEXT_LIGHT),
        ("GRID",        (0, 0), (-1, -1),  0.4, HexColor("#1E2D45")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [BG_PANEL, BG_MID] if stripe else [BG_PANEL]),
        ("VALIGN",      (0, 0), (-1, -1),  "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1),  6),
        ("RIGHTPADDING",(0, 0), (-1, -1),  6),
        ("TOPPADDING",  (0, 0), (-1, -1),  5),
        ("BOTTOMPADDING",(0,0), (-1, -1),  5),
        ("ROUNDEDCORNERS", [4]),
    ]
    tbl.setStyle(TableStyle(cmds))
    return tbl


# ─────────────────────────── COVER PAGE ──────────────────────────────

def cover_page(canv, doc):
    """Drawn separately for page 1."""
    canv.saveState()

    # Full-page gradient-ish background
    canv.setFillColor(BG_DARK)
    canv.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)

    # Decorative cyan arc band top-right
    canv.setStrokeColor(Color(0, 0.9, 1, alpha=0.15))
    canv.setLineWidth(60)
    canv.arc(PAGE_W - 60, PAGE_H - 60, PAGE_W + 200, PAGE_H + 200, 180, 90)

    # Violet lower-left accent
    canv.setFillColor(Color(0.55, 0.36, 0.96, alpha=0.08))
    canv.circle(-30, 80, 180, stroke=0, fill=1)

    # Top cyan rule
    canv.setFillColor(CYAN)
    canv.rect(0, PAGE_H - 5, PAGE_W, 5, stroke=0, fill=1)

    # Institution label
    canv.setFillColor(CYAN)
    canv.setFont("Helvetica-Bold", 10)
    canv.drawCentredString(PAGE_W / 2, PAGE_H - 60, "FINAL YEAR PROJECT DOCUMENTATION")

    # Divider
    canv.setStrokeColor(HexColor("#1E2D45"))
    canv.setLineWidth(1)
    canv.line(50, PAGE_H - 75, PAGE_W - 50, PAGE_H - 75)

    # Traffic light icon (simplified SVG-like circles)
    cx = PAGE_W / 2
    signal_top = PAGE_H - 160
    canv.setFillColor(HexColor("#1A2535"))
    canv.roundRect(cx - 22, signal_top - 90, 44, 110, 8, stroke=0, fill=1)
    for i, col in enumerate([DANGER, WARNING, SUCCESS]):
        cy = signal_top - 15 - i * 32
        canv.setFillColor(Color(col.red, col.green, col.blue, alpha=0.25))
        canv.circle(cx, cy, 12, stroke=0, fill=1)
        if i == 2:  # Green lit
            canv.setFillColor(SUCCESS)
            canv.circle(cx, cy, 10, stroke=0, fill=1)
            canv.setFillColor(Color(0.13, 0.78, 0.37, alpha=0.3))
            canv.circle(cx, cy, 18, stroke=0, fill=1)

    # Main title
    canv.setFillColor(TEXT_LIGHT)
    canv.setFont("Helvetica-Bold", 26)
    canv.drawCentredString(PAGE_W / 2, PAGE_H - 290,
                           "AI Smart Traffic Management System")

    # Subtitle
    canv.setFillColor(CYAN)
    canv.setFont("Helvetica-Bold", 13)
    canv.drawCentredString(PAGE_W / 2, PAGE_H - 318,
                           "Complete Project Summary & Technical Documentation")

    # Cyan rule under title
    canv.setFillColor(CYAN)
    canv.rect(PAGE_W / 2 - 90, PAGE_H - 332, 180, 2, stroke=0, fill=1)

    # Description box
    desc_y = PAGE_H - 390
    canv.setFillColor(BG_PANEL)
    canv.roundRect(60, desc_y - 60, PAGE_W - 120, 70, 8, stroke=0, fill=1)
    canv.setFillColor(CYAN)
    canv.rect(60, desc_y - 60, 4, 70, stroke=0, fill=1)
    canv.setFillColor(TEXT_LIGHT)
    canv.setFont("Helvetica", 10)
    lines = [
        "An AI-powered urban traffic control system using SUMO + TraCI simulation,",
        "Gemini-aligned AI decision engine, 3D PyDeck live map, Streamlit dashboard,",
        "and ML-based signal optimization across four Chennai junctions.",
    ]
    for i, ln in enumerate(lines):
        canv.drawCentredString(PAGE_W / 2, desc_y - 5 - i * 16, ln)

    # Metadata grid
    meta_y = PAGE_H - 500
    canv.setFillColor(BG_MID)
    canv.roundRect(60, meta_y - 60, PAGE_W - 120, 70, 8, stroke=0, fill=1)

    meta = [
        ("City / Locations", "Chennai — Gemini, Central, Kathipara, Saidapet"),
        ("Simulation Engine",  "Eclipse SUMO + TraCI Python API"),
        ("AI / Decision Layer","CSV Decision Engine (ML outputs) + AI Explanation"),
        ("Frontend",           "Streamlit 1.x + PyDeck 3D Map + Plotly Charts"),
        ("Language",           "Python 3.11+ (.venv)"),
        ("Generated",          datetime.now().strftime("%d %B %Y, %H:%M")),
    ]
    canv.setFont("Helvetica-Bold", 8.5)
    canv.setFillColor(CYAN)
    canv.drawString(76, meta_y + 2, "Project Metadata")
    for i, (k, v) in enumerate(meta):
        row_y = meta_y - 14 - i * 12
        canv.setFont("Helvetica-Bold", 8)
        canv.setFillColor(TEXT_MID)
        canv.drawString(76, row_y, f"{k}:")
        canv.setFont("Helvetica", 8)
        canv.setFillColor(TEXT_LIGHT)
        canv.drawString(240, row_y, v)

    # Bottom rule
    canv.setFillColor(CYAN)
    canv.rect(0, 0, PAGE_W, 4, stroke=0, fill=1)
    canv.setFillColor(TEXT_MUTED)
    canv.setFont("Helvetica", 7.5)
    canv.drawCentredString(PAGE_W / 2, 12,
        "CONFIDENTIAL — FOR ACADEMIC SUBMISSION ONLY")

    canv.restoreState()


# ─────────────────────────── CONTENT BUILDER ─────────────────────────

def build_story(S):
    """Build and return the full list of Platypus flowables."""
    N, B, C, BL, CAP = S["normal"], S["body"], S["code"], S["bullet"], S["caption"]
    story = []
    sp = lambda n=1: Spacer(1, n * 6)
    hr = lambda c=CYAN: HRFlowable(width="100%", thickness=0.5, color=c, spaceAfter=4)

    def sec(num, title, color=CYAN):
        story.append(sp(2))
        story.append(SectionHeader(num, title, color=color))
        story.append(sp())

    def sub(title, color=CYAN):
        story.append(sp())
        story.append(SubHeader(title, color=color))
        story.append(sp(0.5))

    def p(text, style=None):
        story.append(Paragraph(text, style or B))

    def bullet(text, color=CYAN):
        story.append(Paragraph(
            f'<font color="#{color.hexval()[2:]}" size="11">▸</font>  {text}', BL))

    def infobox(text, color=BLUE, label="NOTE", h=48):
        story.append(sp())
        story.append(InfoBox(text, color=color, label=label, height=h))
        story.append(sp())

    # ── TABLE OF CONTENTS ────────────────────────────────────────────
    story.append(SectionHeader("", "Table of Contents", color=VIOLET))
    story.append(sp())
    toc_rows = [
        ("Section", "Title", "Topic"),
        ("1",  "Executive Summary",           "What the system does"),
        ("2",  "System Architecture",          "Layers, modules, technology stack"),
        ("3",  "Complete Data Flow",           "Step-by-step pipeline"),
        ("4",  "File Architecture Reference",  "Every file — path, purpose, key functions"),
        ("5",  "AI Decision Engine",           "CSV decision layer, ML outputs, time alignment"),
        ("6",  "SUMO Network Integration",     "TraCI, junction networks, warmstart"),
        ("7",  "Traffic Signal Control Logic", "Phase lifecycle, AI actuation algorithm"),
        ("8",  "Dashboard Components",         "All 7 frontend components explained"),
        ("9",  "Performance Architecture",     "Fragment polling, caching, throttling"),
        ("10", "Vehicle Simulation Engine",    "Demand injection, Chennai vehicle mix"),
        ("11", "Known Limitations & Roadmap",  "Current constraints, future work"),
    ]
    story.append(styled_table(toc_rows, [30, 170, 300]))
    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 1 — EXECUTIVE SUMMARY
    # ═══════════════════════════════════════════════════════════════
    sec(1, "Executive Summary")
    p("""The <b>AI Smart Traffic Management System</b> is a full-stack, real-time traffic
      simulation and control platform built for the city of Chennai, India. It couples
      Eclipse SUMO (Simulation of Urban MObility) — an open-source, microscopic
      traffic simulator — with a Python AI decision engine and a live Streamlit web
      dashboard to demonstrate adaptive, data-driven traffic signal control across
      four major urban junctions.""")
    p("""At its core the system addresses a universal urban problem: static, pre-timed
      traffic signals that waste green time during low demand and cause queuing
      during peak hours. By reading AI/ML-generated decisions from a decision table
      keyed to time-of-day and junction conditions, the system dynamically adjusts
      signal green-phase durations in real time, reducing average queue length,
      minimising vehicle delay, and enabling priority preemption for emergency
      vehicles.""")

    sub("Key Capabilities")
    for item in [
        "<b>Live 3D Map Visualisation</b> — vehicles and signal heads rendered as 3D extruded shapes on a dark satellite map using PyDeck (deck.gl) with real SUMO coordinates.",
        "<b>AI-Adaptive Signal Timing</b> — green phase durations controlled by an ML decision table (outputs/traffic_decision_output.csv) with time-of-day alignment (15-min buckets).",
        "<b>Multi-Junction Digital Twin</b> — four real Chennai junctions modelled with actual road geometry in SUMO .net.xml networks.",
        "<b>Real-Time KPI Dashboard</b> — 9 live KPI cards (vehicle count, avg speed, stopped vehicles, moving vehicles, min/max speed, simulation time) refreshed at 250 ms.",
        "<b>Emergency Vehicle Preemption</b> — the simulation controller detects emergency-flagged vehicles and can override normal signal phases.",
        "<b>Weather Scenario Modelling</b> — a rain toggle adjusts vehicle insertion rates to simulate reduced traffic capacity.",
        "<b>Chart Analytics</b> — throttled Plotly trend charts track speed, volume, queue length, estimated delay and AI-recommended signal time over a 300-step rolling window.",
    ]:
        bullet(item)

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 2 — SYSTEM ARCHITECTURE
    # ═══════════════════════════════════════════════════════════════
    sec(2, "System Architecture")
    p("""The system is structured as three distinct horizontal layers communicating
      through clearly defined Python interfaces. This separation ensures that the
      SUMO simulation backend can be replaced or extended without touching the
      dashboard, and that the dashboard can be swapped without altering simulation
      logic.""")

    sub("Architecture Layers")
    layers = [
        ["Layer", "Technology", "Purpose"],
        ["Presentation\n(Dashboard)",
         "Streamlit 1.x\nPyDeck / deck.gl\nPlotly",
         "Browser-based live dashboard: 3D map, KPI cards,\ntrend charts, AI recommendation panel, sidebar controls."],
        ["Bridge\n(API Client)",
         "Python st.cache_resource\nThread-safe singleton",
         "In-process bridge between Streamlit session and\nSimulationService. Wraps start/stop/step/status calls."],
        ["Simulation\n(Backend)",
         "Eclipse SUMO\nTraCI Python API\nNumPy / pyproj",
         "Microscopic traffic physics; vehicle insertion;\ntraffic light control via TraCI commands; metric calc."],
        ["AI Decision\n(Engine)",
         "Pandas CSV reader\nML-generated table",
         "Reads pre-computed AI decisions from CSV;\nmatches nearest 15-min time bucket; returns signal times."],
        ["Network Data\n(SUMO Files)",
         ".net.xml / .rou.xml\n.sumocfg / .xml",
         "Real road geometry for 4 Chennai junctions;\nroute demand definitions; edge statistics; warmstart data."],
    ]
    story.append(styled_table(layers, [65, 115, 320], font_size=8))
    story.append(sp())

    sub("Technology Stack")
    tech_rows = [
        ["Component", "Library / Tool", "Version"],
        ["Simulation Engine",   "Eclipse SUMO",           "1.19+"],
        ["TraCI Interface",     "traci (Python)",          "bundled with SUMO"],
        ["Coordinate Transform","pyproj + NumPy",          "3.x / 1.26+"],
        ["Web Dashboard",       "Streamlit",               "1.32+"],
        ["3D Map Rendering",    "pydeck (deck.gl)",        "0.9+"],
        ["Chart Library",       "Plotly",                  "5.x"],
        ["Data Processing",     "Pandas",                  "2.x"],
        ["PDF Generation",      "ReportLab",               "4.x"],
        ["Runtime",             "Python",                  "3.11+"],
    ]
    story.append(styled_table(tech_rows, [160, 180, 160]))
    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 3 — COMPLETE DATA FLOW
    # ═══════════════════════════════════════════════════════════════
    sec(3, "Complete Data Flow & Workflow")
    p("""The system operates as a closed-loop polling pipeline. Every 250 milliseconds
      the Streamlit fragment fires, advances the SUMO simulation by N steps (where N
      is the user-selected speed multiplier), retrieves the full simulation state,
      runs the AI decision lookup, computes metrics, and re-renders the UI.
      The following describes the complete data path from user action to screen.""")

    sub("Step-by-Step Pipeline")
    pipeline = [
        ["Step", "Actor", "Action / Data"],
        ["1", "User",             "Clicks 'Start Simulation' in sidebar"],
        ["2", "sidebar.py",       "Calls api_client.initialize(city, junction, date)"],
        ["3", "api_client.py",    "Creates SimulationService singleton; loads SUMO network"],
        ["4", "SimulationService","Reads .sumocfg; starts SUMO process via TraCI; loads warmstart"],
        ["5", "Streamlit @fragment","Re-runs every 250 ms while status=RUNNING"],
        ["6", "@fragment",        "Calls api_client.step_simulation(speed, clock, rain_flag)"],
        ["7", "SimulationService","Calls SimulationController.apply_ai_decision()"],
        ["8", "SimulationController","Reads traffic_decision_output.csv; aligns to nearest 15-min bucket"],
        ["9", "SimulationController","On phase-transition → traci.trafficlight.setPhaseDuration()"],
        ["10","TraciController",  "Calls _inject_continuous_traffic() — adds vehicles per demand curve"],
        ["11","TraciController",  "Calls traci.simulationStep() — advances SUMO physics engine"],
        ["12","TraciController",  "Calls get_simulation_state() — reads all vehicle positions + TLS states"],
        ["13","MetricsEngine",    "Calculates: vehicle_count, avg_speed, min/max speed, stopped/moving"],
        ["14","success_response()","Wraps everything into standard JSON-like dict"],
        ["15","api_client.py",    "Returns response to Streamlit fragment"],
        ["16","app.py",           "Saves response to st.session_state.latest_response"],
        ["17","app.py",           "Calls push_history() — appends to rolling 300-point window"],
        ["18","render_kpi_cards()","Reads metrics dict → renders 9 KPI metric cards"],
        ["19","render_map()",     "Builds PyDeck layers from vehicles[] and traffic_lights[]"],
        ["20","render_charts()",  "(Every 3rd step) Rebuilds Plotly trend charts from history"],
        ["21","render_ai_panel()","Reads decision{} → renders AI recommendation glass panel"],
    ]
    story.append(styled_table(pipeline, [22, 115, 363], font_size=8))
    story.append(sp())

    infobox(
        "The polling loop runs at 250 ms (4 FPS) with speed multiplier 1–5x. "
        "Chart redraws are throttled to every 3rd step to prevent browser main-thread lag. "
        "PyDeck map updates on every step since only data changes, not layer config.",
        color=CYAN, label="PERFORMANCE NOTE", h=52
    )

    sub("Response Payload Structure")
    p("Every call to <b>step_simulation()</b> returns a dict with these top-level keys:")
    resp_rows = [
        ["Key", "Type", "Contents"],
        ["success",        "bool",       "True if simulation step completed without error"],
        ["message",        "str",        "Human-readable status message"],
        ["timestamp",      "str",        "ISO timestamp of the response"],
        ["stats",          "dict",       "Raw SUMO stats: time, departed, arrived, teleported"],
        ["simulation",     "dict",       "Alias of stats (for backwards compatibility)"],
        ["decision",       "dict",       "Active AI decision row from the CSV (all columns)"],
        ["metrics",        "dict",       "Computed metrics: vehicle_count, avg_speed, etc."],
        ["vehicles",       "list[dict]", "All active vehicles with id, lat, lon, speed, type, angle"],
        ["traffic_lights", "list[dict]", "All TLS with id, state string, lat, lon, phase"],
    ]
    story.append(styled_table(resp_rows, [90, 90, 320]))
    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 4 — FILE ARCHITECTURE REFERENCE
    # ═══════════════════════════════════════════════════════════════
    sec(4, "File Architecture Reference")
    p("""Every source file in the project is listed below with its purpose and the
      key functions / classes it exposes. Files are grouped by subsystem.""")

    sub("Dashboard — Entrypoint & Configuration")
    dash_files = [
        ["File", "Purpose", "Key Functions / Classes"],
        ["dashboard/app.py",
         "Main Streamlit entrypoint. Configures page, initialises state, renders sidebar and header once, runs live polling fragment.",
         "live_section() @st.fragment, page config, layout columns"],
        ["dashboard/config.py",
         "Single source of truth for all dashboard constants: paths, polling intervals, colour palette, vehicle colours, TLS state colours.",
         "COLORS, VEHICLE_TYPE_COLORS, TRAFFIC_LIGHT_STATE_COLORS, POLL_INTERVAL_MS, MAX_HISTORY_POINTS"],
    ]
    story.append(styled_table(dash_files, [130, 190, 180], font_size=8))

    sub("Dashboard — Components")
    comp_files = [
        ["File", "Purpose", "Key Functions"],
        ["components/header.py",
         "Top app-bar: title, city/junction chip, sim-time chip, running status pill.",
         "render_header()"],
        ["components/sidebar.py",
         "Left sidebar: city selector, junction selector, date/time picker, speed slider, rain toggle, Start/Stop/Reset buttons.",
         "render_sidebar()"],
        ["components/kpi_cards.py",
         "9-column KPI header row showing vehicle count, avg speed, max/min speed, moving/stopped counts, simulation time.",
         "render_kpi_cards()"],
        ["components/map_view.py",
         "3D PyDeck map with PolygonLayer (extruded 3D vehicles), ColumnLayer (steel mast poles), ScatterplotLayer (LED signal heads + halos + approach bars), TextLayer (countdown HUD). Plus Telemetry board below map.",
         "render_map(), _build_vehicle_layer(), _build_signal_layers(), _build_hud_layer()"],
        ["components/charts.py",
         "Live Plotly trend charts: vehicle count, avg speed, moving/stopped split, estimated delay, AI signal time. Throttled to every 3rd step. Max 50 plot points.",
         "render_charts(), _build_charts()"],
        ["components/ai_panel.py",
         "Right-column AI recommendation glass panel: priority level, alert level, predicted congestion/flow, risk score, emergency response, route recommendation, AI explanation.",
         "render_ai_panel()"],
    ]
    story.append(styled_table(comp_files, [120, 200, 180], font_size=7.5))

    sub("Dashboard — Utilities")
    util_files = [
        ["File", "Purpose", "Key Functions"],
        ["utils/api_client.py",
         "In-process bridge between Streamlit and SimulationService. Uses @st.cache_resource for thread-safe singleton. Exposes start/stop/step/status/reset interface.",
         "get_service(), initialize(), start_simulation(), step_simulation(), stop_simulation(), reset_simulation()"],
        ["utils/icons.py",
         "Vehicle polygon builder for PyDeck PolygonLayer. Computes rotated, scaled rectangle coordinates for each vehicle. 3D-ready with per-type elevation heights.",
         "build_vehicle_polygon(), get_vehicle_color(), get_vehicle_elevation()"],
        ["utils/session_state.py",
         "Centralises all st.session_state keys. Provides init, push_history (rolling 300-pt append), and reset_history.",
         "init_session_state(), push_history(), reset_history(), _safe_float()"],
        ["utils/formatting.py",
         "Small dependency-free utilities: safe dict access, number formatting, time formatting, badge HTML, status colours.",
         "safe_get(), fmt_number(), fmt_time(), badge_html(), level_color(), status_color()"],
        ["styles/theme.py",
         "Injects global CSS into the Streamlit page. Dark glassmorphism theme with custom scrollbars, glass panels, badges, KPI cards, AI rows.",
         "inject_global_css()"],
    ]
    story.append(styled_table(util_files, [120, 200, 180], font_size=7.5))
    story.append(sp())

    sub("Simulation — Backend Engine")
    sim_files = [
        ["File", "Purpose", "Key Functions / Classes"],
        ["simulation/services/simulation_service.py",
         "Thread-safe public API for the entire simulation backend. Manages lifecycle (initialize → start → run_step → stop). Single instance cached by api_client.",
         "SimulationService, initialize(), start(), run_step(), stop(), get_status()"],
        ["simulation/controller/simulation_controller.py",
         "Orchestrates AI decisions → TraCI traffic light commands. Reads CSV decision table, aligns to time-of-day, programs green-phase durations on phase transitions only.",
         "SimulationController, apply_ai_decision(), _load_decision_table(), _get_active_decision()"],
        ["simulation/controller/traci_controller.py",
         "Raw TraCI interface: vehicle subscription, TLS geometry retrieval, emergency preemption, incident processing, demand injection, coordinate transform.",
         "TraciController, step(), get_simulation_state(), get_vehicle_data(), get_traffic_light_data(), _inject_continuous_traffic()"],
        ["simulation/metrics/metrics.py",
         "Pure-Python metrics calculator. Iterates vehicle list to compute speed stats and stopped/moving counts.",
         "MetricsEngine, calculate_metrics()"],
        ["simulation/common/response.py",
         "Standard response envelope factory. Wraps simulation state dict into success/error response format.",
         "success_response(), error_response()"],
    ]
    story.append(styled_table(sim_files, [150, 185, 165], font_size=7.5))

    sub("SUMO Network Files (per junction)")
    net_files = [
        ["File Pattern", "Junction", "Purpose"],
        ["networks/chennai/gemini/network.net.xml",    "Gemini Flyover",    "Road geometry, lanes, junctions, TLS programs (13.052°N 80.250°E)"],
        ["networks/chennai/central/network.net.xml",   "Central Station",   "Road geometry for Central junction (13.0664°N 80.2664°E)"],
        ["networks/chennai/kathipara/network.net.xml", "Kathipara Cloverleaf","Complex cloverleaf interchange (13.0016°N 80.1947°E)"],
        ["networks/chennai/saidapet/network.net.xml",  "Saidapet Junction", "Saidapet road network (13.0181°N 80.2169°E)"],
        ["*/routes.rou.xml",   "All", "Vehicle route definitions and flow demands"],
        ["*/simulation.sumocfg","All","SUMO configuration: links net.xml, rou.xml, sets step length"],
        ["*/edgeData.xml",     "All","Edge-level traffic statistics output from SUMO"],
        ["*/warmstart_*.xml",  "All","Pre-warmed simulation state for instant traffic at startup"],
    ]
    story.append(styled_table(net_files, [170, 100, 230], font_size=7.5))

    sub("AI / Data Files")
    data_files = [
        ["File", "Purpose"],
        ["outputs/traffic_decision_output.csv",
         "Pre-generated ML decision table. Each row covers a 15-minute time window and junction scenario. Columns include: Time_Period, Junction, Recommended_Signal_Time, Predicted_Flow, Predicted_Congestion, Priority_Level, Alert_Level, Risk_Score, Emergency_Response, Route_Recommendation, Estimated_Delay_Min, AI_Explanation."],
        ["generate_project_pdf.py",
         "This script — generates the professional project summary PDF using ReportLab."],
    ]
    story.append(styled_table(data_files, [160, 340], font_size=8))
    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 5 — AI DECISION ENGINE
    # ═══════════════════════════════════════════════════════════════
    sec(5, "AI Decision Engine")
    p("""The AI decision layer is a lookup-driven system that maps current simulation
      conditions (time-of-day, junction) to a pre-computed set of AI recommendations.
      This design decouples the ML model training (done offline) from the real-time
      simulation loop, ensuring deterministic, low-latency decisions at runtime.""")

    sub("How the Decision Table Works")
    bullet("The file <b>outputs/traffic_decision_output.csv</b> contains rows generated by an ML model trained on historical Chennai traffic patterns.")
    bullet("Each row corresponds to a specific 15-minute time window (e.g. 08:00–08:15, 08:15–08:30) for a specific junction.")
    bullet("At each simulation step, SimulationController reads the user-selected scenario clock from the Streamlit sidebar.")
    bullet("It converts the clock time to the nearest 15-minute bucket and looks up the matching row in the CSV.")
    bullet("The <b>Recommended_Signal_Time</b> column is extracted and clamped to 15–120 seconds.")
    bullet("This recommended time is applied to the active green phase of each traffic light controller via TraCI.")

    sub("Decision Table Columns")
    cols = [
        ["Column", "Type", "Description"],
        ["Time_Period",          "str",   "15-min bucket label e.g. '08:00–08:15'"],
        ["Junction",             "str",   "Junction identifier e.g. 'gemini'"],
        ["Recommended_Signal_Time","int", "AI-recommended green phase duration in seconds (15–120)"],
        ["Predicted_Flow",       "float","Predicted vehicle throughput (vehicles/hour)"],
        ["Predicted_Congestion", "str",  "Congestion level: FREE FLOW / LOW / MODERATE / HIGH / SEVERE"],
        ["Priority_Level",       "str",  "Traffic management priority: LOW / MEDIUM / HIGH / CRITICAL"],
        ["Alert_Level",          "str",  "System alert state: NORMAL / MODERATE / HIGH / CRITICAL"],
        ["Risk_Score",           "float","AI risk assessment score (0.0–1.0)"],
        ["Emergency_Response",   "str",  "Emergency vehicle routing recommendation"],
        ["Route_Recommendation", "str",  "AI-suggested alternate routing"],
        ["Estimated_Delay_Min",  "float","Predicted average vehicle delay in minutes"],
        ["AI_Explanation",       "str",  "Natural-language explanation of the AI decision"],
    ]
    story.append(styled_table(cols, [140, 55, 305], font_size=8))
    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 6 — SUMO NETWORK INTEGRATION
    # ═══════════════════════════════════════════════════════════════
    sec(6, "SUMO Network Integration")
    p("""Eclipse SUMO (Simulation of Urban MObility) provides the microscopic traffic
      physics engine. SUMO models individual vehicles as agents following car-following
      and lane-changing models on a road network described in XML format.""")

    sub("How TraCI Connects to SUMO")
    for step in [
        "<b>SUMO Process Launch</b> — SimulationService starts SUMO as a subprocess with the selected .sumocfg file and a TraCI port argument.",
        "<b>TraCI Connection</b> — The Python traci library connects over a local TCP socket to the running SUMO process.",
        "<b>Subscription Setup</b> — TraciController subscribes to vehicle variables (position, speed, angle, type) for efficient batch retrieval.",
        "<b>Step Execution</b> — Each call to traci.simulationStep() advances time by one SUMO step (typically 1 second).",
        "<b>State Retrieval</b> — After each step, subscribed vehicle data and traffic light states are read back over the TraCI socket.",
        "<b>Coordinate Transform</b> — SUMO uses local Cartesian coordinates. pyproj (or fallback linear approximation) converts them to WGS-84 lat/lon for the map.",
    ]:
        bullet(step)

    sub("Warmstart Mechanism")
    p("""Each junction network includes a warmstart XML file (<b>warmstart_&lt;junction&gt;.xml</b>).
      When loaded at simulation start, this pre-populates the SUMO network with vehicles
      already in motion, avoiding the cold-start delay where the network builds up from
      zero. This creates an immediately realistic traffic scenario for demonstration.""")

    sub("Vehicle Demand Injection")
    p("""TraciController's <b>_inject_continuous_traffic()</b> method dynamically adds
      vehicles to the simulation on each step using a diurnal demand curve. The curve
      varies insertion rate by time-of-day (high demand 7–9 AM and 5–7 PM peak hours,
      low demand overnight). The Chennai vehicle mix is used for type assignment:""")
    mix_rows = [
        ["Vehicle Type", "SUMO Type", "Proportion", "Visual Color"],
        ["Passenger Car", "passenger", "~45%", "Cyan (#00E5FF)"],
        ["Auto-Rickshaw", "auto",      "~25%", "Yellow (#FFC300)"],
        ["Motorcycle",    "motorcycle","~15%", "Violet (#A855F7)"],
        ["Bus",           "bus",       "~8%",  "Amber (#F59E0B)"],
        ["Truck",         "truck",     "~5%",  "Red (#EF4444)"],
        ["Emergency",     "emergency", "<1%",  "Bright Red (#FF1E1E)"],
    ]
    story.append(styled_table(mix_rows, [100, 90, 80, 230]))
    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 7 — TRAFFIC SIGNAL CONTROL LOGIC
    # ═══════════════════════════════════════════════════════════════
    sec(7, "Traffic Signal Control Logic")
    p("""Traffic light control is one of the most technically involved parts of the
      system. SUMO uses multi-phase programs defined in the network XML. The AI system
      interacts with these programs through the TraCI API to extend or shorten
      individual phase durations based on AI recommendations.""")

    sub("SUMO Phase Lifecycle")
    p("Each traffic light controller (TLS) cycles through a sequence of phases:")
    phase_rows = [
        ["Phase Type", "State Characters", "Duration", "Role"],
        ["Green Movement",  "G, g",       "15–120 s (AI-controlled)", "Vehicles move through the junction"],
        ["Yellow Clearance","y",           "3–5 s (fixed)",            "Warning — vehicles clear the junction"],
        ["Red Hold",        "r",           "2–4 s (fixed)",            "All-red safety buffer"],
        ["Green Left-Turn", "G (subset)","10–60 s (AI-controlled)",   "Protected left-turn phase"],
    ]
    story.append(styled_table(phase_rows, [100, 110, 130, 160]))
    story.append(sp())

    sub("AI Actuation Algorithm (Fixed)")
    p("""The original system had a bug where <b>setPhaseDuration()</b> was called on every
      simulation step, resetting the phase timer to 55 s every step — causing signals
      to never actually transition. The fixed algorithm uses phase-transition detection:""")

    for step in [
        "Track the last-known phase index per TLS in <b>self._last_tl_phase</b> dict.",
        "On each step, read the current phase index from SUMO via traci.trafficlight.getPhase().",
        "If phase index has NOT changed since last step — do nothing (let the timer run).",
        "If phase index HAS changed AND the new phase contains 'G' or 'g' characters — it is a green movement phase and eligible for AI timing.",
        "Call traci.trafficlight.setPhaseDuration(tl_id, clamped_time) ONCE to set the AI-recommended duration.",
        "If phase is yellow/red — do not interfere; clear the AI-override flag.",
        "Update _last_tl_phase[tl_id] to the new phase index.",
    ]:
        bullet(step)

    infobox(
        "This phase-transition detection ensures AI timing is applied exactly once per green phase "
        "entry. The natural SUMO phase timer then counts down without interference until the next "
        "phase transition triggers a new AI actuation. This correctly models adaptive signal control.",
        color=SUCCESS, label="FIX EXPLANATION", h=58
    )

    sub("Traffic Light State Characters")
    state_rows = [
        ["Char", "Meaning",         "Colour on Map"],
        ["G",    "Green (major)",   "Bright Green #22C55E"],
        ["g",    "Green (minor)",   "Bright Green #22C55E"],
        ["y",    "Yellow / Amber",  "Amber #F59E0B"],
        ["r",    "Red",             "Red #EF4444"],
        ["u",    "Unknown / Off",   "Grey #94A3B8"],
        ["o",    "Off / Blinking",  "Dark Grey #5A6478"],
    ]
    story.append(styled_table(state_rows, [40, 140, 320]))
    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 8 — DASHBOARD COMPONENTS
    # ═══════════════════════════════════════════════════════════════
    sec(8, "Dashboard Components")

    sub("Header (header.py)")
    p("""The top bar displays the application title <b>'AI Smart Traffic Management System'</b>
      with the subtitle <b>'Urban Traffic Authority Control Center'</b>. On the right side it shows
      the active city and junction names, the formatted simulation time (HH:MM:SS), and a
      colour-coded status pill (green=RUNNING, amber=PAUSED, grey=STOPPED).""")

    sub("Sidebar (sidebar.py)")
    p("""The left sidebar is the primary control interface. It allows the user to:""")
    for item in [
        "Select <b>City</b> (currently Chennai) and <b>Junction</b> (Gemini, Central, Kathipara, Saidapet)",
        "Set a <b>scenario date and time</b> — this drives the AI decision table time-of-day lookup",
        "Adjust <b>simulation speed</b> (1x–5x) — controls how many SUMO steps advance per poll tick",
        "Toggle <b>Rain Mode</b> — reduces vehicle insertion rate to simulate wet weather",
        "Press <b>Start / Stop / Reset</b> — lifecycle controls for the simulation session",
    ]:
        bullet(item)

    sub("KPI Cards (kpi_cards.py)")
    p("""Nine metric cards are rendered in a full-width 9-column row at the top of the
      main content area. Cards display: <b>Simulation Time, Vehicle Count, Average Speed
      (km/h), Maximum Speed, Minimum Speed, Moving Vehicles, Stopped Vehicles, Queue
      Length</b> (alias for stopped), and <b>AI Signal Time</b> (from the active decision row).""")

    sub("3D Map View (map_view.py)")
    p("The map is built from 6 PyDeck layers stacked in render order:")
    map_layers = [
        ["Layer", "Type", "What it Shows"],
        ["Vehicle bodies",    "PolygonLayer (extruded)", "Rotated 3D rectangles at vehicle positions, coloured by type, extruded by vehicle height (car=1.4m, bus=3.2m, truck=3.5m)"],
        ["Signal mast poles", "ColumnLayer",             "Vertical steel poles (radius 0.6m, height 6.5m) at each TLS head location"],
        ["LED signal heads",  "ScatterplotLayer",        "Coloured discs (R/Y/G) at mast-head altitude 5.8m, sized in pixels"],
        ["Glow halos",        "ScatterplotLayer",        "Transparent larger discs behind signal heads for LED luminance glow effect"],
        ["Approach bars",     "ScatterplotLayer",        "Ground-level (0.2m) approach/stop-bar indicators at junction entries"],
        ["Countdown HUD",     "TextLayer",               "Floating text at 8.5m altitude showing signal state label above each head"],
    ]
    story.append(styled_table(map_layers, [100, 130, 270], font_size=8))

    sub("Charts (charts.py)")
    p("""Five Plotly line charts are rendered below the map in a 2-column layout.
      Chart rebuilds are throttled to every 3rd polling step and downsampled to
      a maximum of 50 plot points to prevent browser main-thread lag. Charts track:
      Vehicle Count, Average Speed, Moving vs Stopped split (dual-line), Estimated
      AI Delay (minutes), and AI-Recommended Signal Time (seconds).""")

    sub("AI Panel (ai_panel.py)")
    p("""The right column shows the active AI recommendation as a glass-effect card.
      Fields rendered: Priority Level badge, Alert Level badge, Predicted Congestion
      badge, Predicted Flow value, Risk Score, Emergency Response status,
      Route Recommendation, and the full natural-language AI Explanation at the
      bottom. All values come directly from the matched CSV decision row.""")

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 9 — PERFORMANCE ARCHITECTURE
    # ═══════════════════════════════════════════════════════════════
    sec(9, "Performance Architecture")
    p("""Several performance optimisations are layered throughout the system to ensure
      a smooth, lag-free dashboard even when running at 4 FPS with a full SUMO
      simulation and 3D WebGL rendering in the browser.""")

    perf_rows = [
        ["Optimisation", "Where", "Effect"],
        ["@st.fragment polling",    "app.py",       "Only the live section reruns every 250 ms; sidebar and header render once per interaction"],
        ["st.cache_resource singleton", "api_client.py","Single SimulationService instance shared across all Streamlit sessions; no re-init per rerun"],
        ["Chart throttle (÷3)",     "charts.py",    "Plotly figure rebuilt only every 3rd step; reduces SVG DOM writes by 67%"],
        ["Point downsampling (50)", "charts.py",    "History trimmed to 50 pts before plotting; prevents line chart slowdown with long runs"],
        ["No SVG area fills",       "charts.py",    "Removed fill='tozeroy'; area fills are expensive SVG gradients — eliminated for performance"],
        ["Cached Plotly figures",   "charts.py",    "Chart objects stored in st.session_state; re-used unchanged on non-rebuild steps"],
        ["Polygon precompute",      "icons.py",     "sin/cos heading and lat/lon scaling factors computed once per vehicle, not per vertex"],
        ["Batch NumPy transform",   "traci_controller.py","All vehicle coordinate transforms vectorised as NumPy arrays instead of Python loops"],
        ["TraCI subscriptions",     "traci_controller.py","Subscribed vehicle variables retrieved with one TraCI call vs per-vehicle polling"],
        ["Phase-only TLS actuation","simulation_controller.py","AI setPhaseDuration called once per phase transition only, not every step"],
    ]
    story.append(styled_table(perf_rows, [140, 120, 240], font_size=8))
    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 10 — VEHICLE SIMULATION ENGINE
    # ═══════════════════════════════════════════════════════════════
    sec(10, "Vehicle Simulation Engine")
    p("""The vehicle simulation is handled entirely by SUMO using the Krauss car-following
      model and LC2013 lane-changing model. TraciController augments this with dynamic
      demand injection, emergency preemption, and incident simulation.""")

    sub("Diurnal Demand Curve")
    p("""Vehicle insertion rate varies by time-of-day to reflect real Chennai traffic patterns.
      The demand curve used by _inject_continuous_traffic():""")
    demand_rows = [
        ["Time Window",   "Traffic Level",   "Approx. Vehicles/Step"],
        ["00:00–05:00",   "Night (low)",     "0.5–1"],
        ["05:00–07:00",   "Early morning",   "1–3"],
        ["07:00–09:30",   "Morning peak",    "4–8"],
        ["09:30–11:30",   "Mid-morning",     "2–4"],
        ["11:30–14:00",   "Midday",          "3–5"],
        ["14:00–16:30",   "Afternoon",       "2–4"],
        ["16:30–19:30",   "Evening peak",    "5–9"],
        ["19:30–22:00",   "Evening",         "2–4"],
        ["22:00–00:00",   "Late night",      "0.5–1"],
    ]
    story.append(styled_table(demand_rows, [110, 120, 270]))

    sub("Emergency Vehicle Preemption")
    p("""When an emergency vehicle (type key contains 'emergency') is detected in the
      network, _process_emergency_preemption() identifies the nearest traffic light
      controller and forces its phase to the green direction of the emergency vehicle's
      approach lane. Normal phase programming resumes once the vehicle clears the
      intersection.""")

    sub("Rain Mode Effect")
    p("""When the user enables 'Rain Mode' in the sidebar, a rain_flag=1 is passed
      to step_simulation(). The TraciController uses this to reduce vehicle insertion
      multiplier by approximately 30%, simulating reduced road capacity in wet
      conditions. Vehicle max-speed parameters are also reduced to reflect wet-road
      following distances.""")

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════
    # SECTION 11 — KNOWN LIMITATIONS & ROADMAP
    # ═══════════════════════════════════════════════════════════════
    sec(11, "Known Limitations & Roadmap", color=WARNING)

    sub("Current Limitations", color=WARNING)
    limit_rows = [
        ["Limitation", "Detail"],
        ["CSV-based AI decisions",
         "The AI decision engine reads pre-generated ML outputs. It does not run a live ML model — decisions are static per time bucket."],
        ["Single-city support",
         "The simulation networks are hand-crafted for Chennai. Adding another city requires new SUMO network files."],
        ["No persistent storage",
         "All simulation history is in-memory (st.session_state). Stopping the browser resets the chart history."],
        ["SUMO process dependency",
         "The backend requires Eclipse SUMO to be installed on the server machine. Cloud deployment requires a SUMO-compatible container."],
        ["pyproj optional fallback",
         "If pyproj is not installed in the .venv, coordinate conversion falls back to a linear approximation which is less accurate at the edges of large networks."],
        ["TraCI single-thread",
         "The TraCI connection is not multi-threaded. Only one Streamlit session can run a simulation at a time."],
    ]
    story.append(styled_table(limit_rows, [150, 350], font_size=8))

    sub("Future Work / Roadmap", color=SUCCESS)
    for item in [
        "<b>Live ML Model Integration</b> — Replace CSV lookup with a live Gemini API call or TensorFlow Lite model inference for truly adaptive decisions.",
        "<b>Multi-Junction Coordination</b> — Green wave coordination across adjacent junctions for arterial progression.",
        "<b>Real CCTV Integration</b> — Computer vision pipeline (YOLO) to count vehicles from camera feeds and feed real counts into the SUMO simulation.",
        "<b>WebSocket Real-Time Push</b> — Replace Streamlit polling with WebSocket push for sub-100 ms map updates.",
        "<b>Cloud Deployment</b> — Docker + Kubernetes packaging with SUMO in a container for cloud-hosted multi-user access.",
        "<b>Multi-City Support</b> — Parameterise the network loader to support any SUMO network (Bangalore, Hyderabad, etc.).",
        "<b>Persistent Dashboard</b> — PostgreSQL backend for session history, incident logs, and long-term trend analysis.",
        "<b>Federated Learning</b> — Distribute ML model training across multiple junction sensors for privacy-preserving learning.",
    ]:
        bullet(item, color=SUCCESS)

    story.append(sp(2))
    story.append(ColorBar(color=CYAN, height=2))
    story.append(sp())
    story.append(Paragraph(
        "End of Document — AI Smart Traffic Management System Project Summary",
        ParagraphStyle("Footer", fontName="Helvetica", fontSize=8,
                       textColor=TEXT_MUTED, alignment=TA_CENTER)
    ))

    return story


# ─────────────────────────── MAIN ────────────────────────────────────

def main():
    print(f"[PDF] Building document → {OUT_PATH}")

    # Document template with custom header/footer on all pages except page 1
    doc = BaseDocTemplate(
        OUT_PATH,
        pagesize=A4,
        leftMargin=1.8*cm, rightMargin=1.8*cm,
        topMargin=2.0*cm,  bottomMargin=1.6*cm,
        title="AI Smart Traffic Management System — Project Summary",
        author="Traffic Authority Control Center",
        subject="Final Year Project Documentation",
        keywords="traffic, SUMO, AI, Streamlit, Chennai, simulation",
    )

    frame_cover = Frame(0, 0, PAGE_W, PAGE_H, id="cover")
    frame_body  = Frame(
        1.8*cm, 1.6*cm,
        PAGE_W - 3.6*cm, PAGE_H - 3.6*cm,
        id="body"
    )

    doc.addPageTemplates([
        PageTemplate(id="Cover", frames=[frame_cover], onPage=cover_page),
        PageTemplate(id="Body",  frames=[frame_body],  onPage=_header_footer),
    ])

    styles = build_styles()
    story  = [PageBreak()]   # Page 1 is the cover (drawn by cover_page callback)
    story += build_story(styles)

    doc.build(story)
    print(f"[PDF] Done! Saved to: {OUT_PATH}")
    size_kb = os.path.getsize(OUT_PATH) // 1024
    print(f"[PDF] File size: {size_kb} KB")


if __name__ == "__main__":
    main()
