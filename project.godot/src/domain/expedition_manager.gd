class_name ExpeditionManager
extends RefCounted

var run_state: RunState

func _init(state: RunState = null) -> void:
	run_state = state if state != null else RunState.new()

# Processes a turn. Returns a standardized TurnResult dictionary.
func submit_answer(text: String, prompt: Dictionary, waypoints: Array, tiers: Array) -> Dictionary:
	# 1. Enforce end states (Game Over or Victory)
	if run_state.is_game_over or run_state.is_victory:
		return {
			"success": false, 
			"reason": "game_over" if run_state.is_game_over else "victory",
			"points_awarded": 0, 
			"victory_bonus": 0,
			"tier": -1, 
			"entity_label": "", 
			"new_waypoint": {}, 
			"new_log_km": run_state.current_log_km, 
			"game_over": run_state.is_game_over,
			"victory": run_state.is_victory
		}

	# 2. Handle empty submissions
	if text.strip_edges().is_empty():
		return {
			"success": false, "reason": "empty", "points_awarded": 0, "victory_bonus": 0,
			"tier": -1, "entity_label": "", "new_waypoint": {}, 
			"new_log_km": run_state.current_log_km, "game_over": false, "victory": false
		}

	# 3. Validate answer
	var result = AnswerProcessor.process_answer(text, prompt)
	
	# 4. Handle invalid answer
	if not result["success"]:
		run_state.shields -= 1
		run_state.streak = 0
		if run_state.shields <= 0:
			run_state.is_game_over = true
			
		return {
			"success": false, "reason": result["reason"], "points_awarded": 0, "victory_bonus": 0,
			"tier": -1, "entity_label": "", "new_waypoint": {}, 
			"new_log_km": run_state.current_log_km, "game_over": run_state.is_game_over, "victory": false
		}

	# 5. Handle valid answer
	run_state.streak += 1
	var tier: int = result["tier"]
	var entity_label: String = result["entity"]["label"]
	
	# Calculate points
	var base_pts: int = tiers[tier - 1]["base_pts"]
	var points: int = Scoring.calculate_turn_points(base_pts, run_state.streak)
	run_state.score += points

	# Calculate navigation
	var jump_data: Dictionary = Navigation.calculate_next_jump(run_state.current_log_km, tier, run_state.jump_index, waypoints)
	run_state.current_log_km = jump_data["target_log_km"]
	run_state.jump_index += 1

	# Check for victory
	var victory_bonus = 0
	if run_state.current_log_km >= Navigation.EDGE_LOG_KM:
		run_state.is_victory = true
		victory_bonus = Scoring.calculate_victory_bonus(run_state.shields)
		run_state.score += victory_bonus

	return {
		"success": true, "reason": "", "points_awarded": points, "victory_bonus": victory_bonus,
		"tier": tier, "entity_label": entity_label, "new_waypoint": jump_data["waypoint"],
		"new_log_km": run_state.current_log_km, "game_over": false, "victory": run_state.is_victory
	}