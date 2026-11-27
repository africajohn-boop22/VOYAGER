class_name RunState
extends RefCounted

# Pure data holder for the current expedition.
# No logic, no UI dependencies.

var current_log_km: float = 2.61  # Starts at LEO
var jump_index: int = 0
var score: int = 0
var streak: int = 0
var shields: int = 3
var is_game_over: bool = false
var is_victory: bool = false  # <-- NEW

func _init(leokm: float = 2.61, start_shields: int = 3) -> void:
	current_log_km = leokm
	shields = start_shields