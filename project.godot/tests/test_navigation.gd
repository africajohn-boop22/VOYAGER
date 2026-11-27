extends GutTest

var waypoints = [
	{"id": "leo", "logKm": 2.61},
	{"id": "moon", "logKm": 5.58},
	{"id": "jupiter", "logKm": 8.89},
	{"id": "neptune", "logKm": 9.65},
	{"id": "proxima", "logKm": 13.60},
	{"id": "crab", "logKm": 16.79}
]

# --- Test the individual stages ---

func test_raw_c7_calc():
	# Moon (5.58) + max(0.12, (23.64 - 5.58) * 0.10) = 7.386
	assert_almost_eq(Navigation.calculate_raw_step(5.58, 23.64, 0.10), 7.386, 0.001)

func test_minimum_step():
	# At horizon, remaining is 0, so max() must use MIN_STEP (0.12)
	assert_almost_eq(Navigation.calculate_raw_step(23.60, 23.64, 0.10), 23.72, 0.001)

func test_floor_enforcement():
	# Raw is 7.386, next waypoint (Jupiter) is 8.89. Floor adds 0.001.
	assert_eq(Navigation.apply_floor(7.386, 8.89), 8.891)

func test_horizon_clamp():
	assert_eq(Navigation.clamp_horizon(24.0), 23.64)
	assert_eq(Navigation.clamp_horizon(10.0), 10.0)

# --- Test waypoint selection fallbacks ---

func test_select_snap_inside():
	# 8.95 is within 0.06 of Jupiter (8.89)
	var wp = Navigation.select_waypoint(8.95, waypoints)
	assert_eq(wp["id"], "jupiter")

func test_select_fallback_last_passed():
	# 10.5 is between Neptune (9.65) and Proxima (13.60)
	var wp = Navigation.select_waypoint(10.5, waypoints)
	assert_eq(wp["id"], "neptune")

func test_select_before_first():
	# 1.0 is before LEO (2.61)
	var wp = Navigation.select_waypoint(1.0, waypoints)
	assert_eq(wp["id"], "leo")

func test_select_beyond_final():
	# 99.0 is beyond Crab (16.79)
	var wp = Navigation.select_waypoint(99.0, waypoints)
	assert_eq(wp["id"], "crab")

# --- Test Turn 1 scripted destinations ---

func test_turn_one_common():
	assert_eq(Navigation.calculate_next_jump(2.61, 1, 0, waypoints)["target_log_km"], 5.58)

func test_turn_one_uncommon():
	assert_eq(Navigation.calculate_next_jump(2.61, 2, 0, waypoints)["target_log_km"], 8.89)

func test_turn_one_rare():
	assert_eq(Navigation.calculate_next_jump(2.61, 3, 0, waypoints)["target_log_km"], 9.65)

func test_turn_one_deep_cut():
	assert_eq(Navigation.calculate_next_jump(2.61, 4, 0, waypoints)["target_log_km"], 13.60)

func test_turn_one_oim():
	assert_eq(Navigation.calculate_next_jump(2.61, 5, 0, waypoints)["target_log_km"], 16.79)