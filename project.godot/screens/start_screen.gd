extends Control
## Placeholder start screen for M0.
## Announces intent via signal so Main can transition screens in M1+.
## Contains no gameplay logic and does not reference any other system.

signal start_requested


func _on_start_button_pressed() -> void:
	start_requested.emit()