extends Node
## Main scene root. Owns the current screen and swaps it into ScreenHost.

const START_SCREEN := preload("res://screens/start_screen.tscn")
const COCKPIT := preload("res://cockpit/Cockpit.tscn")

@onready var _screen_host: Control = $ScreenHost
var _current_screen: Control = null


func _ready() -> void:
	show_start_screen()


func show_start_screen() -> void:
	_swap_screen(START_SCREEN)
	# Connect the start screen's signal to our router
	_current_screen.start_requested.connect(_on_start_requested)


func _swap_screen(scene: PackedScene) -> void:
	if _current_screen != null:
		_current_screen.queue_free()

	_current_screen = scene.instantiate() as Control
	_screen_host.add_child(_current_screen)


func _on_start_requested() -> void:
	_swap_screen(COCKPIT)
	# Connect the cockpit's signal to our router
	_current_screen.exit_requested.connect(show_start_screen)