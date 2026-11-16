import os
import sys
import fitz
import matplotlib
os.environ['MPLCONFIGDIR'] = os.environ.get('TEMP', '.')
import matplotlib.pyplot as plt
import matplotlib.patches as patches

# ----------------------------------------------------------------------
# 1. GENERATE HIGH-RESOLUTION ARCHITECTURE & CALLING DIAGRAMS
# ----------------------------------------------------------------------
def generate_diagrams():
    # Diagram 1: System Workflow Overview (Page 1)
    fig, ax = plt.subplots(figsize=(10.5, 3.8), dpi=250)
    ax.set_facecolor('#0f172a')
    fig.patch.set_facecolor('#0f172a')
    ax.axis('off')
    ax.set_xlim(0, 105)
    ax.set_ylim(0, 48)

    boxes = [
        (2, 26, 17, 18, '1. Data Ingestion', 'data/traffic_weather_full2020.csv\n• 5-min Sensor Counts\n• Rain, Temp, Wind, Humidity\n• Cyclical Time & Rush Flags', '#0284c7'),
        (23, 26, 17, 18, '2. LSTM Forecasting', 'notebooks/LSTM_train.ipynb\nmodels/lstm_model.keras\n• 24-step Lookback (120m)\n• Volume Trend Dynamics', '#8b5cf6'),
        (44, 26, 17, 18, '3. XGBoost Class.', 'notebooks/ZGBoost_Train.ipynb\nmodels/xgboost_congestion_model.pkl\n• Low / Med / High / Severe\n• Confidence Score (99%+)', '#ec4899'),
        (65, 26, 17, 18, '4. AI Decision Engine', 'notebooks/Engine.ipynb\noutputs/traffic_decision_output.csv\n• Dynamic Green Signal (40-90s)\n• Risk Score & Route Diversion', '#f97316'),
        (86, 26, 17, 18, '5. Microscopic Sim.', 'simulation/controller/traci_controller.py\n• Eclipse SUMO Execution\n• Signal Phase Actuation\n• Kinematics & Geo-Projection', '#10b981'),
        (12, 4, 82, 16, '6. Traffic Authority Command Center (dashboard/app.py & components/)',
         '8 Specialized Control Modules  *  Sub-second (150ms) Polling via @st.fragment  *  Real-time Geo-Projected 3D Vector Map\nLive Corridor Surveillance  *  Human-in-the-Loop Signal Overrides  *  Incident Dispatch & Scenario Workbench', '#3b82f6'),
    ]

    for (x, y, w, h, title, sub, color) in boxes:
        rect = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.8,rounding_size=1.2",
            facecolor='#1e293b', edgecolor=color, linewidth=2.0
        )
        ax.add_patch(rect)
        ax.text(x + w/2, y + h - 3.4, title, color='#f8fafc', fontsize=8.6, fontweight='bold', ha='center', va='center')
        ax.text(x + w/2, y + (h - 3.4)/2, sub, color='#94a3b8', fontsize=6.8, ha='center', va='center', linespacing=1.3)

    arrow_props = dict(arrowstyle="->,head_width=0.42,head_length=0.65", color='#38bdf8', lw=1.8)
    ax.annotate('', xy=(22.5, 35), xytext=(19.5, 35), arrowprops=arrow_props)
    ax.annotate('', xy=(43.5, 35), xytext=(40.5, 35), arrowprops=arrow_props)
    ax.annotate('', xy=(64.5, 35), xytext=(61.5, 35), arrowprops=arrow_props)
    ax.annotate('', xy=(85.5, 35), xytext=(82.5, 35), arrowprops=arrow_props)

    down_arrow = dict(arrowstyle="->,head_width=0.42,head_length=0.65", color='#fbbf24', lw=1.8, linestyle='--')
    ax.annotate('', xy=(73.5, 20.5), xytext=(73.5, 25.5), arrowprops=down_arrow)
    ax.annotate('', xy=(94.5, 20.5), xytext=(94.5, 25.5), arrowprops=down_arrow)
    ax.annotate('', xy=(20, 25.5), xytext=(20, 20.5), arrowprops=dict(arrowstyle="->,head_width=0.4,head_length=0.6", color='#38bdf8', lw=1.5))

    ax.text(74.5, 23, 'Signal Actuation', color='#fbbf24', fontsize=7, fontweight='bold')
    ax.text(95.5, 23, 'Kinematics', color='#fbbf24', fontsize=7, fontweight='bold')

    plt.tight_layout(pad=0.4)
    plt.savefig('arch_diag.png', dpi=250, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close(fig)

    # Diagram 2: Inter-File Calling Graph (Page 7)
    fig2, ax2 = plt.subplots(figsize=(10.5, 3.8), dpi=250)
    ax2.set_facecolor('#0f172a')
    fig2.patch.set_facecolor('#0f172a')
    ax2.axis('off')
    ax2.set_xlim(0, 110)
    ax2.set_ylim(0, 50)

    f_boxes = [
        (2, 28, 20, 18, 'Frontend Root', 'dashboard/app.py\n• @st.fragment (150ms)\n• Session initialization\n• Component layout', '#0284c7'),
        (26, 28, 20, 18, 'Client Facade', 'dashboard/utils/\napi_client.py\n• Service singleton cache\n• Decoupled backend calls\n• Clean reset & stop', '#3b82f6'),
        (50, 28, 20, 18, 'Service Orchestrator', 'simulation/services/\nsimulation_service.py\n• Thread-safe lock\n• Lifecycle coordinator\n• Controller instantiation', '#8b5cf6'),
        (74, 28, 20, 18, 'Simulation Controller', 'simulation/controller/\nsimulation_controller.py\n• Applies AI decision\n• Steps TraCI\n• Attaches metrics', '#ec4899'),
        (96, 28, 12, 18, 'TraCI / SUMO', 'traci_controller.py\n+ Eclipse SUMO\n• Socket bridge\n• Signal actuation\n• Kinematics', '#10b981'),

        (2, 4, 30, 17, 'Dashboard Presentation Layer', 'dashboard/components/\n• kpi_cards.py (9 metrics) • map_view.py (PyDeck 3D)\n• ai_panel.py (Decisions) • charts.py (Plotly)', '#0ea5e9'),
        (36, 4, 30, 17, 'State & Geometry Engine', 'dashboard/utils/\n• session_state.py (schema & history)\n• icons.py (vector vehicle polygons)\n• formatting.py (NaN-safe getters)', '#f59e0b'),
        (70, 4, 38, 17, 'Metrics & Decision Sources', '• simulation/metrics/metrics.py (Kinematics)\n• outputs/traffic_decision_output.csv (AI Rules)\n• networks/chennai/<junc>/ (OSM .net.xml / .sumocfg)', '#f43f5e'),
    ]

    for (x, y, w, h, title, sub, color) in f_boxes:
        rect = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.8,rounding_size=1.2",
            facecolor='#1e293b', edgecolor=color, linewidth=2.0
        )
        ax2.add_patch(rect)
        ax2.text(x + w/2, y + h - 3.4, title, color='#f8fafc', fontsize=8.6, fontweight='bold', ha='center', va='center')
        ax2.text(x + w/2, y + (h - 3.4)/2, sub, color='#94a3b8', fontsize=6.8, ha='center', va='center', linespacing=1.3)

    ax2.annotate('', xy=(25.5, 37), xytext=(22.5, 37), arrowprops=arrow_props)
    ax2.annotate('', xy=(49.5, 37), xytext=(46.5, 37), arrowprops=arrow_props)
    ax2.annotate('', xy=(73.5, 37), xytext=(70.5, 37), arrowprops=arrow_props)
    ax2.annotate('', xy=(95.5, 37), xytext=(94.5, 37), arrowprops=arrow_props)

    ax2.annotate('', xy=(12, 22), xytext=(12, 27.5), arrowprops=down_arrow)
    ax2.annotate('', xy=(51, 22), xytext=(51, 27.5), arrowprops=down_arrow)
    ax2.annotate('', xy=(88, 22), xytext=(88, 27.5), arrowprops=down_arrow)

    ax2.text(14, 25, 'State Render', color='#fbbf24', fontsize=7, fontweight='bold')
    ax2.text(53, 25, 'History Push', color='#fbbf24', fontsize=7, fontweight='bold')
    ax2.text(90, 25, 'Kinematic Feed', color='#fbbf24', fontsize=7, fontweight='bold')

    plt.tight_layout(pad=0.4)
    plt.savefig('file_flow_diag.png', dpi=250, facecolor=fig2.get_facecolor(), edgecolor='none')
    plt.close(fig2)
    print("Diagrams generated successfully.")

