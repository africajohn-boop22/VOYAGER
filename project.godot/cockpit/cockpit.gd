extends Control
## Root node for the first-person cockpit.

signal exit_requested

@onready var waypoint_status_label: Label = $GameplayHUD/WaypointStatusLabel
@onready var console_ui = $GameplayHUD/ConsoleUI

func _ready() -> void:
	# We will connect to the ConsoleController's signal in Stage 3.
	# For now, just ensure the label is empty.
	waypoint_status_label.text = ""

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause_game"):
		exit_requested.emit()
		get_viewport().set_input_as_handled()

# This function will be called by the ConsoleController via a signal in Stage 3.
func update_waypoint_status(waypoint: Dictionary) -> void:
	if waypoint.is_empty():
		waypoint_status_label.text = ""
	else:
		# Format: "Destination: Jupiter — 8.89 logKm"
		# Note: We are using the raw logKm value here for consistency.
		waypoint_status_label.text = "Destination: %s — %.2f logKm" % [waypoint["name"], waypoint["logKm"]]
