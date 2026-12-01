class_name ContentLoader
extends RefCounted

const SUPPORTED_FORMAT_VERSION := "1.0"

# --- Public API ---

static func load_manifest(path: String = "res://content/manifest.json") -> Dictionary:
	var data = _load_json_dict(path)
	if data.is_empty():
		return {}
	if not data.has("format_version"):
		return {}
	if data["format_version"] != SUPPORTED_FORMAT_VERSION:
		return {}
	return data

static func load_questions(path: String = "res://content/questions.json") -> Array:
	var data = _load_json_dict(path)
	if data.is_empty():
		return []
	if not data.has("questions"):
		return []
	var questions = data["questions"]
	if typeof(questions) != TYPE_ARRAY:
		return []
	# validate
	if not _validate_questions(questions):
		return []
	return questions

static func load_content(content_dir: String = "res://content") -> Dictionary:
	var manifest = load_manifest(content_dir + "/manifest.json")
	if manifest.is_empty():
		return {}
	var questions = load_questions(content_dir + "/questions.json")
	if questions.is_empty() and manifest.get("question_count", 0) > 0:
		return {}
	# verify checksum if present
	var content_path = content_dir + "/questions.json"
	if FileAccess.file_exists(content_path) and manifest.has("content_checksum"):
		var text = FileAccess.get_file_as_string(content_path)
		var computed = _sha256(text)
		if computed != manifest["content_checksum"]:
			return {}
	return {"manifest": manifest, "questions": questions}

static func get_question(questions: Array, question_id: int) -> Dictionary:
	for q in questions:
		if q.get("id") == question_id:
			return q
	return {}

static func get_answers(question: Dictionary) -> Array:
	if not question.has("answers"):
		return []
	return question["answers"]

static func get_gem(question: Dictionary) -> Dictionary:
	for a in get_answers(question):
		if a.get("is_gem", false):
			return a
	return {}

# --- Internal helpers ---

static func _validate_questions(questions: Array) -> bool:
	var seen_q := {}
	var seen_a := {}
	for q in questions:
		if not _has_keys(q, ["id", "text", "answers"]):
			return false
		var qid = q["id"]
		if seen_q.has(qid):
			return false
		seen_q[qid] = true
		var answers = q["answers"]
		if typeof(answers) != TYPE_ARRAY:
			return false
		var seen_order := {}
		for a in answers:
			if not _has_keys(a, ["id", "text"]):
				return false
			var aid = a["id"]
			if seen_a.has(aid):
				return false
			seen_a[aid] = true
			if a.has("order"):
				var o = a["order"]
				if seen_order.has(o):
					return false
				seen_order[o] = true
	return true

static func _load_json_dict(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var file = FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var text = file.get_as_text()
	var json = JSON.new()
	var err = json.parse(text)
	if err != OK:
		return {}
	var data = json.data
	if typeof(data) != TYPE_DICTIONARY:
		return {}
	return data

static func _has_keys(dict: Dictionary, keys: Array) -> bool:
	for k in keys:
		if not dict.has(k):
			return false
	return true

static func _sha256(text: String) -> String:
	var ctx = HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(text.to_utf8_buffer())
	var res = ctx.finish()
	return res.hex_encode()