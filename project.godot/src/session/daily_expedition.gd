class_name DailyExpedition
extends RefCounted

const QUESTION_COUNT := 7
const QUESTION_TIME := 25.0

var selected_questions: Array = []
var current_index: int = 0
var remaining_time: float = QUESTION_TIME
var is_completed: bool = false
var is_unavailable: bool = false
var current_resolved: bool = false
var date_string: String = ""

static func select_questions(all_questions: Array, date_string: String) -> Array:
	if all_questions.size() < QUESTION_COUNT:
		return []
	var rng = RandomNumberGenerator.new()
	rng.seed = hash(date_string)
	var shuffled = all_questions.duplicate()
	for i in range(shuffled.size() - 1, 0, -1):
		var j = rng.randi_range(0, i)
		var tmp = shuffled[i]
		shuffled[i] = shuffled[j]
		shuffled[j] = tmp
	return shuffled.slice(0, QUESTION_COUNT)

func start(all_questions: Array, date_string: String) -> bool:
	self.date_string = date_string
	selected_questions = select_questions(all_questions, date_string)
	if selected_questions.is_empty():
		is_unavailable = true
		is_completed = false
		return false
	is_unavailable = false
	is_completed = false
	current_index = 0
	remaining_time = QUESTION_TIME
	current_resolved = false
	return true

func get_current_question() -> Dictionary:
	if is_unavailable or is_completed:
		return {}
	if current_index >= selected_questions.size():
		return {}
	return selected_questions[current_index]

func tick(delta: float) -> Dictionary:
	if is_unavailable or is_completed or current_resolved:
		return {"timeout": false}
	remaining_time -= delta
	if remaining_time <= 0.0:
		remaining_time = 0.0
		current_resolved = true
		return {"timeout": true}
	return {"timeout": false}

func submit_answer(text: String, prompt: Dictionary) -> Dictionary:
	if is_unavailable or is_completed:
		return {"success": false, "reason": "unavailable"}
	if current_resolved:
		return {"success": false, "reason": "already_resolved"}
	var result = AnswerProcessor.process_answer(text, prompt)
	current_resolved = true
	return result

func resolve_timeout() -> void:
	if not current_resolved:
		current_resolved = true
		remaining_time = 0.0

func advance() -> bool:
	if is_unavailable or is_completed:
		return false
	if not current_resolved:
		return false
	if current_index + 1 >= selected_questions.size():
		is_completed = true
		return true
	current_index += 1
	remaining_time = QUESTION_TIME
	current_resolved = false
	return true

func restart(all_questions: Array, date_string: String) -> bool:
	return start(all_questions, date_string)

func get_progress() -> Dictionary:
	return {
		"current": current_index + 1,
		"total": selected_questions.size(),
		"remaining_time": remaining_time,
		"completed": is_completed,
		"unavailable": is_unavailable,
	}