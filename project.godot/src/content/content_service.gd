extends Node
## Application-wide content service. Loads approved offline export if present.

const ContentLoader = preload("res://src/content/content_loader.gd")

var _loaded: Dictionary = {}
var _questions: Array = []
var _loaded_flag: bool = false

func _ready() -> void:
	load_content()

func load_content(content_dir: String = "res://content") -> bool:
	var result = ContentLoader.load_content(content_dir)
	_loaded_flag = true
	if result.is_empty():
		_loaded = {}
		_questions = []
		return false
	_loaded = result
	_questions = result.get("questions", [])
	return true

func is_loaded() -> bool:
	return _loaded_flag

func get_questions() -> Array:
	return _questions

func get_question(question_id: int) -> Dictionary:
	return ContentLoader.get_question(_questions, question_id)

func has_content() -> bool:
	return not _questions.is_empty()

func reload(content_dir: String = "res://content") -> bool:
	var prev = _questions.duplicate(true)
	var ok = load_content(content_dir)
	if not ok:
		_questions = prev
		return false
	return true