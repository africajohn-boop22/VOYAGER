extends GutTest

func test_prototype_questions_structure():
	var path = "res://data/prototype_questions.json"
	assert_true(FileAccess.file_exists(path), "File exists")
	
	var file = FileAccess.open(path, FileAccess.READ)
	var text = file.get_as_text()
	var json = JSON.new()
	var err = json.parse(text)
	
	assert_eq(err, OK, "JSON parses cleanly")
	if err != OK:
		return
		
	var data = json.data
	assert_eq(typeof(data), TYPE_ARRAY, "Root is an array")
	assert_eq(data.size(), 16, "Has exactly 16 questions")
	
	var q_ids = {}
	
	for q in data:
		assert_true(q.has("id"), "Question has an id")
		assert_false(q_ids.has(q["id"]), "Unique question id: " + str(q["id"]))
		q_ids[q["id"]] = true
		
		assert_true(q.has("family"), "Question has a family")
		assert_true(q.has("prompt"), "Question has a prompt")
		assert_true(q.has("entities"), "Question has entities")
		assert_gt(q["entities"].size(), 0, "Entities array is not empty")
		
		var norms = {}
		var ranks = {}
		var all_aliases = {}
		
		for e in q["entities"]:
			assert_true(e.has("label"), "Entity has label")
			assert_true(e.has("norm"), "Entity has norm")
			assert_true(e.has("aliases"), "Entity has aliases")
			assert_true(e.has("tier"), "Entity has tier")
			assert_true(e.has("rank"), "Entity has rank")
			
			var n = e["norm"]
			var r = int(e["rank"])
			var t = int(e["tier"])
			
			assert_false(norms.has(n), "Unique norm in " + q["id"] + ": " + n)
			norms[n] = true
			
			assert_false(ranks.has(r), "Unique rank in " + q["id"] + ": " + str(r))
			ranks[r] = true
			
			assert_true(t >= 1 and t <= 5, "Tier is 1-5 for " + n)
			
			for a in e["aliases"]:
				assert_false(all_aliases.has(a), "No duplicate alias in " + q["id"] + ": " + a)
				all_aliases[a] = true
				
		# Cross check aliases and norms to ensure no collisions
		for a in all_aliases:
			assert_false(norms.has(a), "Alias does not collide with norm in " + q["id"] + ": " + a)