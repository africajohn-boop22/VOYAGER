class_name FuzzyMatcher
extends RefCounted

# Returns a Dictionary (the matched entity) or null if no match is found.
static func match(input: String, pool: Array) -> Variant:
	var norm_input = _normalize(input)
	if norm_input.is_empty():
		return null
		
	for entity in pool:
		if entity["norm"] == norm_input:
			return entity
		if entity["aliases"].has(norm_input):
			return entity
			
	# If no exact match, try typo tolerance
	var budget = _get_typo_budget(norm_input.length())
	if budget > 0:
		for entity in pool:
			if _levenshtein(norm_input, entity["norm"]) <= budget:
				return entity
				
	return null


# Converts input to lowercase, strips punctuation, and removes articles.
static func _normalize(text: String) -> String:
	var lower = text.to_lower().strip_edges()
	
	# Strip simple punctuation
	lower = lower.replace(".", "").replace(",", "").replace("!", "").replace("?", "")
	lower = lower.replace("-", " ")
	
	# Collapse multiple spaces into one
	lower = lower.replace("  ", " ")
	
	# Remove articles at the beginning
	if lower.begins_with("the "):
		lower = lower.substr(4)
	elif lower.begins_with("a "):
		lower = lower.substr(2)
	elif lower.begins_with("an "):
		lower = lower.substr(3)
		
	return lower.strip_edges()


static func _get_typo_budget(length: int) -> int:
	if length < 4:
		return 0
	elif length <= 7:
		return 1
	else:
		return 2


# Standard Levenshtein distance algorithm
static func _levenshtein(s1: String, s2: String) -> int:
	var len1 = s1.length()
	var len2 = s2.length()
	
	if len1 == 0: return len2
	if len2 == 0: return len1
	
	# Create a 2D array matrix
	var matrix = []
	for i in range(len1 + 1):
		var row = []
		row.resize(len2 + 1)
		matrix.append(row)
		
	for i in range(len1 + 1):
		matrix[i][0] = i
	for j in range(len2 + 1):
		matrix[0][j] = j
		
	for i in range(1, len1 + 1):
		for j in range(1, len2 + 1):
			var cost = 0 if s1[i-1] == s2[j-1] else 1
			matrix[i][j] = min(
				matrix[i-1][j] + 1,       # Deletion
				matrix[i][j-1] + 1,       # Insertion
				matrix[i-1][j-1] + cost   # Substitution
			)
			
	return matrix[len1][len2]