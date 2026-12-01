extends GutTest

const ContentLoader = preload("res://src/content/content_loader.gd")

func test_load_manifest_missing():
	var m = ContentLoader.load_manifest("user://no_manifest.json")
	assert_true(m.is_empty(), "missing manifest returns empty")

func test_load_questions_missing():
	var q = ContentLoader.load_questions("user://no_questions.json")
	assert_eq(q.size(), 0, "missing questions returns empty")

func test_valid_manifest_and_questions():
	var manifest_text = '{"format_version":"1.0","question_count":1,"content_checksum":"%s"}'
	var content_text = '{"format_version":"1.0","questions":[{"id":1,"text":"Q?","answers":[{"id":1,"text":"A"}]}]}'
	var checksum = _sha256(content_text)
	manifest_text = manifest_text % checksum
	var mf = FileAccess.open("user://manifest.json", FileAccess.WRITE)
	mf.store_string(manifest_text)
	mf.close()
	var cf = FileAccess.open("user://questions.json", FileAccess.WRITE)
	cf.store_string(content_text)
	cf.close()
	var loaded = ContentLoader.load_content("user://")
	assert_false(loaded.is_empty(), "content should load")
	assert_eq(loaded["questions"].size(), 1, "one question")

func test_checksum_mismatch():
	var content_text = '{"format_version":"1.0","questions":[{"id":1,"text":"Q?","answers":[{"id":1,"text":"A"}]}]}'
	var mf = FileAccess.open("user://manifest.json", FileAccess.WRITE)
	mf.store_string('{"format_version":"1.0","content_checksum":"deadbeef"}')
	mf.close()
	var cf = FileAccess.open("user://questions.json", FileAccess.WRITE)
	cf.store_string(content_text)
	cf.close()
	var loaded = ContentLoader.load_content("user://")
	assert_true(loaded.is_empty(), "checksum mismatch should fail")

func test_duplicate_question_id_rejected():
	var text = '{"format_version":"1.0","questions":[{"id":1,"text":"Q?","answers":[]},{"id":1,"text":"Q2?","answers":[]}]}'
	var f = FileAccess.open("user://questions.json", FileAccess.WRITE)
	f.store_string(text)
	f.close()
	var q = ContentLoader.load_questions("user://questions.json")
	assert_eq(q.size(), 0, "duplicate question id rejected")

func test_get_question_and_answers():
	var questions = [{"id": 5, "text": "Q?", "answers": [{"id": 1, "text": "A"}]}]
	var q = ContentLoader.get_question(questions, 5)
	assert_eq(q["text"], "Q?")
	var answers = ContentLoader.get_answers(q)
	assert_eq(answers.size(), 1)

func test_unsupported_version():
	var f = FileAccess.open("user://manifest.json", FileAccess.WRITE)
	f.store_string('{"format_version":"2.0"}')
	f.close()
	var m = ContentLoader.load_manifest("user://manifest.json")
	assert_true(m.is_empty(), "unsupported version rejected")

func _sha256(text: String) -> String:
	var ctx = HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(text.to_utf8_buffer())
	return ctx.finish().hex_encode()