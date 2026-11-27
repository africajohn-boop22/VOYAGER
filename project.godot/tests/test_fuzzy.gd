extends GutTest

# Setup a small mock pool for testing
var test_pool = [
	{"label": "Hydrogen", "norm": "hydrogen", "aliases": ["h"], "rank": 1},
	{"label": "Uranium", "norm": "uranium", "aliases": ["u"], "rank": 92},
	{"label": "Oganesson", "norm": "oganesson", "aliases": ["og"], "rank": 118}
]

func test_exact_match():
	var result = FuzzyMatcher.match("Hydrogen", test_pool)
	assert_not_null(result)
	assert_eq(result["label"], "Hydrogen")

func test_normalization():
	# Tests lowercase, punctuation stripping, and spaces
	var result = FuzzyMatcher.match("  hYdRoGeN!  ", test_pool)
	assert_not_null(result)
	assert_eq(result["label"], "Hydrogen")

func test_alias_match():
	var result = FuzzyMatcher.match("U", test_pool)
	assert_not_null(result)
	assert_eq(result["label"], "Uranium")

func test_typo_tolerance_one_edit():
	# "Uranim" is 6 chars. Budget is 1. Misspelling by dropping the 'u'
	var result = FuzzyMatcher.match("Uranim", test_pool)
	assert_not_null(result)
	assert_eq(result["label"], "Uranium")

func test_typo_tolerance_two_edits():
	# "Oganesson" is 9 chars. Budget is 2. Misspelling two letters
	var result = FuzzyMatcher.match("Oganesxon", test_pool)
	assert_not_null(result)
	assert_eq(result["label"], "Oganesson")

func test_typo_rejection_too_short():
	# "Uranim" is 6 chars. Budget is 1. "Urnxium" is 2 edits. Should fail.
	var result = FuzzyMatcher.match("Urnxium", test_pool)
	assert_null(result)

func test_typo_rejection_too_long():
	# "Oganesson" is 9 chars. Budget is 2. "Oxanexxox" is 3 edits. Should fail.
	var result = FuzzyMatcher.match("Oxanexxox", test_pool)
	assert_null(result)

func test_completely_wrong():
	var result = FuzzyMatcher.match("Banana", test_pool)
	assert_null(result)