extends GutTest

# Base points by tier (no streak)
func test_base_points():
	assert_eq(Scoring.calculate_turn_points(200, 1), 200)
	assert_eq(Scoring.calculate_turn_points(420, 1), 420)
	assert_eq(Scoring.calculate_turn_points(680, 1), 680)
	assert_eq(Scoring.calculate_turn_points(880, 1), 880)
	assert_eq(Scoring.calculate_turn_points(1000, 1), 1000)

# Streak boundaries (base 200)
func test_streak_0():
	assert_eq(Scoring.calculate_turn_points(200, 0), 200)

func test_streak_1():
	assert_eq(Scoring.calculate_turn_points(200, 1), 200)

func test_streak_2():
	assert_eq(Scoring.calculate_turn_points(200, 2), 250) # 1.25x

func test_streak_3():
	assert_eq(Scoring.calculate_turn_points(200, 3), 250) # 1.25x

func test_streak_4():
	assert_eq(Scoring.calculate_turn_points(200, 4), 300) # 1.5x

func test_streak_5():
	assert_eq(Scoring.calculate_turn_points(200, 5), 300) # 1.5x

func test_streak_6():
	assert_eq(Scoring.calculate_turn_points(200, 6), 400) # 2.0x

func test_streak_high():
	assert_eq(Scoring.calculate_turn_points(200, 10), 400) # Caps at 2.0x

# Victory bonus
func test_victory_zero_shields():
	assert_eq(Scoring.calculate_victory_bonus(0), 500)

func test_victory_full_shields():
	assert_eq(Scoring.calculate_victory_bonus(3), 1250)