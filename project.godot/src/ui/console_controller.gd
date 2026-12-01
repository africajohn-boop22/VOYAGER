extends Control
## Handles the player's typed input and communicates with the ExpeditionManager.

# Signal to tell the Cockpit to update the visual window label
signal waypoint_changed(waypoint: Dictionary)

@onready var prompt_label: Label = $VBox/PromptLabel
@onready var answer_input: LineEdit = $VBox/HBox/AnswerInput
@onready var submit_button: Button = $VBox/HBox/SubmitButton
@onready var feedback_label: Label = $VBox/FeedbackLabel

# HUD References (sibling nodes under GameplayHUD)
@onready var score_label: Label = get_parent().get_node("StatsUI/ScoreLabel")
@onready var shields_label: Label = get_parent().get_node("StatsUI/ShieldsLabel")
@onready var distance_label: Label = get_parent().get_node("StatsUI/DistanceLabel")

var current_prompt: Dictionary = {}
var prompts_data: Array = []
var waypoints_data: Array = []
var tiers_data: Array = []

var state: RunState
var manager: ExpeditionManager

var daily: DailyExpedition = null
var daily_active: bool = false

func _ready() -> void:
	# 1. Load data
	waypoints_data = DataLoader.load_waypoints()
	tiers_data = DataLoader.load_tiers()

	var cs = get_node_or_null("/root/ContentService")
	var content_questions = []
	var content_loaded = false
	if cs != null:
		content_loaded = cs.is_loaded()
		content_questions = cs.get_questions()

	if content_loaded and content_questions.size() > 0:
		prompts_data = _convert_content_to_prompts(content_questions)
		daily = DailyExpedition.new()
		var ok = daily.start(prompts_data, _today_string())
		if ok:
			daily_active = true
			_present_daily_question()
		else:
			prompt_label.text = "ERROR: Insufficient content for Daily Expedition."
			return
	elif content_loaded:
		prompts_data = []
		prompt_label.text = "ERROR: No approved content available."
		return
	else:
		prompts_data = DataLoader.load_prompts()
		if prompts_data.size() > 0:
			current_prompt = prompts_data[0]
			prompt_label.text = current_prompt["prompt"]
		else:
			prompt_label.text = "ERROR: Prompt data missing."
			return

	# 2. Initialize State and Manager
	state = RunState.new()
	manager = ExpeditionManager.new(state)

	# 3. Update HUD and focus input
	_update_hud()
	answer_input.grab_focus()

func _today_string() -> String:
	var d = Time.get_date_dict_from_system()
	return "%04d-%02d-%02d" % [d.year, d.month, d.day]

func _present_daily_question() -> void:
	current_prompt = daily.get_current_question()
	if current_prompt.is_empty():
		_complete_daily()
		return
	prompt_label.text = "Q%d/7 (%.0fs): %s" % [daily.current_index + 1, daily.remaining_time, current_prompt["prompt"]]
	answer_input.editable = true
	submit_button.disabled = false
	answer_input.grab_focus()

func _complete_daily() -> void:
	daily_active = false
	daily.is_completed = true
	prompt_label.text = "EXPEDITION COMPLETE! Score: %d" % state.score
	answer_input.editable = false
	submit_button.disabled = true
	answer_input.release_focus()
	_update_hud()

func _process(delta: float) -> void:
	if not daily_active or daily == null:
		return
	var res = daily.tick(delta)
	if daily_active and not current_prompt.is_empty():
		prompt_label.text = "Q%d/7 (%.0fs): %s" % [daily.current_index + 1, daily.remaining_time, current_prompt["prompt"]]
	if res.get("timeout", false):
		_on_daily_timeout()

func _on_daily_timeout() -> void:
	if daily.current_resolved:
		return
	daily.resolve_timeout()
	state.shields -= 1
	state.streak = 0
	if state.shields <= 0:
		state.is_game_over = true
	feedback_label.text = "TIMEOUT! Shields remaining: %d" % state.shields
	feedback_label.modulate = Color(1.0, 0.4, 0.4)
	_update_hud()
	_advance_daily()

func _advance_daily() -> void:
	var ok = daily.advance()
	if not ok or daily.is_completed:
		_complete_daily()
	else:
		_present_daily_question()

