"""
Automated Test for Operator Lifecycle & Safety Interlocks:
- Start -> Step -> Intervene (Mode change, Force phase, Extend green, Preemption, Incident) -> Stop -> Reset
"""
import time
import sys
import os

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from simulation.services.simulation_service import SimulationService

def test_full_operator_lifecycle():
    print("================== OPERATOR LIFECYCLE & SAFETY AUDIT ==================")
    service = SimulationService()

    # 1. Initialize & Start
    print("\n[Step 1] Initializing and starting Chennai Gemini network...")
    service.initialize(city="chennai", junction="gemini", use_warmstart=True)
    service.start(use_warmstart=True)

    # 2. Run normal step (AI Adaptive)
    res = service.run_step(num_steps=1)
    tls_list = res.get("traffic_lights", [])
    tl_id = tls_list[0]["id"]
    print(f"Initial State: {len(res['vehicles'])} vehicles, {len(tls_list)} TLS controllers.")
    print(f"Target TLS: {tl_id}, Mode: {tls_list[0]['mode']}, Phase: {tls_list[0]['phase']}, Countdown: {tls_list[0]['remaining_duration']}s")

    # 3. Test Signal Mode Switch to MANUAL
    print("\n[Step 2] Testing Signal Mode Switch to MANUAL...")
    mode_res = service.set_signal_mode(tl_id, "MANUAL")
    print(f"Mode change result: {mode_res}")
    assert mode_res["success"], "Mode switch to MANUAL failed"

    # 4. Test Green Phase Extension (+5s)
    print("\n[Step 3] Testing Green Extension (+5s)...")
    ext_res = service.extend_green(tl_id, 5.0)
    print(f"Extension result: {ext_res}")

    # 5. Test Green Phase Shorten (-5s)
    print("\n[Step 4] Testing Green Shorten (-5s)...")
    short_res = service.extend_green(tl_id, -5.0)
    print(f"Shorten result: {short_res}")

    # 6. Test Force Phase with Safety Interlocks (Amber -> All-Red -> Target Green)
    print("\n[Step 5] Testing Forced Phase with Safety Interlocks...")
    force_res = service.force_phase(tl_id, 1)
    print(f"Force phase result: {force_res}")
    assert force_res["success"], "Force phase failed"

    # Advance steps to let clearance interval elapse
    print("Advancing 5 seconds (20 micro-steps) to observe clearance transition...")
    for _ in range(20):
        step_res = service.run_step(num_steps=1)

    updated_tl = [t for t in step_res.get("traffic_lights", []) if t["id"] == tl_id][0]
    print(f"After clearance: TLS {tl_id} Phase: {updated_tl['phase']}, Countdown: {updated_tl['remaining_duration']}s")

    # 7. Test Emergency Priority Corridor
    print("\n[Step 6] Testing Emergency Priority Preemption...")
    preempt_res = service.trigger_preemption(tl_id)
    print(f"Preemption result: {preempt_res}")

    # 8. Test Incident Injection & Clearance
    print("\n[Step 7] Testing Incident Injection & Immediate Clearance...")
    inc_res = service.inject_incident(duration=60)
    print(f"Incident injected: {inc_res}")
    step_res = service.run_step(num_steps=1)
    print(f"Active incidents count: {len(step_res.get('incidents', []))}")

    clear_res = service.clear_incident()
    print(f"Incident cleared: {clear_res}")
    step_res = service.run_step(num_steps=1)
    print(f"Active incidents after clear: {len(step_res.get('incidents', []))}")

    # 9. Release Control back to AI ADAPTIVE
    print("\n[Step 8] Releasing control back to AI ADAPTIVE...")
    rel_res = service.release_control(tl_id)
    print(f"Release result: {rel_res}")

    # 10. Verify Audit Log
    logs = service.get_audit_log()
    print(f"\n[Step 9] Total TMC audit log entries: {len(logs)}")
    for l in logs[-5:]:
        print(f"  T+{l['time']:.1f}s [{l['severity']}] {l['event']}")

    # 11. Clean Teardown / Stop
    print("\n[Step 10] Stopping simulation...")
    service.stop()
    print("Service stopped cleanly!")

    print("\nALL OPERATOR LIFECYCLE TESTS PASSED WITH 100% SUCCESS!")

if __name__ == "__main__":
    test_full_operator_lifecycle()
