class_name Scoring
extends RefCounted

# Base points are 200, 420, 680, 880, 1000.
# Multipliers: 1.25x at streak 2, 1.5x at streak 4, 2.0x at streak 6.
static func calculate_turn_points(base_pts: int, streak: int) -> int:
	var multiplier: float = 1.0
	if streak >= 6:
		multiplier = 2.0
	elif streak >= 4:
		multiplier = 1.5
	elif streak >= 2:
		multiplier = 1.25
		
	return roundi(base_pts * multiplier)

# Victory bonus: 500 base + 250 per remaining shield.
static func calculate_victory_bonus(shields: int) -> int:
	return 500 + (shields * 250)