# ----------------------------------------------------------------------
# 2. COMPOSE HTML CONTENT (7 PRECISELY CALIBRATED A4 PAGES)
# ----------------------------------------------------------------------
def build_html_content():
    return r"""
<style>
@page { size: a4 portrait; margin: 28pt 26pt 28pt 26pt; }
body {
    font-family: sans-serif;
    font-size: 7.8pt;
    line-height: 1.28;
    color: #1e293b;
}

/* Headings */
h1 {
    font-size: 14.5pt;
    font-weight: 800;
    color: #0f172a;
    margin: 0 0 2pt 0;
    line-height: 1.15;
}
.subtitle {
    font-size: 8.5pt;
    font-weight: 600;
    color: #0284c7;
    margin-bottom: 4pt;
}
h2 {
    font-size: 9.8pt;
    font-weight: 700;
    color: #1e3a8a;
    border-bottom: 1.2pt solid #cbd5e1;
    padding-bottom: 1.5pt;
    margin: 4.5pt 0 2.5pt 0;
}
h3 {
    font-size: 8.3pt;
    font-weight: 700;
    color: #0369a1;
    margin: 3.5pt 0 1.5pt 0;
}

p {
    margin: 0 0 3pt 0;
    text-align: justify;
}
ul, ol {
    margin: 0 0 3pt 10pt;
    padding: 0;
}
li {
    margin-bottom: 1.2pt;
}

/* Callouts */
.callout {
    background-color: #f1f5f9;
    border-left: 2.8pt solid #0284c7;
    padding: 3pt 5.5pt;
    margin: 3pt 0;
    border-radius: 2pt;
}
.callout-dark {
    background-color: #0f172a;
    color: #f8fafc;
    border-left: 2.8pt solid #38bdf8;
    padding: 3.5pt 5.5pt;
    margin: 3pt 0;
    border-radius: 2pt;
}

/* Tables */
table {
    width: 100%;
    border-collapse: collapse;
    margin: 2pt 0 4pt 0;
    font-size: 6.9pt;
}
th {
    background-color: #0f172a;
    color: #f8fafc;
    font-weight: 700;
    padding: 2.2pt 3.2pt;
    text-align: left;
    border: 0.8pt solid #0f172a;
}
td {
    padding: 1.8pt 3.2pt;
    border: 0.8pt solid #cbd5e1;
    vertical-align: top;
}
tr:nth-child(even) td {
    background-color: #f8fafc;
}

/* Badges */
.badge {
    display: inline-block;
    padding: 0.8pt 3pt;
    border-radius: 2pt;
    font-size: 6.4pt;
    font-weight: 700;
}
.badge-blue { background-color: #e0f2fe; color: #0369a1; }
.badge-purple { background-color: #f3e8ff; color: #7e22ce; }
.badge-green { background-color: #dcfce7; color: #15803d; }
.badge-amber { background-color: #fef3c7; color: #b45309; }
.badge-red { background-color: #fee2e2; color: #b91c1c; }

.meta-table td {
    border: none;
    padding: 0.8pt 2.2pt;
    font-size: 7.0pt;
    background-color: transparent !important;
}

.page-break {
    page-break-before: always;
}
</style>

<!-- ============================================================== -->
<!-- PAGE 1: TITLE, METADATA, ABSTRACT & HIGH-LEVEL WORKFLOW DIAGRAM-->
<!-- ============================================================== -->
<h1>AI Smart Traffic Management System</h1>
<div class="subtitle">Complete Application Workflow & Codebase Architecture Guide</div>

<table class="meta-table">
<tr>
  <td style="width: 25%;"><b>Project Title:</b></td>
  <td style="width: 25%;">Urban Traffic Authority Digital Twin</td>
  <td style="width: 25%;"><b>Document Scope:</b></td>
  <td style="width: 25%;"><span class="badge badge-green">Complete Application Workflow & File Guide</span></td>
</tr>
<tr>
  <td><b>Target Corridors:</b></td>
  <td>Chennai Metropolitan Intersections</td>
  <td><b>Core Domain:</b></td>
  <td>Intelligent Transportation Systems (ITS)</td>
</tr>
<tr>
  <td><b>AI Frameworks:</b></td>
  <td>LSTM / GRU + XGBoost + Rule Engine</td>
  <td><b>Simulation Engine:</b></td>
  <td>Eclipse SUMO 1.27 + TraCI Socket Control</td>
</tr>
<tr>
  <td><b>Frontend Platform:</b></td>
  <td>Streamlit 1.59 + PyDeck 3D + Plotly</td>
  <td><b>Polling Loop:</b></td>
  <td>150ms High-Frequency Real-Time</td>
</tr>
</table>

<div class="callout">
<b>System Workflow Abstract:</b>
The <b>AI Smart Traffic Management System</b> operates as an enterprise-grade closed-loop digital twin that unifies offline deep learning intelligence with real-time microscopic traffic simulation and operations surveillance. The platform ingests multi-variate sensor and meteorological feeds, executes stacked <b>LSTM recurrent sequence forecasting</b> for upcoming traffic volumes, evaluates multi-class congestion states via <b>XGBoost</b>, applies an expert <b>Heuristic Decision Engine</b> for dynamic green signal timing (40s-90s) and route diversion advisory, and directly actuates junction controllers in <b>Eclipse SUMO</b> via the <b>TraCI Python socket bridge</b>. The operations command center renders live vehicle kinematics at 150ms intervals using <b>Streamlit sub-second fragments</b>, hardware-accelerated <b>PyDeck 3D vector polygons</b>, and rolling <b>Plotly telemetry charts</b>.
</div>

<div class="callout-dark">
<b>Document Architecture Roadmap:</b><br/>
• <b>Section 1:</b> The 5 Operational Phases (Detailed end-to-end workflow walkthrough from raw data to live actuation).<br/>
• <b>Section 2:</b> Complete Codebase Structure & File Responsibilities (Part 1: Backend/Data; Part 2: Frontend/Utils).<br/>
• <b>Section 3:</b> Simulation Backend Files & Working Mechanics (TraCI sockets, controller logic, and kinematics engine).<br/>
• <b>Section 4:</b> Dashboard Frontend Architecture & Utility Façades (App orchestration, decoupled client, state schema).<br/>
• <b>Section 5:</b> Presentation Components & Inter-File Calling Graph (Visual component architecture).<br/>
• <b>Section 6:</b> The 8 Dedicated Operational Pages (Command Center, Live Map, AI Prediction Center, Lab).<br/>
• <b>Section 7:</b> Runtime Execution Traces, Payload Contracts & Turnkey Run Guide.
</div>

<!-- Architecture Diagram (arch_diag.png) rendered below on Page 1 -->

<!-- ============================================================== -->
<!-- PAGE 2: SECTION 1 - THE 5 OPERATIONAL PHASES                   -->
<!-- ============================================================== -->
<div class="page-break"></div>

<h2>1. The 5 Operational Phases of the System</h2>
<p>
The application lifecycle spans 5 distinct operational phases connecting raw historical sensor observations to sub-second live control:
</p>

<h3>Phase 1: Multi-Modal Data Ingestion & Offline Deep Learning Training</h3>
<ul>
  <li><b>Granular Sensor Feeds:</b> Continuous 5-minute vehicle counts and speeds are gathered from historical induction loops and radar sensors (<code>data/traffic_weather_full2020.csv</code>).</li>
  <li><b>Meteorological Context:</b> Concurrently ingests atmospheric conditions: precipitation, rain flags, wind speed, barometric pressure, relative humidity, temperature, and dew point.</li>
  <li><b>Feature Engineering:</b> Computes hour of day, day of week, weekend flags, public holiday indicators, and morning/evening rush hour windows.</li>
  <li><b>Temporal Sequence Construction:</b> Normalizes features using <code>MinMaxScaler</code> and generates rolling lookback tensors of shape <code>(N, 24, num_features)</code> representing 120 minutes of history.</li>
  <li><b>Recurrent Training:</b> Stacked LSTM (and GRU) neural networks train with the Adam optimizer on MSE loss, minimizing Root Mean Squared Error (RMSE) on future traffic flow prediction.</li>
</ul>

<h3>Phase 2: Congestion Classification & Decision Heuristic Synthesis</h3>
<ul>
  <li><b>Multi-Class Inference:</b> Gradient-boosted decision trees (XGBoost) map predicted flow volumes, speeds, and environmental stressors into 4 distinct operational congestion regimes: <i>Low, Medium, High, Severe</i>, with calibrated confidence scores exceeding 99%.</li>
  <li><b>Dynamic Signal Timing Formulation:</b> Evaluates base cycle requirements (40s base green) and applies cumulative surcharges for congestion severity (+10s, +20s, +30s), rush hours (+5s), rain events (+5s), and increasing volume trends (+5s), spanning dynamically from 40s to 90s.</li>
  <li><b>Operational Envelope:</b> Computes traveler delay projections (2 to 15+ minutes), alternate corridor diversion advisories, composite risk indices (0–100), emergency dispatch levels, and explainable AI (XAI) transparent rationale strings. Output records are serialized to <code>outputs/traffic_decision_output.csv</code>.</li>
</ul>

<h3>Phase 3: Network Discovery & Simulation Initialization</h3>
<ul>
  <li><b>Filesystem Scanning:</b> The Streamlit sidebar scans <code>simulation/networks/</code> at runtime, automatically discovering configured metropolitan areas (Chennai) and junctions (Gemini, Central, Kathipara, Saidapet).</li>
  <li><b>Singleton Construction:</b> The UI calls <code>api_client.initialize_simulation()</code>, which instantiates the thread-safe <code>SimulationService</code>, initializes the controller, and reads the SUMO configuration (<code>simulation.sumocfg</code>).</li>
  <li><b>SUMO Subprocess Spawning:</b> The <code>TraciController</code> locates the local SUMO binary and executes it in headless socket server mode, binding TraCI communication channels.</li>
</ul>

<h3>Phase 4: High-Frequency Closed-Loop Execution (150ms Loop)</h3>
<ul>
  <li><b>Sub-Second Stepping:</b> Streamlit's <code>@st.fragment(run_every="150ms")</code> continuously calls <code>api_client.step_simulation()</code>.</li>
  <li><b>Dynamic Actuation:</b> At each step, the controller fetches the AI recommendation for the current time step and commands TraCI to adjust the green phase duration of the target traffic light.</li>
  <li><b>Physics Simulation & Kinematics:</b> SUMO steps vehicle movements forward by 1 second. TraCI retrieves all active vehicle positions (converted to WGS84 GPS latitude/longitude), velocities, angles, and traffic light head states.</li>
  <li><b>Metric Calculation & Telemetry Streaming:</b> The Metrics Engine calculates network velocity, stopped vehicles (queue length proxy), and waiting times. Telemetry is streamed to the dashboard to update KPI cards, 3D vector maps, and rolling charts.</li>
</ul>

<h3>Phase 5: Multi-Corridor Operations & Human-in-the-Loop Supervision</h3>
<ul>
  <li><b>Specialized Operational Suites:</b> Operators navigate across 8 specialized control pages for surveillance, AI prediction analysis, incident triage, signal optimization, and scenario testing.</li>
  <li><b>Manual Override Guardrails:</b> Human operators can manually override signal phase durations with strict safety constraints (min 15s green, max 90s green, guaranteed 4s amber).</li>
</ul>

<!-- ============================================================== -->
<!-- PAGE 3: CODEBASE CATALOG (PART 1: BACKEND, DATA, MODELS)       -->
<!-- ============================================================== -->
<div class="page-break"></div>

<h2>2. Complete Codebase Structure & File Responsibilities (Part 1: Backend, Data & Models)</h2>
<p>
Catalog of all data, training notebooks, serialized machine learning models, and simulation backend modules.
</p>

<table>
<tr>
  <th style="width: 25%;">File Path</th>
  <th style="width: 35%;">Functional Responsibility</th>
  <th style="width: 20%;">Inputs / Callers</th>
  <th style="width: 20%;">Outputs / Callees</th>
</tr>
<tr>
  <td><code>data/traffic_weather_full2020.csv</code></td>
  <td>Primary raw historical time-series dataset containing 5-minute vehicle counts, speeds, and meteorological conditions.</td>
  <td>Traffic sensor network, Weather stations</td>
  <td>Consumed by training notebooks</td>
</tr>
<tr>
  <td><code>notebooks/LSTM_train.ipynb</code></td>
  <td>Data cleaning, MinMax scaling, 24-step sequence generation, stacked LSTM neural network training, and RMSE evaluation.</td>
  <td><code>traffic_weather_full2020.csv</code></td>
  <td><code>models/lstm_model.keras</code>, <code>traffic_prediction_output.csv</code></td>
</tr>
<tr>
  <td><code>notebooks/GRU_Train.ipynb</code></td>
  <td>Alternative recurrent neural network training utilizing Gated Recurrent Units (GRU) for comparative benchmarking.</td>
  <td><code>traffic_weather_full2020.csv</code></td>
  <td>Comparative validation metrics</td>
</tr>
<tr>
  <td><code>notebooks/ZGBoost_Train.ipynb</code></td>
  <td>Trains multi-class XGBoost classifier on predicted flow, speed, and weather features to classify congestion severity tiers.</td>
  <td><code>traffic_prediction_output.csv</code></td>
  <td><code>models/xgboost_congestion_model.pkl</code>, <code>traffic_classification_output.csv</code></td>
</tr>
<tr>
  <td><code>notebooks/Engine.ipynb</code></td>
  <td>Core domain heuristic decision engine evaluating signal allocations, delay estimates, risk scores, emergency tiers, and XAI.</td>
  <td><code>traffic_classification_output.csv</code></td>
  <td><code>outputs/traffic_decision_output.csv</code></td>
</tr>
<tr>
  <td><code>models/lstm_model.keras</code></td>
  <td>Serialized TensorFlow/Keras neural network weights for 15-minute multi-step flow prediction.</td>
  <td><code>LSTM_train.ipynb</code></td>
  <td>Inference & AI Prediction Center</td>
</tr>
<tr>
  <td><code>models/xgboost_congestion_model.pkl</code></td>
  <td>Serialized XGBoost decision tree classifier for 4-tier congestion state categorization.</td>
  <td><code>ZGBoost_Train.ipynb</code></td>
  <td>Inference & classification pipeline</td>
</tr>
<tr>
  <td><code>outputs/traffic_decision_output.csv</code></td>
  <td>Consolidated decision repository consumed directly by the live simulation controller.</td>
  <td><code>Engine.ipynb</code></td>
  <td><code>simulation_controller.py</code></td>
</tr>
<tr>
  <td><code>outputs/predictions.csv</code></td>
  <td>Validation benchmark table comparing ground truth vehicle counts against model predictions.</td>
  <td><code>LSTM_train.ipynb</code></td>
  <td>Error distribution metrics</td>
</tr>
<tr>
  <td><code>simulation/services/simulation_service.py</code></td>
  <td>Top-level backend service coordinator managing thread-safe initialization, stepping, and stopping.</td>
  <td>Called by <code>api_client.py</code></td>
  <td>Instantiates <code>SimulationController</code></td>
</tr>
<tr>
  <td><code>simulation/controller/simulation_controller.py</code></td>
  <td>Intermediary controller that applies AI decisions to TraCI traffic lights, steps SUMO, and attaches KPIs.</td>
  <td>Called by <code>SimulationService</code></td>
  <td>Calls <code>TraciController</code>, <code>MetricsEngine</code></td>
</tr>
<tr>
  <td><code>simulation/controller/traci_controller.py</code></td>
  <td>Low-level SUMO socket wrapper managing subprocess launch, signal timing actuation, and kinematics query.</td>
  <td>Called by <code>SimulationController</code></td>
  <td>Interacts directly with SUMO via TraCI</td>
</tr>
<tr>
  <td><code>simulation/metrics/metrics.py</code></td>
  <td>Kinematic metrics engine aggregating network velocity, stopped vehicles (queue proxy), and waiting times.</td>
  <td>Called by <code>SimulationController</code></td>
  <td>Emits KPI dictionary</td>
</tr>
<tr>
  <td><code>simulation/common/response.py</code></td>
  <td>Standardized dictionary response schemas (<code>success_response</code>, <code>error_response</code>).</td>
  <td>Simulation backend modules</td>
  <td>Standardized JSON/dict payloads</td>
</tr>
<tr>
  <td><code>simulation/networks/chennai/central/</code></td>
  <td>Chennai Central intermodal rail/road network configuration, road topology (<code>.net.xml</code>), and routes (<code>.rou.xml</code>).</td>
  <td>OpenStreetMap, Netconvert</td>
  <td>Loaded by <code>TraciController</code></td>
</tr>
<tr>
  <td><code>simulation/networks/chennai/gemini/</code></td>
  <td>Chennai Gemini Flyover cloverleaf arterial road network, traffic light programs, and vehicle demand profiles.</td>
  <td>OpenStreetMap, Netconvert</td>
  <td>Loaded by <code>TraciController</code></td>
</tr>
<tr>
  <td><code>simulation/networks/chennai/kathipara/</code></td>
  <td>Kathipara grade-separator cloverleaf junction geometry, multi-lane merging edges, and traffic light clusters.</td>
  <td>OpenStreetMap, Netconvert</td>
  <td>Loaded by <code>TraciController</code></td>
</tr>
<tr>
  <td><code>simulation/networks/chennai/saidapet/</code></td>
  <td>Saidapet arterial bridge and corridor road network with high-density bus transit flows.</td>
  <td>OpenStreetMap, Netconvert</td>
  <td>Loaded by <code>TraciController</code></td>
</tr>
<tr>
  <td><code>check_network_geo.py</code></td>
  <td>Diagnostics script verifying that SUMO networks contain valid UTM/WGS84 projection parameters.</td>
  <td>Command line execution</td>
  <td>Geo-projection validation logs</td>
</tr>
<tr>
  <td><code>clean_network.py</code></td>
  <td>Regex-based XML network sanitizer removing unsupported vehicle classes (e.g. cable_car, drone) from network files.</td>
  <td>Command line execution</td>
  <td>Sanitized <code>network.net.xml</code></td>
</tr>
</table>

<!-- ============================================================== -->
<!-- PAGE 4: CODEBASE CATALOG (PART 2: FRONTEND & UTILITIES)        -->
<!-- ============================================================== -->
<div class="page-break"></div>

<h2>2. Complete Codebase Structure & File Responsibilities (Part 2: Frontend & Utilities)</h2>
<p>
Catalog of all frontend orchestration files, configuration modules, styling scripts, and utility façades.
</p>

<table>
<tr>
  <th style="width: 25%;">File Path</th>
  <th style="width: 35%;">Functional Responsibility</th>
  <th style="width: 20%;">Inputs / Callers</th>
  <th style="width: 20%;">Outputs / Callees</th>
</tr>
<tr>
  <td><code>dashboard/app.py</code></td>
  <td>Main Streamlit application entry point; renders global layout and coordinates the 150ms live fragment loop.</td>
  <td>Streamlit CLI (<code>streamlit run</code>)</td>
  <td>Renders sidebar, header, live components</td>
</tr>
<tr>
  <td><code>dashboard/config.py</code></td>
  <td>Central configuration defining poll intervals, file paths, colors, simulation limits, and default junctions.</td>
  <td>Imported across dashboard</td>
  <td>Constant definitions</td>
</tr>
<tr>
  <td><code>dashboard/styles/theme.py</code></td>
  <td>Injects custom dark-glassmorphism CSS stylesheet, card designs, badges, and layout resets.</td>
  <td>Called by <code>app.py</code></td>
  <td>Browser CSS runtime</td>
</tr>
<tr>
  <td><code>dashboard/utils/api_client.py</code></td>
  <td>Strict decoupled facade isolating frontend from backend; caches service instance via <code>@st.cache_resource</code>.</td>
  <td>Called by UI components & pages</td>
  <td>Calls <code>SimulationService</code></td>
</tr>
<tr>
  <td><code>dashboard/utils/session_state.py</code></td>
  <td>Centralized <code>st.session_state</code> manager handling default schemas, rolling chart history, and operator audit logs.</td>
  <td>Imported across UI</td>
  <td>State mutations & rolling buffers</td>
</tr>
<tr>
  <td><code>dashboard/utils/formatting.py</code></td>
  <td>NaN-resilient dictionary getters, numeric rounding, timestamp formatters, and status pill HTML generators.</td>
  <td>Imported across UI</td>
  <td>Sanitized UI strings</td>
</tr>
<tr>
  <td><code>dashboard/utils/icons.py</code></td>
  <td>Computes rotated 2D polygon vertices for vehicle types to prevent PyDeck base64 URI crashes.</td>
  <td>Called by <code>map_view.py</code></td>
  <td>Geo-polygon vertex coordinates</td>
</tr>
<tr>
  <td><code>dashboard/components/header.py</code></td>
  <td>Renders top navigation bar, active junction, simulation clock, and system operational health badges.</td>
  <td>Called by <code>app.py</code> & pages</td>
  <td>HTML Header component</td>
</tr>
<tr>
  <td><code>dashboard/components/sidebar.py</code></td>
  <td>Dynamically discovers cities/junctions, scenario date/time pickers, and simulation Start/Pause/Stop/Reset controls.</td>
  <td>Called by <code>app.py</code></td>
  <td>Sidebar controls & state mutations</td>
</tr>
<tr>
  <td><code>dashboard/components/kpi_cards.py</code></td>
  <td>Renders the 9 live metric cards: Vehicle Count, Speed, Congestion, Signal Time, Delay, Priority, Queue, Moving.</td>
  <td>Called by <code>app.py</code> & pages</td>
  <td>HTML KPI Cards</td>
</tr>
<tr>
  <td><code>dashboard/components/map_view.py</code></td>
  <td>PyDeck 3D WebGL vehicle map rendering rotated polygons, speed color gradients, and live signal state strip.</td>
  <td>Called by <code>app.py</code> & Live Map</td>
  <td>PyDeck 3D Map widget</td>
</tr>
<tr>
  <td><code>dashboard/components/ai_panel.py</code></td>
  <td>Renders real-time AI recommendations: Priority Level, Alert Level, Risk Score, Emergency Action, and XAI rationale.</td>
  <td>Called by <code>app.py</code> & Live Map</td>
  <td>HTML Glassmorphism Panel</td>
</tr>
<tr>
  <td><code>dashboard/components/charts.py</code></td>
  <td>Renders 5 live rolling Plotly line charts displaying temporal trends for speed, vehicle volume, delay, and queue.</td>
  <td>Called by <code>app.py</code> & pages</td>
  <td>Plotly chart widgets</td>
</tr>
<tr>
  <td><code>dashboard/pages/command_center.py</code></td>
  <td>Operational Page 1: Multi-corridor surveillance overview, active alerts, congestion distribution, operator audit log.</td>
  <td>Streamlit multi-page router</td>
  <td>Executive operational view</td>
</tr>
<tr>
  <td><code>dashboard/pages/live_traffic_map.py</code></td>
  <td>Operational Page 2: Dedicated full-screen 3D PyDeck vehicle simulation with inline playback controls.</td>
  <td>Streamlit multi-page router</td>
  <td>Microscopic map view</td>
</tr>
<tr>
  <td><code>dashboard/pages/ai_prediction_center.py</code></td>
  <td>Operational Page 3: Deep dive into LSTM actual vs. predicted curves, XGBoost confidence scores, and weather context.</td>
  <td>Streamlit multi-page router</td>
  <td>AI Intelligence analysis</td>
</tr>
<tr>
  <td><code>dashboard/pages/signal_optimization.py</code></td>
  <td>Operational Page 4: Dynamic signal phase timing timeline, AI vs. manual override controls, safety constraint check.</td>
  <td>Streamlit multi-page router</td>
  <td>Signal engineering view</td>
</tr>
<tr>
  <td><code>dashboard/pages/alerts_and_incidents.py</code></td>
  <td>Operational Page 5: Incident dispatching, alert lifecycle tracking (New -> Acknowledged -> Resolved), triage logs.</td>
  <td>Streamlit multi-page router</td>
  <td>Emergency dispatch view</td>
</tr>
<tr>
  <td><code>dashboard/pages/simulation_lab.py</code></td>
  <td>Operational Page 6: Scenario evaluation workbench comparing Fixed-Time Baseline vs. AI Adaptive Control.</td>
  <td>Streamlit multi-page router</td>
  <td>Scenario experiment view</td>
</tr>
<tr>
  <td><code>dashboard/pages/analytics_and_reports.py</code></td>
  <td>Operational Page 7: Historical delay histograms, corridor throughput heatmaps, speed compliance, verified CSV export.</td>
  <td>Streamlit multi-page router</td>
  <td>Historical analytics view</td>
</tr>
<tr>
  <td><code>dashboard/pages/administration_and_system_health.py</code></td>
  <td>Operational Page 8: TraCI connection heartbeat, simulator CPU/RAM diagnostics, ML artifact verification.</td>
  <td>Streamlit multi-page router</td>
  <td>DevOps administration view</td>
</tr>
</table>

<!-- ============================================================== -->
<!-- PAGE 5: SIMULATION BACKEND FILES & IN-DEPTH MECHANICS         -->
<!-- ============================================================== -->
<div class="page-break"></div>

<h2>3. Simulation Backend Files & Working Mechanics</h2>
<p>
The backend architecture is built on the principle of strict separation of concerns, ensuring thread safety and preventing UI crashes from interfering with the microscopic physics engine.
</p>

<h3>A. simulation/services/simulation_service.py</h3>
<p>
<b>Role:</b> The top-level singleton service orchestrator that owns the simulation lifecycle.
</p>
<ul>
  <li><b>Thread Safety (<code>self._step_lock = threading.Lock()</code>):</b> All operations (<code>initialize</code>, <code>start</code>, <code>run_step</code>, <code>stop</code>) acquire an internal mutex lock. This guarantees that high-frequency asynchronous requests from Streamlit never cause concurrent read/write race conditions inside TraCI sockets.</li>
  <li><b><code>initialize(city, junction)</code>:</b> Halts any currently active SUMO instance, resolves absolute paths to the selected junction's <code>simulation.sumocfg</code> and <code>outputs/traffic_decision_output.csv</code>, and instantiates a fresh <code>SimulationController</code>.</li>
  <li><b><code>run_step()</code>:</b> Invokes the controller to advance one physical simulation step. If an unexpected socket error or simulator crash occurs, it safely intercepts the exception, marks the service as stopped, and returns a formatted <code>error_response(message)</code>.</li>
</ul>

<h3>B. simulation/controller/simulation_controller.py</h3>
<p>
<b>Role:</b> The operational brain connecting offline AI decisions with online TraCI actuation.
</p>
<ul>
  <li><b><code>load_decision_file(decision_csv)</code>:</b> Loads the consolidated AI decision table into a pandas DataFrame.</li>
  <li><b><code>apply_ai_decision()</code>:</b> Reads the decision row matching <code>self.current_step</code>. Retrieves all traffic light IDs across the junction via <code>traci.get_traffic_light_ids()</code>. For the primary traffic light, it extracts <code>decision["Recommended_Signal_Time"]</code> and commands the TraCI controller to update the green phase duration.</li>
  <li><b><code>run_step()</code>:</b> Executes the 4-step sequence:
    1. <code>self.apply_ai_decision()</code> (applies AI signal timing).<br/>
    2. <code>self.traci.step()</code> (advances vehicular physics by 1 second).<br/>
    3. <code>simulation_state = self.traci.get_simulation_state()</code> (queries live vehicle positions, speeds, angles, traffic light states).<br/>
    4. Attaches <code>simulation_state["decision"] = self.get_current_decision(...)</code> and <code>simulation_state["metrics"] = self.metrics_engine.calculate_metrics(simulation_state)</code>.<br/>
    5. Increments <code>self.current_step</code> and returns the composite state.
  </li>
</ul>

<h3>C. simulation/controller/traci_controller.py</h3>
<p>
<b>Role:</b> Low-level driver encapsulating Eclipse SUMO binaries and the TraCI socket library.
</p>
<ul>
  <li><b>Binary Auto-Discovery (<code>find_sumo_binary()</code>):</b> Dynamically resolves the SUMO executable across Windows and Linux platforms checking <code>SUMO_BINARY</code>, <code>SUMO_HOME/bin/sumo.exe</code>, and system <code>PATH</code>.</li>
  <li><b>Subprocess Initialization (<code>start()</code>):</b> Executes <code>traci.start([binary, "-c", config_path, "--start", "--quit-on-end", "--no-warnings"])</code>. Sets up TraCI subscriptions for vehicle speed, position, angle, and type.</li>
  <li><b>Geodetic Reprojection (<code>convert_to_geo()</code>):</b> SUMO computes kinematics in a 2D Cartesian plane (meters). The controller invokes <code>net.convertXY2LonLat(x, y)</code> to translate local coordinates into WGS84 latitude and longitude (EPSG:4326), enabling accurate plotting on satellite maps.</li>
  <li><b>Actuation (<code>set_signal_duration(tls_id, duration)</code>):</b> Executes <code>traci.trafficlight.setPhaseDuration(tls_id, float(duration))</code> to immediately reprogram active signal heads.</li>
</ul>

<h3>D. simulation/metrics/metrics.py</h3>
<p>
<b>Role:</b> Real-time traffic analytics calculator.
</p>
<ul>
  <li><b>Velocity & Queue Aggregation:</b> Iterates through all active vehicles in the current frame. Vehicles with velocity $< 0.5\text{ m/s}$ are classified as <i>stopped vehicles</i> (serving as an empirical proxy for localized queue length); remaining vehicles are counted as <i>moving vehicles</i>.</li>
  <li><b>Network Performance Metrics:</b> Calculates arithmetic mean speed (converted to km/h or m/s), total active vehicle volume, and cumulative vehicle waiting times.</li>
</ul>

<!-- ============================================================== -->
<!-- PAGE 6: DASHBOARD PRESENTATION & UTILITY FAÇADES              -->
<!-- ============================================================== -->
<div class="page-break"></div>

<h2>4. Dashboard Presentation Architecture & Utility Façades</h2>
<p>
The frontend utilizes a modern modular architecture designed to deliver sub-second, flicker-free telemetry streaming without full-page redraws.
</p>

<h3>A. dashboard/app.py</h3>
<p>
<b>Role:</b> Orchestration root for the entire Streamlit control center.
</p>
<ul>
  <li><b>Layout & Theme Setup:</b> Configures page title, favicon, wide layout, and invokes <code>inject_global_css()</code> to inject dark-glassmorphism styling.</li>
  <li><b>Static Sidebar & Header Isolation:</b> <code>render_sidebar()</code> and <code>render_header()</code> are intentionally positioned outside the polling fragment. This ensures they render once upon user interactions (e.g. changing junctions or clicking buttons) and are never rebuilt during high-frequency simulation ticks.</li>
  <li><b>Live Execution Fragment (<code>@st.fragment(run_every="150ms")</code>):</b> Dedicated polling function that executes on an independent 150ms timer only when <code>st.session_state.sim_status == "RUNNING"</code>. On each tick, it calls <code>api_client.step_simulation()</code>, pushes metrics into session history, and renders the 3-column layout: KPI cards, 3D Map, live charts, and AI recommendation panel.</li>
</ul>

<h3>B. dashboard/utils/api_client.py</h3>
<p>
<b>Role:</b> The sole authorized bridge between the Streamlit UI and the backend <code>SimulationService</code>.
</p>
<ul>
  <li><b>Cached Singleton (<code>@st.cache_resource def _get_service()</code>):</b> Guarantees that only a single <code>SimulationService</code> instance exists in memory across Streamlit script reruns.</li>
  <li><b>Facade Methods:</b> Exposes clean, synchronous methods: <code>initialize_simulation()</code>, <code>start_simulation()</code>, <code>step_simulation()</code>, <code>stop_simulation()</code>, and <code>reset_simulation()</code>.</li>
  <li><b>Clean Teardown (<code>reset_simulation()</code>):</b> Traps all exceptions, shuts down SUMO via <code>traci.close()</code>, and clears the cached service resource to ensure no dangling background processes remain.</li>
</ul>

<h3>C. dashboard/utils/session_state.py</h3>
<p>
<b>Role:</b> Central schema definition and rolling history buffer.
</p>
<ul>
  <li><b>Default State Schema (<code>init_session_state()</code>):</b> Initializes status (<i>STOPPED, RUNNING, PAUSED</i>), city, junction, sim clock, step count, and empty history lists.</li>
  <li><b>Rolling FIFO History (<code>push_history(metrics, decision)</code>):</b> Appends simulation time, vehicle volume, average speed, stopped vehicles, queue length, delay, and recommended signal duration. Enforces a maximum window of <code>MAX_HISTORY_POINTS</code> (default 100 points) by trimming history arrays to keep memory consumption constant.</li>
</ul>

<h3>D. dashboard/utils/icons.py</h3>
<p>
<b>Role:</b> Mathematical vector polygon generator for vehicle visualization.
</p>
<ul>
  <li><b>PyDeck Crash Prevention:</b> Earlier implementations using base64 image atlases crashed Streamlit's Deck.gl JSON parser due to colon parsing errors (<code>"data:image/png;base64,..."</code>). This module calculates small literal 2D geometric polygons in Python: triangles for cars and motorcycles, and rectangles for buses and trucks.</li>
  <li><b>Azimuth Rotation:</b> Multiplies local vehicle corner offsets by the trigonometric rotation matrix of TraCI's vehicle heading angle, translating corners to geodetic lat/lon coordinates.</li>
</ul>

<h3>E. dashboard/utils/formatting.py</h3>
<p>
<b>Role:</b> Defensive formatting and NaN-safety utilities.
</p>
<ul>
  <li><b>NaN-Safe Sanitation (<code>clean(val, default)</code>):</b> Empty cells in CSV records arrive as <code>NaN</code>, which is truthy in Python. This utility ensures <code>NaN</code> is converted to clean placeholders (e.g. "—" or "N/A"), preventing broken UI strings.</li>
  <li><b>HTML Badges (<code>badge_html(label, category)</code>):</b> Emits styled pill badges for congestion tiers (Low, Medium, High, Severe) and priority levels (Normal, Warning, Critical).</li>
</ul>

<!-- ============================================================== -->
<!-- PAGE 7: PRESENTATION COMPONENTS & INTER-FILE CALL GRAPH        -->
<!-- ============================================================== -->
<div class="page-break"></div>

<h2>5. Presentation Components & Inter-File Calling Graph</h2>
<p>
The user interface is broken into modular visual components that consume the latest simulation frame from session state.
</p>

<h3>Component Breakdown</h3>
<ul>
  <li><b>dashboard/components/sidebar.py:</b> Scans the <code>simulation/networks/</code> filesystem at runtime to dynamically populate city and junction dropdowns. Handles Start, Pause, Stop, and Reset simulation triggers. Changing networks automatically halts active runs and clears history.</li>
  <li><b>dashboard/components/header.py:</b> Renders the top navigation header, sim clock, active junction title, and real-time operational status pills.</li>
  <li><b>dashboard/components/kpi_cards.py:</b> Renders 9 live metric cards in a responsive grid: <i>Vehicle Count, Avg Speed, Congestion Tier, Recommended Signal Time, Estimated Delay, Priority Level, Queue Length, Moving Vehicles,</i> and <i>Simulation Clock</i>.</li>
  <li><b>dashboard/components/map_view.py:</b> Generates a 3D PyDeck visualization using <code>PolygonLayer</code>. Dynamically recolors vehicle polygons based on velocity (green for free flow, red for congested queues). Includes a real-time <b>Signal State Strip</b> showing colored indicators for each traffic light head parsed from TraCI's state string (e.g. <code>"GrGr"</code>).</li>
  <li><b>dashboard/components/ai_panel.py:</b> Displays the real-time AI decision envelope: priority badge, alert level, congestion classification, predicted volume, 0–100 risk score, emergency response recommendations, and explainable AI (XAI) rationale text.</li>
  <li><b>dashboard/components/charts.py:</b> Renders 5 live rolling Plotly line charts displaying temporal trends for vehicle volume, average speed, queue length, stopped vehicles, and traveler delay.</li>
</ul>

<!-- Calling Graph Diagram (file_flow_diag.png) rendered below on Page 7 -->

<!-- ============================================================== -->
<!-- PAGE 8: THE 8 DEDICATED OPERATIONAL PAGES                     -->
<!-- ============================================================== -->
<div class="page-break"></div>

<h2>6. The 8 Dedicated Operational Pages</h2>
<p>
The application includes an extensive suite of 8 specialized pages tailored for different operational roles within an urban traffic management authority:
</p>

<table>
<tr>
  <th style="width: 25%;">Page Module</th>
  <th style="width: 25%;">Primary User Role</th>
  <th style="width: 50%;">Core Capabilities & Workflow</th>
</tr>
<tr>
  <td><b>1. Command Center</b><br/><code>command_center.py</code></td>
  <td>Chief Traffic Officer / Watch Commander</td>
  <td>Macro surveillance across all configured Chennai junctions. Displays live multi-corridor status cards, active critical alert ticker, congestion distribution pie charts, rolling network velocity, and operator audit trail.</td>
</tr>
<tr>
  <td><b>2. Live Traffic Map</b><br/><code>live_traffic_map.py</code></td>
  <td>Traffic Operations Dispatcher</td>
  <td>Dedicated full-screen 3D PyDeck microscopic simulation. Features moving vehicle vector polygons rotated by TraCI heading, live traffic light phase strip, network diagnostic telemetry, and inline simulation playback controls.</td>
</tr>
<tr>
  <td><b>3. AI Prediction Center</b><br/><code>ai_prediction_center.py</code></td>
  <td>Data Scientist / Intelligence Analyst</td>
  <td>Deep dive into model inference. Compares actual vs. LSTM predicted flow curves over a 15-minute horizon, displays XGBoost congestion classification confidence scores, feature importance ranking, and weather context cards.</td>
</tr>
<tr>
  <td><b>4. Signal Optimization</b><br/><code>signal_optimization.py</code></td>
  <td>Signal Systems Engineer</td>
  <td>Interactive adaptive signal timing interface. Displays AI recommended green timing vs. current signal plan, phase duration comparison bar charts, human-in-the-loop manual override slider, and safety constraint validation.</td>
</tr>
<tr>
  <td><b>5. Alerts & Incidents</b><br/><code>alerts_and_incidents.py</code></td>
  <td>Emergency Dispatcher / Police Liaison</td>
  <td>Comprehensive incident dispatch interface. Supports alert lifecycle management (<i>New &rarr; Acknowledged &rarr; In Progress &rarr; Resolved</i>), severity filtering (Critical, High, Medium), and automated police dispatch recommendations.</td>
</tr>
<tr>
  <td><b>6. Simulation Lab</b><br/><code>simulation_lab.py</code></td>
  <td>Traffic Policy Researcher / Urban Planner</td>
  <td>Comparative scenario evaluation workbench. Allows side-by-side benchmarking of <i>Fixed-Time Baseline vs. AI Adaptive Control</i>, custom traffic demand injection, and monsoon downpour weather stress-testing.</td>
</tr>
<tr>
  <td><b>7. Analytics & Reports</b><br/><code>analytics_and_reports.py</code></td>
  <td>Transportation Planner / Civil Analyst</td>
  <td>Long-term traffic analytics engine. Generates corridor throughput heatmaps, vehicle delay distribution histograms, speed-compliance charts, and automated CSV and verified audit report exports.</td>
</tr>
<tr>
  <td><b>8. System Health & Admin</b><br/><code>administration_and_system_health.py</code></td>
  <td>DevOps / System Administrator</td>
  <td>Platform infrastructure diagnostics. Monitors TraCI socket heartbeat, SUMO process CPU and RAM consumption, ML model artifact integrity checks, and configurable safety threshold overrides.</td>
</tr>
</table>

<!-- ============================================================== -->
<!-- PAGE 9: RUNTIME TRACES, PAYLOAD CONTRACTS & RUN GUIDE          -->
<!-- ============================================================== -->
<div class="page-break"></div>

<h2>7. Runtime Execution Traces & Data Contracts</h2>
<p>
Understanding the precise sequence of method calls across files clarifies how data transitions from raw numbers to animated 3D screen pixels.
</p>

<h3>A. Runtime Execution Trace: User Clicks "Start"</h3>
<ol>
  <li>Operator clicks <b>Start</b> in <code>dashboard/components/sidebar.py</code>.</li>
  <li><code>sidebar.py</code> calls <code>api_client.initialize_simulation(city, junction)</code> and sets status to <code>"RUNNING"</code>.</li>
  <li><code>api_client.py</code> retrieves the singleton <code>SimulationService</code> and invokes <code>service.initialize(city, junction)</code>.</li>
  <li><code>simulation_service.py</code> acquires <code>_step_lock</code>, halts any existing controller, resolves config paths, loads <code>outputs/traffic_decision_output.csv</code>, and instantiates <code>SimulationController</code>.</li>
  <li><code>simulation_service.py</code> calls <code>service.start()</code>, which instructs <code>traci_controller.py</code> to launch the SUMO executable.</li>
  <li><code>dashboard/app.py</code> detects <code>sim_status == "RUNNING"</code> and initiates the high-frequency 150ms <code>@st.fragment</code> polling loop.</li>
</ol>

<h3>B. High-Frequency 150ms Live Polling Loop Trace</h3>
<ol>
  <li>Every 150ms, <code>app.py</code> executes <code>response = api_client.step_simulation()</code> inside the fragment.</li>
  <li><code>simulation_service.py</code> acquires <code>_step_lock</code> and delegates to <code>simulation_controller.run_step()</code>.</li>
  <li><code>simulation_controller.py</code> reads the AI decision row for the current step and invokes <code>traci.set_signal_duration()</code>.</li>
  <li><code>traci_controller.py</code> sends a phase duration command over the TraCI socket to Eclipse SUMO and advances physics via <code>traci.simulationStep()</code>.</li>
  <li><code>traci_controller.py</code> queries active vehicles, converts (x, y) coordinates to WGS84 GPS lat/lon via <code>convert_to_geo()</code>, and fetches traffic light states.</li>
  <li><code>simulation_controller.py</code> passes the raw vehicle list to <code>metrics_engine.calculate_metrics()</code> and bundles decisions + KPIs into a single response.</li>
  <li><code>app.py</code> receives the response, appends metrics to rolling chart history via <code>push_history()</code>, and triggers parallel rendering:
    <ul>
      <li><code>kpi_cards.py</code> updates the 9 metric cards.</li>
      <li><code>map_view.py</code> generates rotated vehicle polygons via <code>icons.py</code> and updates the 3D PyDeck WebGL layer.</li>
      <li><code>ai_panel.py</code> refreshes priority badges, risk scores, and XAI rationale strings.</li>
      <li><code>charts.py</code> redraws rolling Plotly telemetry lines.</li>
    </ul>
  </li>
</ol>

<h3>C. Data Contracts & Inter-Module Payload Schema</h3>
<div class="callout">
<b>Simulation Step Response Payload (JSON/Dict):</b><br/>
<code>{</code><br/>
&nbsp;&nbsp;<code>"success": true,</code><br/>
&nbsp;&nbsp;<code>"stats": { "time": 142.0, "step": 142 },</code><br/>
&nbsp;&nbsp;<code>"vehicles": [ { "id": "veh_0", "x": 80.251, "y": 13.052, "speed": 12.4, "angle": 45.0, "type": "car" }, ... ],</code><br/>
&nbsp;&nbsp;<code>"traffic_lights": [ { "id": "cluster_gemini_0", "phase": 0, "duration": 55.0, "state": "GGggrrrr" } ],</code><br/>
&nbsp;&nbsp;<code>"decision": { "Recommended_Signal_Time": 55, "Predicted_Congestion": "Medium", "Risk_Score": 35, ... },</code><br/>
&nbsp;&nbsp;<code>"metrics": { "vehicle_count": 24, "average_speed": 11.2, "stopped_vehicles": 4, "moving_vehicles": 20 }</code><br/>
<code>}</code>
</div>

<h2>8. Turnkey Execution & Verification Guide</h2>
<div class="callout-dark">
# 1. Install required packages<br/>
pip install -r requirements.txt<br/><br/>
# 2. Launch the Streamlit Multi-Corridor Control Center<br/>
streamlit run dashboard/app.py<br/><br/>
# 3. Test backend headless service independently<br/>
python simulation/test_service.py
</div>

<div style="margin-top: 10pt; padding-top: 4pt; border-top: 1pt solid #cbd5e1; text-align: center; color: #64748b; font-size: 7.0pt;">
<b>AI Smart Traffic Management System — Codebase Architecture & Application Workflow Specification</b><br/>
Generated for System Architecture Review &bull; Urban Traffic Authority & Intelligent Transportation Systems Group &bull; Confidential
</div>
"""

