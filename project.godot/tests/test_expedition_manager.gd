extends GutTest

# We load the real data to ensure integration works end-to-end.
var prompts: Array
var waypoints: Array
var tiers: Array
var prompt: Dictionary

# Runs before every test to give us a clean slate
func before_each() -> void:
	prompts = DataLoader.load_prompts()
	waypoints = DataLoader.load_waypoints()
	tiers = DataLoader.load_tiers()
	prompt = prompts[0]

func test_successful_turn() -> void:
	var state = RunState.new()
	var manager = ExpeditionManager.new(state)
	
	var result = manager.submit_answer("Hydrogen", prompt, waypoints, tiers)
	
	assert_true(result["success"])
	assert_false(result["victory"])
	assert_eq(result["points_awarded"], 200)
	assert_eq(result["victory_bonus"], 0)
	assert_eq(state.score, 200)
	assert_eq(state.streak, 1)
	assert_eq(state.shields, 3)
	assert_eq(result["new_waypoint"]["id"], "moon") # Turn 1 Tier 1
	assert_eq(state.current_log_km, 5.58)

func test_invalid_turn() -> void:
	var state = RunState.new()
	var manager = ExpeditionManager.new(state)
	
	var result = manager.submit_answer("Banana", prompt, waypoints, tiers)
	
	assert_false(result["success"])
	assert_eq(result["reason"], "invalid")
	assert_eq(state.score, 0)
	assert_eq(state.streak, 0)
	assert_eq(state.shields, 2)
	assert_eq(state.current_log_km, 2.61) # Did not move

func test_empty_turn() -> void:
	var state = RunState.new()
	var manager = ExpeditionManager.new(state)
	
	var result = manager.submit_answer("   ", prompt, waypoints, tiers)
	
	assert_false(result["success"])
	assert_eq(result["reason"], "empty")
	assert_eq(state.shields, 3) # Shield NOT consumed
	assert_eq(state.streak, 0)  # Streak NOT reset

func test_streak_multiplier() -> void:
	var state = RunState.new()
	var manager = ExpeditionManager.new(state)
	
	# First answer (Streak 1) -> 200 pts
	manager.submit_answer("Hydrogen", prompt, waypoints, tiers)
	assert_eq(state.score, 200)
	
	# Second answer (Streak 2) -> 250 pts. Total = 450.
	manager.submit_answer("Helium", prompt, waypoints, tiers)
	assert_eq(state.score, 450)

func test_game_over() -> void:
	var state = RunState.new()
	var manager = ExpeditionManager.new(state)
	
	# Three invalid answers
	manager.submit_answer("Banana", prompt, waypoints, tiers)
	manager.submit_answer("Banana", prompt, waypoints, tiers)
	var final_result = manager.submit_answer("Banana", prompt, waypoints, tiers)
	
	assert_eq(state.shields, 0)
	assert_true(state.is_game_over)
	assert_true(final_result["game_over"])
	assert_false(final_result["victory"])
	
	# Try a valid answer after game over
	var post_game_result = manager.submit_answer("Hydrogen", prompt, waypoints, tiers)
	assert_false(post_game_result["success"])
	assert_eq(post_game_result["reason"], "game_over")
	assert_false(post_game_result["victory"])
	assert_eq(state.score, 0) # Score did not mutate

func test_horizon_limit() -> void:
	# Force the state near the edge
	var state = RunState.new(23.60)
	var manager = ExpeditionManager.new(state)
	
	# Note: Turn 1 is scripted, so we force jump_index to 1 to test the formula
	state.jump_index = 1 
	
	var result = manager.submit_answer("Hydrogen", prompt, waypoints, tiers)
	assert_true(result["success"])
	# Current is 23.60, remaining is 0.04. Even with Tier 1 (10%), MIN_STEP (0.12) applies.
	# 23.60 + 0.12 = 23.72. But the horizon clamp should stop it at 23.64.
	assert_eq(result["new_log_km"], 23.64)
	assert_eq(result["new_waypoint"]["id"], "crab") # Last passed waypoint

func test_first_turn_destinations() -> void:
	# Tests that our integration preserves the scripted Turn 1 destinations
	var expected_ids = ["moon", "jupiter", "neptune", "proxima", "crab"]
	var expected_log_kms = [5.58, 8.89, 9.65, 13.60, 16.79]
	
	# We test a specific element for each tier to guarantee the tier logic kicks in
	# 1: Hydrogen (Rank 1 -> 0.0%)
	# 2: Cobalt (Rank 27 -> 22.03%)
	# 3: Cerium (Rank 58 -> 48.30%)
	# 4: Radon (Rank 86 -> 72.03%)
	# 5: Oganesson (Rank 118 -> 99.15%)
	var test_texts = ["Hydrogen", "Cobalt", "Cerium", "Radon", "Oganesson"]
	
	for i in range(5):
		var state = RunState.new()
		var manager = ExpeditionManager.new(state)
		var result = manager.submit_answer(test_texts[i], prompt, waypoints, tiers)
		
		assert_eq(result["tier"], i + 1, "Tier mismatch for index %d" % i)
		assert_eq(result["new_waypoint"]["id"], expected_ids[i], "Waypoint mismatch for tier %d" % (i + 1))
		assert_almost_eq(result["new_log_km"], expected_log_kms[i], 0.001)

func test_victory_condition() -> void:
	var state = RunState.new()
	state.current_log_km = 23.53 # Starts just below horizon
	state.shields = 2
	state.jump_index = 1 # <-- CRITICAL: Bypass Turn 1 scripted destination
	var manager = ExpeditionManager.new(state)
	
	var result = manager.submit_answer("Hydrogen", prompt, waypoints, tiers)
	
	assert_true(result["success"])
	assert_true(result["victory"])
	assert_eq(result["points_awarded"], 200) # Base points only
	assert_eq(result["victory_bonus"], 1000) # 500 + 2*250
	assert_eq(state.current_log_km, 23.64) # Clamped to horizon
	
	# Total score should be 200 (base) + 1000 (bonus) = 1200
	assert_eq(state.score, 1200)

func test_post_victory_rejection() -> void:
	var state = RunState.new()
	state.is_victory = true
	state.score = 1200
	var manager = ExpeditionManager.new(state)
	
	var result = manager.submit_answer("Hydrogen", prompt, waypoints, tiers)
	
	assert_false(result["success"])
	assert_eq(result["reason"], "victory")
	assert_false(result["game_over"])
	assert_true(result["victory"])
	assert_eq(state.score, 1200) # Score did not mutate
