extends GutTest

const DailyExpeditionScript = preload("res://src/session/daily_expedition.gd")

func _make_questions(n: int) -> Array:
	var out = []
	for i in range(n):
		out.append({"id": i + 1, "text": "Q%d" % (i + 1), "answers": []})
	return out

func test_select_exactly_seven():
	var qs = _make_questions(10)
	var sel = DailyExpeditionScript.select_questions(qs, "2026-01-01")
	assert_eq(sel.size(), 7, "should select 7")

func test_no_duplicates():
	var qs = _make_questions(10)
	var sel = DailyExpeditionScript.select_questions(qs, "2026-01-01")
	var seen = {}
	for q in sel:
		assert_false(seen.has(q["id"]), "no duplicate")
		seen[q["id"]] = true

func test_deterministic_same_date():
	var qs = _make_questions(10)
	var s1 = DailyExpeditionScript.select_questions(qs, "2026-01-01")
	var s2 = DailyExpeditionScript.select_questions(qs, "2026-01-01")
	assert_eq(s1, s2, "same date same selection")

func test_different_dates():
	var qs = _make_questions(10)
	var s1 = DailyExpeditionScript.select_questions(qs, "2026-01-01")
	var s2 = DailyExpeditionScript.select_questions(qs, "2026-01-02")
	# may occasionally be same but unlikely; check seeds differ via hash
	assert_ne(s1, s2, "different dates differ")

func test_fewer_than_seven_unavailable():
	var qs = _make_questions(5)
	var de = DailyExpeditionScript.new()
	var ok = de.start(qs, "2026-01-01")
	assert_false(ok, "unavailable with <7")
	assert_true(de.is_unavailable, "is_unavailable true")

func test_timer_initial():
	var de = DailyExpeditionScript.new()
	de.start(_make_questions(10), "2026-01-01")
	assert_eq(de.remaining_time, 25.0, "initial 25s")

func test_timer_tick():
	var de = DailyExpeditionScript.new()
	de.start(_make_questions(10), "2026-01-01")
	de.tick(5.0)
	assert_eq(de.remaining_time, 20.0, "countdown")

func test_timer_timeout():
	var de = DailyExpeditionScript.new()
	de.start(_make_questions(10), "2026-01-01")
	var res = de.tick(30.0)
	assert_true(res["timeout"], "timeout after 25s")
	assert_eq(de.remaining_time, 0.0, "remaining 0")

func test_answer_timeout_race():
	var de = DailyExpeditionScript.new()
	de.start(_make_questions(10), "2026-01-01")
	var q = de.get_current_question()
	# submit answer first
	var r = de.submit_answer("anything", q)
	# timeout should not resolve again
	var t = de.tick(30.0)
	assert_false(t["timeout"], "no timeout after resolved")

func test_advance():
	var de = DailyExpeditionScript.new()
	de.start(_make_questions(10), "2026-01-01")
	var q = de.get_current_question()
	de.submit_answer("x", q)
	var ok = de.advance()
	assert_true(ok, "advance ok")
	assert_eq(de.remaining_time, 25.0, "timer reset")

func test_double_advance_prevented():
	var de = DailyExpeditionScript.new()
	de.start(_make_questions(10), "2026-01-01")
	var q = de.get_current_question()
	de.submit_answer("x", q)
	de.advance()
	var ok = de.advance()
	assert_false(ok, "double advance prevented")

func test_completion_after_seven():
	var de = DailyExpeditionScript.new()
	de.start(_make_questions(10), "2026-01-01")
	for i in range(7):
		var q = de.get_current_question()
		de.submit_answer("x", q)
		de.advance()
	assert_true(de.is_completed, "completed after 7")

func test_restart():
	var de = DailyExpeditionScript.new()
	de.start(_make_questions(10), "2026-01-01")
	var q = de.get_current_question()
	de.submit_answer("x", q)
	de.restart(_make_questions(10), "2026-01-01")
	assert_eq(de.current_index, 0, "restart index 0")
	assert_false(de.is_completed, "not completed")

func test_progress():
	var de = DailyExpeditionScript.new()
	de.start(_make_questions(10), "2026-01-01")
	var p = de.get_progress()
	assert_eq(p["total"], 7, "total 7")
	assert_eq(p["current"], 1, "current 1")