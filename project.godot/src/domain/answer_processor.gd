class_name AnswerProcessor
extends RefCounted

# Processes a player's text input against a prompt.
# Returns a standardized Dictionary:
# Success: { "success": true, "entity": Dictionary, "tier": int }
# Failure: { "success": false, "reason": "empty" | "invalid" | "invalid_tier" }
static func process_answer(text: String, prompt: Dictionary) -> Dictionary:
	# 1. Short-circuit empty submissions
	if text.strip_edges().is_empty():
		return { "success": false, "reason": "empty" }
		
	# 2. Extract entities from prompt
	var entities: Array = prompt.get("entities", [])
	
	# 3. Call the existing FuzzyMatcher
	var match_result = FuzzyMatcher.match(text, entities)
	
	# 4. Handle invalid match
	if match_result == null:
		return { "success": false, "reason": "invalid" }
		
	# 5. Calculate Tier (Manual Override or Rank Fallback)
	var tier: int
	
	if match_result.has("tier"):
		# Manual Tier Override
		var explicit_tier = match_result["tier"]
		if typeof(explicit_tier) != TYPE_INT and typeof(explicit_tier) != TYPE_FLOAT:
			return { "success": false, "reason": "invalid_tier" }
			
		var t_int = int(explicit_tier)
		if t_int < 1 or t_int > 5:
			return { "success": false, "reason": "invalid_tier" }
			
		tier = t_int
	else:
		# Existing M2 Rank-Based Fallback
		if not match_result.has("rank"):
			return { "success": false, "reason": "missing_rank" }
		tier = Rarity.calculate_tier(match_result["rank"], entities.size())	
	# 6. Return success
	return {
		"success": true,
		"entity": match_result,
		"tier": tier
	}