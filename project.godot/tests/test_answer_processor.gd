extends GutTest

# We use a small mock prompt with 5 entities to make the math easy to verify.
var test_prompt = {
	"id": "test",
	"prompt": "test prompt",
	"entities": [
		{"label": "Alpha", "norm": "alpha", "aliases": ["a"], "rank": 1},
		{"label": "Beta", "norm": "beta", "aliases": ["b"], "rank": 2},
		{"label": "Gamma", "norm": "gamma", "aliases": ["g"], "rank": 3},
		{"label": "Delta", "norm": "delta", "aliases": ["d"], "rank": 4},
		{"label": "Oganesson", "norm": "oganesson", "aliases": ["og"], "rank": 5}
	]
}

func test_valid_exact_answer():
	var result = AnswerProcessor.process_answer("Alpha", test_prompt)
	assert_true(result["success"])
	assert_eq(result["entity"]["label"], "Alpha")
	assert_eq(result["tier"], 1) # Rank 1 out of 5: (1-1)/5 = 0.0 -> Tier 1

func test_valid_typo_answer():
	# "Oganesxon" is 1 typo away from "Oganesson"
	var result = AnswerProcessor.process_answer("Oganesxon", test_prompt)
	assert_true(result["success"])
	assert_eq(result["entity"]["label"], "Oganesson")
	assert_eq(result["tier"], 4) # Rank 5 out of 5: (5-1)/5 = 0.80 -> Tier 4 (< 0.90)

func test_invalid_answer():
	var result = AnswerProcessor.process_answer("Banana", test_prompt)
	assert_false(result["success"])
	assert_eq(result["reason"], "invalid")

func test_empty_answer():
	var result = AnswerProcessor.process_answer("   ", test_prompt)
	assert_false(result["success"])
	assert_eq(result["reason"], "empty")

# --- New Manual Tier Tests ---

func test_manual_tier_override():
	# Create a mock prompt where the entity explicitly has a tier
	var mock_prompt = {
		"entities": [
			{ "label": "Test", "norm": "test", "aliases": [], "tier": 4, "rank": 1 }
		]
	}
	
	# Rank 1 out of 1 would normally be Tier 1. But explicit tier is 4.
	var result = AnswerProcessor.process_answer("Test", mock_prompt)
	assert_true(result["success"])
	assert_eq(result["tier"], 4, "Should use manually assigned tier")

func test_manual_tier_invalid_out_of_bounds():
	var mock_prompt = {
		"entities": [
			{ "label": "Test", "norm": "test", "aliases": [], "tier": 6, "rank": 1 }
		]
	}
	
	var result = AnswerProcessor.process_answer("Test", mock_prompt)
	assert_false(result["success"])
	assert_eq(result["reason"], "invalid_tier")

func test_manual_tier_missing_rank_fallback():
	# If an entity has a "tier", it should NOT need a "rank"
	var mock_prompt = {
		"entities": [
			{ "label": "Test", "norm": "test", "aliases": [], "tier": 2 }
		]
	}
	
	var result = AnswerProcessor.process_answer("Test", mock_prompt)
	assert_true(result["success"])
	assert_eq(result["tier"], 2)