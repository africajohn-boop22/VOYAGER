extends GutTest

const ContentServiceScript = preload("res://src/content/content_service.gd")

func test_no_content_returns_empty():
	var svc = ContentServiceScript.new()
	assert_eq(svc.get_questions().size(), 0)
	assert_false(svc.has_content())

func test_load_content_empty_dir():
	var svc = ContentServiceScript.new()
	var ok = svc.load_content("user://no_such_dir")
	assert_false(ok)
	assert_eq(svc.get_questions().size(), 0)