"""
Task 0: Control-Room Audit Benchmark Script
Measures:
- Active vehicle count after warm start
- Average vehicle speed (m/s and km/h)
- Per-tick execution latency (ms)
- Traffic light controllers, phases, countdowns
- Vehicle mix breakdown
"""
import time
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from simulation.services.simulation_service import SimulationService

def run_audit(city="chennai", junction="gemini", num_steps=20):
    print(f"\n================ AUDIT FOR {city.upper()} / {junction.upper()} ================")
    service = SimulationService()
    t0 = time.time()
    service.initialize(city=city, junction=junction, use_warmstart=True)
    t_init = time.time() - t0
    print(f"Initialization took {t_init*1000:.1f} ms")

    t0 = time.time()
    service.start(use_warmstart=True)
    t_start = time.time() - t0
    print(f"Start (with warmstart) took {t_start*1000:.1f} ms")

    step_times = []
    veh_counts = []
    speeds_mps = []
    tls_states_seen = []

    for i in range(num_steps):
        t_s = time.time()
        res = service.run_step(num_steps=1)
        dt = (time.time() - t_s) * 1000.0
        step_times.append(dt)

        if not res.get("success"):
            print(f"Step {i+1} failed: {res.get('message')}")
            break

        metrics = res.get("metrics", {})
        veh_count = metrics.get("vehicle_count", 0)
        avg_spd = metrics.get("average_speed", 0.0)
        veh_counts.append(veh_count)
        speeds_mps.append(avg_spd)

        tls = res.get("traffic_lights", [])
        if i == 0:
            print(f"Active TLS count: {len(tls)}")
            for t in tls:
                print(f"  TLS '{t.get('id')}': Phase {t.get('phase')}, Remaining {t.get('remaining_duration')}s, State: {t.get('state')}")

        if i == 0:
            # Analyze initial vehicle type breakdown
            vehs = res.get("vehicles", [])
            type_counts = {}
            for v in vehs:
                vt = v.get("type", "unknown")
                type_counts[vt] = type_counts.get(vt, 0) + 1
            print("Initial vehicle type breakdown (first 10 types):")
            for vt, cnt in sorted(type_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
                print(f"  {vt}: {cnt} ({cnt/len(vehs)*100:.1f}%)" if len(vehs) else "")

    avg_step_ms = sum(step_times) / len(step_times) if step_times else 0
    min_step_ms = min(step_times) if step_times else 0
    max_step_ms = max(step_times) if step_times else 0

    avg_v = sum(veh_counts) / len(veh_counts) if veh_counts else 0
    avg_s_mps = sum(speeds_mps) / len(speeds_mps) if speeds_mps else 0
    avg_s_kmh = avg_s_mps * 3.6

    print("\n--- RESULTS ---")
    print(f"Initial Vehicle Count: {veh_counts[0] if veh_counts else 0}")
    print(f"Final Vehicle Count:   {veh_counts[-1] if veh_counts else 0}")
    print(f"Mean Vehicle Count:    {avg_v:.1f}")
    print(f"Average Speed:         {avg_s_mps:.2f} m/s ({avg_s_kmh:.2f} km/h)")
    print(f"Step Latency:          avg {avg_step_ms:.1f} ms (min {min_step_ms:.1f} ms, max {max_step_ms:.1f} ms)")

    service.stop()
    print("Service stopped cleanly.")

if __name__ == "__main__":
    run_audit("chennai", "gemini", 15)