# ----------------------------------------------------------------------
# 3. RENDER PDF AND INSERT RUNNING HEADERS, FOOTERS & DIAGRAMS
# ----------------------------------------------------------------------
def generate_workflow_pdf():
    generate_diagrams()
    html_content = build_html_content()

    final_pdf = "Smart_Traffic_System_Application_Workflow_and_File_Architecture.pdf"
    temp_pdf = "temp_wf_render.pdf"

    writer = fitz.DocumentWriter(temp_pdf)
    def rectfn(rect_num, filled):
        return fitz.Rect(0, 0, 595, 842), fitz.Rect(26, 36, 569, 806), None

    story = fitz.Story(html_content)
    story.write(writer, rectfn)
    writer.close()

    # Read rendered PDF into memory buffer to prevent Windows file locking issues
    with open(temp_pdf, "rb") as f:
        pdf_bytes = f.read()

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total_pages = len(doc)
    print(f"Rendered PDF page count: {total_pages}")

    for i, page in enumerate(doc):
        # Top Header (Pages 2 through N)
        if i > 0:
            page.draw_line((26, 24), (569, 24), color=(0.8, 0.85, 0.9), width=0.7)
            page.insert_text(
                (26, 19),
                "AI Smart Traffic System — Complete Application Workflow & File Architecture",
                fontsize=7.0,
                color=(0.3, 0.4, 0.5)
            )

        # Bottom Footer (All Pages)
        page.draw_line((26, 820), (569, 820), color=(0.8, 0.85, 0.9), width=0.7)
        page.insert_text(
            (26, 832),
            "Confidential • Urban Traffic Authority & Intelligent Transportation Systems Group",
            fontsize=7.0,
            color=(0.4, 0.45, 0.5)
        )
        page.insert_text(
            (506, 832),
            f"Page {i + 1} of {total_pages}",
            fontsize=7.0,
            color=(0.3, 0.4, 0.5)
        )

        # Insert Architecture Diagram on Page 1 (underneath the Roadmap callout)
        if i == 0:
            rect = fitz.Rect(26, 325, 569, 525)
            page.insert_image(rect, filename="arch_diag.png")
            page.insert_text(
                (26, 538),
                "Figure 1: High-Level End-to-End Application Workflow & Closed-Loop Architecture",
                fontsize=7.2,
                color=(0.3, 0.4, 0.5)
            )

        # Insert File Flow Diagram on Page 7 (underneath the component breakdown)
        if i == 6:
            rect = fitz.Rect(26, 245, 569, 445)
            page.insert_image(rect, filename="file_flow_diag.png")
            page.insert_text(
                (26, 458),
                "Figure 2: Component Calling Graph & Inter-File Runtime Dependency Diagram",
                fontsize=7.2,
                color=(0.3, 0.4, 0.5)
            )

    doc.save(final_pdf)
    doc.close()

    try:
        if os.path.exists(temp_pdf):
            os.remove(temp_pdf)
    except Exception:
        pass

    print(f"Final PDF document created: {final_pdf} ({total_pages} pages)")

if __name__ == '__main__':
    generate_workflow_pdf()