func _submit_answer(_new_text: String = "") -> void:
	if daily_active:
		if state.is_game_over or state.is_victory:
			return
		if daily.current_resolved:
			return
		var text = answer_input.text
		var result = manager.submit_answer(text, current_prompt, waypoints_data, tiers_data)
		daily.current_resolved = true
		if result["success"]:
			var entity = result["entity_label"]
			var tier = result["tier"]
			var pts = result["points_awarded"]
			feedback_label.text = "Correct! %s (Tier %d) + %d pts" % [entity, tier, pts]
			feedback_label.modulate = Color(0.5, 1.0, 0.5)
			waypoint_changed.emit(result["new_waypoint"])
			if result["victory"]:
				feedback_label.text += "\nEXPEDITION COMPLETE! Bonus: +%d pts" % result["victory_bonus"]
				feedback_label.modulate = Color(1.0, 0.8, 0.2)
				answer_input.editable = false
				submit_button.disabled = true
				answer_input.release_focus()
		else:
			if result["reason"] == "empty":
				feedback_label.text = "Please type an answer."
				feedback_label.modulate = Color(1.0, 0.8, 0.4)
				daily.current_resolved = false
			else:
				feedback_label.text = "Invalid answer. Shields remaining: %d" % state.shields
				feedback_label.modulate = Color(1.0, 0.4, 0.4)
			if result["game_over"]:
				feedback_label.text = "CRITICAL FAILURE: Shields depleted. Expedition over."
				feedback_label.modulate = Color(1.0, 0.2, 0.2)
				answer_input.editable = false
				submit_button.disabled = true
				answer_input.release_focus()
		_update_hud()
		if answer_input.editable:
			answer_input.clear()
			answer_input.grab_focus()
		# advance after resolution (except empty)
		if result["reason"] != "empty":
			_advance_daily()
		return

	# Legacy single-prompt path
	if state.is_game_over or state.is_victory:
		return

	var text = answer_input.text
	var result = manager.submit_answer(text, current_prompt, waypoints_data, tiers_data)

	if result["success"]:
		var entity = result["entity_label"]
		var tier = result["tier"]
		var pts = result["points_awarded"]
		feedback_label.text = "Correct! %s (Tier %d) + %d pts" % [entity, tier, pts]
		feedback_label.modulate = Color(0.5, 1.0, 0.5)
		waypoint_changed.emit(result["new_waypoint"])
		if result["victory"]:
			feedback_label.text += "\nEXPEDITION COMPLETE! Bonus: +%d pts" % result["victory_bonus"]
			feedback_label.modulate = Color(1.0, 0.8, 0.2)
			answer_input.editable = false
			submit_button.disabled = true
			answer_input.release_focus()
	else:
		if result["reason"] == "empty":
			feedback_label.text = "Please type an answer."
			feedback_label.modulate = Color(1.0, 0.8, 0.4)
		else:
			feedback_label.text = "Invalid answer. Shields remaining: %d" % state.shields
			feedback_label.modulate = Color(1.0, 0.4, 0.4)
		if result["game_over"]:
			feedback_label.text = "CRITICAL FAILURE: Shields depleted. Expedition over."
			feedback_label.modulate = Color(1.0, 0.2, 0.2)
			answer_input.editable = false
			submit_button.disabled = true
			answer_input.release_focus()

	_update_hud()
	if answer_input.editable:
		answer_input.clear()
		answer_input.grab_focus()

func _update_hud() -> void:
	score_label.text = "Score: %d" % state.score
	shields_label.text = "Shields: %d" % state.shields
	distance_label.text = "Dist: %.2f logKm" % state.current_log_km

func _convert_content_to_prompts(content_questions: Array) -> Array:
	var out: Array = []
	for q in content_questions:
		var entities: Array = []
		for a in q.get("answers", []):
			var rarity = a.get("rarity", null)
			var tier = 3
			if rarity != null and rarity.has("tier_level"):
				tier = int(rarity["tier_level"])
			var raw_aliases = a.get("aliases", [])
			var norm_aliases: Array = []
			for al in raw_aliases:
				norm_aliases.append(_normalize(str(al)))
			var entity = {
				"label": a.get("text", ""),
				"norm": _normalize(a.get("text", "")),
				"aliases": norm_aliases,
				"rank": a.get("order", 1),
				"tier": tier,
				"is_gem": a.get("is_gem", false),
			}
			entities.append(entity)
		out.append({
			"id": q.get("id", 0),
			"prompt": q.get("text", ""),
			"entities": entities,
		})
	return out

func _normalize(text: String) -> String:
	var lower = text.to_lower().strip_edges()
	lower = lower.replace(".", "").replace(",", "").replace("!", "").replace("?", "")
	lower = lower.replace("-", " ")
	lower = lower.replace("  ", " ")
	if lower.begins_with("the "):
		lower = lower.substr(4)
	elif lower.begins_with("a "):
		lower = lower.substr(2)
	elif lower.begins_with("an "):
		lower = lower.substr(3)
	return lower.strip_edges()