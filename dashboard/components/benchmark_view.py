"""
Benchmark & Comparative Performance View
----------------------------------------
Displays multi-controller benchmark comparison:
Fixed-Time vs SUMO Actuated vs Current AI vs RL Agent across 5 scenarios.
Handles missing results gracefully.
"""

import os
import time
import streamlit as st
import pandas as pd
from dashboard.config import PROJECT_ROOT, get_colors


def _run_benchmark_with_live_ui(junction: str, num_seeds: int, steps_per_scenario: int):
    """Runs comparative evaluation while streaming real-time progress and partial results into Streamlit UI."""
    from rl.evaluate import evaluate

    status_ph = st.empty()
    progress_ph = st.progress(0.0, text="Initializing SUMO comparative benchmark environments...")
    live_table_ph = st.empty()
    start_ts = time.time()

    def _on_progress(done, total, sc_name, ctrl, partial_df):
        elapsed = time.time() - start_ts
        frac = min(1.0, done / max(1, total))
        eta_str = ""
        if done > 0 and done < total:
            eta_sec = (elapsed / done) * (total - done)
            eta_str = f" • ETA ~{eta_sec:.0f}s"

        progress_ph.progress(
            frac,
            text=f"Run {done}/{total} ({frac * 100:.0f}%) — {sc_name.upper()} • {ctrl} | Elapsed {elapsed:.0f}s{eta_str}",
        )
        status_ph.info(
            f"🔄 Evaluating **{ctrl}** under **{sc_name.title()}** conditions on **{junction.title()}** junction..."
        )
        if partial_df is not None and not partial_df.empty:
            view_df = partial_df.copy()
            view_df["scenario"] = view_df["scenario"].str.title()
            live_table_ph.dataframe(view_df, width="stretch", hide_index=True)

    try:
        evaluate(
            junction=junction,
            num_seeds=num_seeds,
            steps_per_scenario=steps_per_scenario,
            progress_callback=_on_progress,
        )
        progress_ph.progress(1.0, text="Benchmark complete! Rendering final charts and metrics...")
        status_ph.success("✅ Comparative benchmark suite complete!")
        st.toast("✅ Benchmark evaluation complete!")
        st.rerun()
    except Exception as exc:
        status_ph.error(f"Benchmark run error: {exc}")


def render_benchmark_view():
    st.markdown('<div class="section-title">📊 Autonomous Signal Controller Benchmarks & Comparative Evaluation</div>', unsafe_allow_html=True)

    csv_path = os.path.join(PROJECT_ROOT, "outputs", "benchmark_results.csv")
    plot_path = os.path.join(PROJECT_ROOT, "outputs", "benchmark_plots", "benchmark_comparison.png")
    junction = st.session_state.get("junction", "gemini")

    suite_presets = {
        "⚡ Fast Suite (1 Seed × 20 Steps — ~1 min)": (1, 20),
        "📊 Standard Suite (2 Seeds × 30 Steps — ~4 min)": (2, 30),
        "🔬 Thorough Suite (3 Seeds × 50 Steps — ~10 min)": (3, 50),
    }

    if not os.path.exists(csv_path):
        c = get_colors(st.session_state.get("ui_theme", "dark"))
        st.markdown(
            f"""
            <div style="background:{c['bg_panel']}; border:1px dashed {c['border_strong']}; border-radius:12px; padding:22px; text-align:center;">
                <div style="font-size:22px; margin-bottom:8px;">📈</div>
                <div style="color:{c['text_primary']}; font-size:15px; font-weight:700;">No Benchmark Results Found Yet</div>
                <div style="color:{c['text_secondary']}; font-size:12.5px; margin-top:6px; max-width:600px; margin-left:auto; margin-right:auto;">
                    Run the comparative evaluation suite across Night, Normal, Peak, Rain, and Incident scenarios to generate comparative performance metrics.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
        col_preset, col_b1, col_b2 = st.columns([1.8, 1.2, 2])
        with col_preset:
            chosen = st.selectbox("Benchmark Depth", list(suite_presets.keys()), index=0, label_visibility="collapsed", key="bench_preset_init")
        with col_b1:
            run_clicked = st.button("🚀 Run Fast Benchmark Suite", width="stretch")

        if run_clicked:
            n_seeds, n_steps = suite_presets[chosen]
            _run_benchmark_with_live_ui(junction=junction, num_seeds=n_seeds, steps_per_scenario=n_steps)
        return

    # Load and display results
    try:
        df = pd.read_csv(csv_path)

        # ── 1. KPI Scorecards ─────────────────────────────────────────
        rl_rows = df[df["controller"] == "RL Agent"]
        avg_imp = rl_rows["pct_improvement_vs_fixed"].mean() if len(rl_rows) > 0 else 0.0
        max_imp = rl_rows["pct_improvement_vs_fixed"].max() if len(rl_rows) > 0 else 0.0

        ai_rows = df[df["controller"] == "Current AI"]
        ai_imp = ai_rows["pct_improvement_vs_fixed"].mean() if len(ai_rows) > 0 else 0.0

        sc1, sc2, sc3, sc4 = st.columns(4)
        with sc1:
            st.metric("RL Mean Delay Reduction", f"{avg_imp:.1f}%", delta=f"{avg_imp - ai_imp:+.1f}% vs Heuristic AI")
        with sc2:
            st.metric("RL Peak Delay Reduction", f"{max_imp:.1f}%", delta="High Congestion")
        with sc3:
            st.metric("Evaluated Scenarios", f"{len(df['scenario'].unique())} Scenarios", delta="5 Traffic Conditions")
        with sc4:
            st.metric("Active Paradigm", "PPO Actor-Critic", delta="Multi-Junction Shared")

        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

        # ── 2. Comparison Chart ───────────────────────────────────────
        if os.path.exists(plot_path):
            st.image(plot_path, caption="Comparative Benchmark Performance (Delay & Efficiency Gain)", width="stretch")

        # ── 3. Detailed Data Table ────────────────────────────────────
        st.markdown('<div class="section-title">Scenario-by-Scenario Evaluation Matrix</div>', unsafe_allow_html=True)

        # Style improvement column
        def highlight_imp(val):
            try:
                v = float(val)
                if v > 15:
                    return "color: #10B981; font-weight: bold;"
                elif v > 0:
                    return "color: #00E5FF;"
                elif v < 0:
                    return "color: #EF4444;"
            except Exception:
                pass
            return ""

        formatted_df = df.copy()
        formatted_df["scenario"] = formatted_df["scenario"].str.title()
        st.dataframe(
            formatted_df.style.map(highlight_imp, subset=["pct_improvement_vs_fixed"]),
            width="stretch",
            hide_index=True,
        )

        col_p2, col_r1, _ = st.columns([1.8, 1.3, 2])
        with col_p2:
            chosen_re = st.selectbox("Benchmark Depth", list(suite_presets.keys()), index=0, label_visibility="collapsed", key="bench_preset_rerun")
        with col_r1:
            rerun_clicked = st.button("↺ Re-run Benchmark Suite", width="stretch")

        if rerun_clicked:
            n_seeds, n_steps = suite_presets[chosen_re]
            _run_benchmark_with_live_ui(junction=junction, num_seeds=n_seeds, steps_per_scenario=n_steps)

    except Exception as exc:
        st.error(f"Error loading benchmark results: {exc}")
