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

func _ready() -> void:
	# 1. Load data
	prompts_data = DataLoader.load_prompts()
	waypoints_data = DataLoader.load_waypoints()
	tiers_data = DataLoader.load_tiers()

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

func _submit_answer(_new_text: String = "") -> void:
	# Ignore input if the game is already over or won
	if state.is_game_over or state.is_victory:
		return

	var text = answer_input.text
	var result = manager.submit_answer(text, current_prompt, waypoints_data, tiers_data)

	# Process the TurnResult
	if result["success"]:
		var entity = result["entity_label"]
		var tier = result["tier"]
		var pts = result["points_awarded"]
		
		feedback_label.text = "Correct! %s (Tier %d) • +%d pts" % [entity, tier, pts]
		feedback_label.modulate = Color(0.5, 1.0, 0.5) # Green
		
		# Tell the Cockpit to update the floating window label
		waypoint_changed.emit(result["new_waypoint"])
		
		# Check for Victory
		if result["victory"]:
			feedback_label.text += "\nEXPEDITION COMPLETE! Bonus: +%d pts" % result["victory_bonus"]
			feedback_label.modulate = Color(1.0, 0.8, 0.2) # Gold
			answer_input.editable = false
			submit_button.disabled = true
			answer_input.release_focus()
			
	else:
		# Handle Failures
		if result["reason"] == "empty":
			feedback_label.text = "Please type an answer."
			feedback_label.modulate = Color(1.0, 0.8, 0.4) # Yellow
		else:
			feedback_label.text = "Invalid answer. Shields remaining: %d" % state.shields
			feedback_label.modulate = Color(1.0, 0.4, 0.4) # Red

		# Handle Game Over
		if result["game_over"]:
			feedback_label.text = "CRITICAL FAILURE: Shields depleted. Expedition over."
			feedback_label.modulate = Color(1.0, 0.2, 0.2)
			answer_input.editable = false
			submit_button.disabled = true
			answer_input.release_focus()

	# Update HUD and refocus input (if still active)
	_update_hud()
	if answer_input.editable:
		answer_input.clear()
		answer_input.grab_focus()

func _update_hud() -> void:
	score_label.text = "Score: %d" % state.score
	shields_label.text = "Shields: %d" % state.shields
	# Consistent formatting: 2 decimal places + logKm unit
	distance_label.text = "Dist: %.2f logKm" % state.current_log_km