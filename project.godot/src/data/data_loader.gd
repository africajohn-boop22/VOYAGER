class_name DataLoader
extends RefCounted

# --- Public API ---

static func load_tiers(path: String = "res://data/tiers.json") -> Array:
	var data = _load_json(path)
	if data.is_empty(): return []
	
	if data.size() != 5:
		push_error("DataLoader: tiers.json must contain exactly 5 entries.")
		return []
		
	var expected_fractions = [0.10, 0.14, 0.18, 0.24, 0.30]
	var expected_bases = [200, 420, 680, 880, 1000]
	
	for i in range(5):
		var t = data[i]
		if not _has_keys(t, ["id", "fraction", "base_pts", "name"]):
			return []
		if t["id"] != i + 1:
			push_error("DataLoader: Tier IDs must be 1-5 in order.")
			return []
		if not is_equal_approx(t["fraction"], expected_fractions[i]):
			push_error("DataLoader: Tier %d fraction mismatch." % (i+1))
			return []
		if t["base_pts"] != expected_bases[i]:
			push_error("DataLoader: Tier %d base_pts mismatch." % (i+1))
			return []
			
	return data


static func load_waypoints(path: String = "res://data/waypoints.json") -> Array:
	var data = _load_json(path)
	if data.is_empty(): return []
	
	if data.size() != 6:
		push_error("DataLoader: waypoints.json must contain exactly 6 entries.")
		return []
		
	var expected_ids = ["leo", "moon", "jupiter", "neptune", "proxima", "crab"]
	var last_log_km = -999.0
	
	for i in range(6):
		var wp = data[i]
		if not _has_keys(wp, ["id", "name", "logKm"]):
			return []
		if wp["id"] != expected_ids[i]:
			push_error("DataLoader: Waypoint ID mismatch at index %d." % i)
			return []
		if typeof(wp["name"]) != TYPE_STRING or wp["name"].is_empty():
			push_error("DataLoader: Waypoint name must be a non-empty string.")
			return []
		if typeof(wp["logKm"]) != TYPE_FLOAT and typeof(wp["logKm"]) != TYPE_INT:
			push_error("DataLoader: Waypoint logKm must be numeric.")
			return []
		if wp["logKm"] <= last_log_km:
			push_error("DataLoader: Waypoints must be strictly ascending by logKm.")
			return []
		last_log_km = wp["logKm"]
		
	return data


static func load_prompts(path: String = "res://data/prompts.json") -> Array:
	var data = _load_json(path)
	if data.is_empty(): return []
	
	if data.size() != 1:
		push_error("DataLoader: prompts.json must contain exactly 1 prompt for M2.")
		return []
		
	var prompt = data[0]
	if not _has_keys(prompt, ["id", "prompt", "entities"]):
		return []
		
	var entities = prompt["entities"]
	if entities.size() != 118:
		push_error("DataLoader: Prompt must have exactly 118 entities.")
		return []
		
	var seen_norms = {}
	var seen_ranks = {}
	var all_aliases = {}
	
	for e in entities:
		if not _has_keys(e, ["label", "norm", "aliases", "rank"]):
			return []
			
		var norm = e["norm"]
		var rank = e["rank"]
		var aliases = e["aliases"]
		
		if typeof(norm) != TYPE_STRING or norm.is_empty():
			push_error("DataLoader: Entity norm must be a non-empty string.")
			return []
		if seen_norms.has(norm):
			push_error("DataLoader: Duplicate norm found: " + norm)
			return []
		seen_norms[norm] = true
		
		if typeof(rank) != TYPE_INT and typeof(rank) != TYPE_FLOAT:
			push_error("DataLoader: Entity rank must be a number.")
			return []
		var rank_int = int(rank)
		if rank_int < 1 or rank_int > 118:
			push_error("DataLoader: Rank out of bounds.")
			return []
		if seen_ranks.has(rank_int):
			push_error("DataLoader: Duplicate rank found: %d" % rank_int)
			return []
		seen_ranks[rank_int] = true
		
		if typeof(aliases) != TYPE_ARRAY:
			push_error("DataLoader: Aliases must be an array.")
			return []
		for a in aliases:
			if typeof(a) != TYPE_STRING:
				push_error("DataLoader: Alias must be a string.")
				return []
			if all_aliases.has(a) or seen_norms.has(a):
				push_error("DataLoader: Alias collision found: " + a)
				return []
			all_aliases[a] = true
			
	# Verify ranks are exactly 1 through 118 with no gaps
	for r in range(1, 119):
		if not seen_ranks.has(r):
			push_error("DataLoader: Missing rank %d in prompt." % r)
			return []
			
	# Final alias collision check against all norms
	for a in all_aliases.keys():
		if seen_norms.has(a):
			push_error("DataLoader: Alias collides with norm: " + a)
			return []
			
	return data


# --- Internal Helpers ---

static func _load_json(path: String) -> Array:
	if not FileAccess.file_exists(path):
		push_error("DataLoader: File not found: " + path)
		return []
		
	var file = FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("DataLoader: Could not open file: " + path)
		return []
		
	var text = file.get_as_text()
	var json = JSON.new()
	var err = json.parse(text)
	
	if err != OK:
		push_error("DataLoader: JSON parse error in %s: %s" % [path, json.get_error_message()])
		return []
		
	var data = json.data
	if typeof(data) != TYPE_ARRAY:
		push_error("DataLoader: Root JSON element must be an Array: " + path)
		return []
		
	return data


static func _has_keys(dict: Dictionary, keys: Array) -> bool:
	for k in keys:
		if not dict.has(k):
			push_error("DataLoader: Missing required key '%s' in %s" % [k, dict])
			return false
	return true