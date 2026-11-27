class_name Navigation
extends RefCounted

const MIN_STEP: float = 0.12
const EDGE_LOG_KM: float = 23.64
const SNAP_RANGE: float = 0.15

# Stage 1 — Raw C7 step. No floor, no clamping, no waypoint logic.
static func calculate_raw_step(current_log_km: float, horizon_log_km: float, fraction: float) -> float:
	var remaining: float = horizon_log_km - current_log_km
	return current_log_km + maxf(MIN_STEP, remaining * fraction)

# Stage 2 — One-waypoint progress floor.
static func apply_floor(raw_log_km: float, next_waypoint_log_km: float) -> float:
	return maxf(raw_log_km, next_waypoint_log_km + 0.001)

# Stage 3 — Horizon clamp (final safety net).
static func clamp_horizon(log_km: float) -> float:
	return minf(log_km, EDGE_LOG_KM)

# Stage 4 — Destination selection.
# 1. Nearest waypoint within +/- SNAP_RANGE.
# 2. If none, the last waypoint passed.
# 3. If before the first waypoint, return the first waypoint.
# 4. If beyond the final waypoint, return the final waypoint.
static func select_waypoint(target_log_km: float, waypoints: Array) -> Dictionary:
	if waypoints.is_empty():
		return {}
		
	var nearest: Dictionary = {}
	var nearest_dist: float = INF
	var last_passed: Dictionary = waypoints[0]
	
	for wp in waypoints:
		var dist: float = absf(wp["logKm"] - target_log_km)
		if dist <= SNAP_RANGE and dist < nearest_dist:
			nearest = wp
			nearest_dist = dist
		if wp["logKm"] <= target_log_km:
			last_passed = wp
			
	if not nearest.is_empty():
		return nearest
	return last_passed

# Orchestrator
static func calculate_next_jump(current_log_km: float, tier_id: int, jump_index: int, waypoints: Array) -> Dictionary:
	const TURN_ONE: Dictionary = {1: 5.58, 2: 8.89, 3: 9.65, 4: 13.60, 5: 16.79}
	const FRACTIONS: Dictionary = {1: 0.10, 2: 0.14, 3: 0.18, 4: 0.24, 5: 0.30}
	
	var target_log_km: float = 0.0
	
	if jump_index == 0:
		target_log_km = TURN_ONE[tier_id]
	else:
		var fraction: float = FRACTIONS[tier_id]
		var raw: float = calculate_raw_step(current_log_km, EDGE_LOG_KM, fraction)
		
		# Find next waypoint for the floor
		var next_wp_log_km: float = EDGE_LOG_KM
		for wp in waypoints:
			if wp["logKm"] > current_log_km:
				next_wp_log_km = wp["logKm"]
				break
				
		target_log_km = apply_floor(raw, next_wp_log_km)
		
	# Final clamp ensures we never pass the horizon
	target_log_km = clamp_horizon(target_log_km)
	
	return {
		"target_log_km": target_log_km,
		"waypoint": select_waypoint(target_log_km, waypoints)
	}