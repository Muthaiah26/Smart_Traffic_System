"""
Observation and State Representation Builder
--------------------------------------------
Constructs normalized, fixed-dimensional observation vectors for RL signal controllers.
Compatible across all 4 Chennai junctions through lane padding and action masking.
"""

import numpy as np
from .config import RLConfig


def get_tl_green_phases(tl_id, traci_conn):
    """Returns list of phase indices that have green signals for the given controller."""
    try:
        logics = traci_conn.trafficlight.getAllProgramLogics(tl_id)
        if not logics:
            return [0]
        phases = logics[0].phases
        green_indices = []
        for idx, p in enumerate(phases):
            st = getattr(p, "state", "")
            if 'G' in st or 'g' in st:
                green_indices.append(idx)
        return green_indices if green_indices else [0]
    except Exception:
        return [0]


def get_controlled_incoming_lanes(tl_id, traci_conn):
    """Returns deduplicated incoming lanes controlled by this traffic light."""
    try:
        raw_lanes = traci_conn.trafficlight.getControlledLanes(tl_id)
        # Deduplicate while preserving order
        seen = set()
        deduped = []
        for lane in raw_lanes:
            if lane and lane not in seen:
                seen.add(lane)
                deduped.append(lane)
        return deduped
    except Exception:
        return []


def build_observation(tl_id, traci_conn, time_in_phase=0.0, rain_factor=0.0,
                      emergency_present=False, is_clearing=False):
    """
    Builds a normalized, fixed-length 1D observation vector of length RLConfig.OBS_DIM (64).
    """
    obs = np.zeros(RLConfig.OBS_DIM, dtype=np.float32)

    # 1. Incoming lane features (16 lanes * 3 features = 48)
    lanes = get_controlled_incoming_lanes(tl_id, traci_conn)
    total_queue = 0.0
    for idx in range(min(len(lanes), RLConfig.MAX_INCOMING_LANES)):
        lane_id = lanes[idx]
        offset = idx * RLConfig.FEATURES_PER_LANE
        try:
            halting = float(traci_conn.lane.getLastStepHaltingNumber(lane_id))
            wait_time = float(traci_conn.lane.getWaitingTime(lane_id))
            veh_num = float(traci_conn.lane.getLastStepVehicleNumber(lane_id))
            length = max(10.0, float(traci_conn.lane.getLength(lane_id)))

            capacity = max(1.0, length / 6.0)
            density = min(1.0, veh_num / capacity)

            queue_norm = min(1.0, halting / 25.0)
            wait_norm = min(1.0, wait_time / 120.0)

            obs[offset] = queue_norm
            obs[offset + 1] = wait_norm
            obs[offset + 2] = density

            total_queue += halting
        except Exception:
            pass

    # 2. Phase One-Hot (8 features)
    phase_offset = RLConfig.MAX_INCOMING_LANES * RLConfig.FEATURES_PER_LANE # 48
    try:
        curr_phase = int(traci_conn.trafficlight.getPhase(tl_id))
        if 0 <= curr_phase < RLConfig.PHASE_ONEHOT_DIM:
            obs[phase_offset + curr_phase] = 1.0
    except Exception:
        obs[phase_offset] = 1.0

    # 3. Extra context features (8 features)
    extra_offset = phase_offset + RLConfig.PHASE_ONEHOT_DIM # 56
    try:
        # Time in phase normalized by MAX_GREEN
        obs[extra_offset] = min(1.0, float(time_in_phase) / RLConfig.MAX_GREEN)

        # Rain factor
        obs[extra_offset + 1] = float(rain_factor)

        # Emergency vehicle present on approach lanes
        obs[extra_offset + 2] = 1.0 if emergency_present else 0.0

        # Overall junction vehicle count & mean speed
        all_vehs = traci_conn.vehicle.getIDList()
        veh_count = float(len(all_vehs))
        obs[extra_offset + 3] = min(1.0, veh_count / 1500.0)

        # Average speed
        speeds = [traci_conn.vehicle.getSpeed(v) for v in all_vehs[:60]]
        avg_spd = (sum(speeds) / max(1, len(speeds))) if speeds else 0.0
        obs[extra_offset + 4] = min(1.0, avg_spd / 15.0)

        # Total queue
        obs[extra_offset + 5] = min(1.0, total_queue / 150.0)

        # Clearance interval active
        obs[extra_offset + 6] = 1.0 if is_clearing else 0.0

        # Reserved / padding
        obs[extra_offset + 7] = 0.0
    except Exception:
        pass

    return obs


def build_action_mask(tl_id, traci_conn, time_in_phase, is_clearing=False):
    """
    Builds a boolean action mask (True = allowed, False = forbidden).
    Enforces legal green phases and the min-green constraint.
    """
    mask = np.zeros(RLConfig.ACTION_DIM, dtype=bool)
    green_phases = get_tl_green_phases(tl_id, traci_conn)

    try:
        curr_phase = int(traci_conn.trafficlight.getPhase(tl_id))
    except Exception:
        curr_phase = 0

    if is_clearing:
        # During amber/all-red transition, the agent cannot interrupt clearance
        if 0 <= curr_phase < RLConfig.ACTION_DIM:
            mask[curr_phase] = True
        else:
            mask[0] = True
        return mask

    # Min-Green safety interlock: cannot switch away from current green before MIN_GREEN seconds
    if time_in_phase < RLConfig.MIN_GREEN:
        if curr_phase in green_phases and curr_phase < RLConfig.ACTION_DIM:
            mask[curr_phase] = True
            return mask

    # If min green satisfied or current phase is not green, agent may select any valid green phase
    for gp in green_phases:
        if 0 <= gp < RLConfig.ACTION_DIM:
            mask[gp] = True

    # Fallback safety: ensure at least one valid action exists
    if not np.any(mask):
        mask[0] = True

    return mask
