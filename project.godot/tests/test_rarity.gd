extends GutTest

func test_single_entity_pool():
	assert_eq(Rarity.calculate_tier(1, 1), 1, "A pool of 1 must be Common")

func test_boundary_common():
	# 25/118 = 21.18% -> Tier 1
	assert_eq(Rarity.calculate_tier(26, 118), 1)
	# 26/118 = 22.03% -> Tier 2
	assert_eq(Rarity.calculate_tier(27, 118), 2)

func test_boundary_uncommon():
	# 56/118 = 47.45% -> Tier 2
	assert_eq(Rarity.calculate_tier(57, 118), 2)
	# 57/118 = 48.30% -> Tier 3
	assert_eq(Rarity.calculate_tier(58, 118), 3)

func test_boundary_rare():
	# 84/118 = 71.18% -> Tier 3
	assert_eq(Rarity.calculate_tier(85, 118), 3)
	# 85/118 = 72.03% -> Tier 4
	assert_eq(Rarity.calculate_tier(86, 118), 4)

func test_boundary_deep_cut():
	# 106/118 = 89.83% -> Tier 4
	assert_eq(Rarity.calculate_tier(107, 118), 4)
	# 107/118 = 90.67% -> Tier 5
	assert_eq(Rarity.calculate_tier(108, 118), 5)

func test_bottom_tier():
	# 118/118 = 100% -> Tier 5
	assert_eq(Rarity.calculate_tier(118, 118), 5)