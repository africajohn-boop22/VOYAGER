extends GutTest

# We test the real data first.
func test_load_real_tiers():
	var tiers = DataLoader.load_tiers()
	assert_eq(tiers.size(), 5, "Should load exactly 5 tiers")
	assert_eq(tiers[0]["name"], "Common", "First tier should be Common")
	assert_eq(tiers[4]["fraction"], 0.30, "OIM fraction should be 0.30")

func test_load_real_waypoints():
	var wps = DataLoader.load_waypoints()
	assert_eq(wps.size(), 6, "Should load exactly 6 waypoints")
	assert_eq(wps[0]["id"], "leo", "First waypoint is LEO")
	assert_eq(wps[5]["id"], "crab", "Last waypoint is Crab Nebula")

func test_load_real_prompts():
	var prompts = DataLoader.load_prompts()
	assert_eq(prompts.size(), 1, "Should load exactly 1 prompt")
	
	var entities = prompts[0]["entities"]
	assert_eq(entities.size(), 118, "Should load all 118 elements")
	
	# Verify a known first and last element
	assert_eq(entities[0]["label"], "Hydrogen", "First element is Hydrogen")
	assert_eq(entities[117]["label"], "Oganesson", "Last element is Oganesson")

# We test validation by creating fake JSON files in user:// 
func test_invalid_tiers_rejected():
	var path = "user://bad_tiers.json"
	var file = FileAccess.open(path, FileAccess.WRITE)
	file.store_string('[{"id": 1}]') # Missing fields, wrong size
	file.close()
	
	var result = DataLoader.load_tiers(path)
	
	# Handle the expected error so GUT doesn't fail the test
	assert_push_error("tiers.json must contain exactly 5 entries")
	
	assert_eq(result.size(), 0, "Should reject malformed tier data")


func test_alias_collision_rejected():
	var path = "user://bad_aliases.json"
	var file = FileAccess.open(path, FileAccess.WRITE)
	
	# Generate 118 valid entities, but force a collision at the end
	var entities = []
	for i in range(1, 119):
		var norm = "norm_%d" % i
		var aliases = ["alias_%d" % i]
		
		# Force a collision by giving element 118 the alias of element 1
		if i == 118:
			aliases = ["alias_1"] 
			
		entities.append({"label": "Label %d" % i, "norm": norm, "aliases": aliases, "rank": i})
		
	var bad_data = [{
		"id": "test", "prompt": "test", "entities": entities
	}]
	file.store_string(JSON.stringify(bad_data))
	file.close()
	
	var result = DataLoader.load_prompts(path)
	
	# Handle the expected error
	assert_push_error("Alias collision found: alias_1")
	
	assert_eq(result.size(), 0, "Should reject alias collisions")
