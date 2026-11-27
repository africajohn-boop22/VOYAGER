class_name Rarity
extends RefCounted

# Calculates the tier (1-5) based on rank and pool size.
# Formula: percentile = (rank - 1) / pool_size
# Rank 1 is the most popular answer.
static func calculate_tier(rank: int, pool_size: int) -> int:
	if pool_size <= 1:
		return 1
		
	# We use float division to get the exact percentage
	var percentile: float = float(rank - 1) / float(pool_size)
	
	if percentile < 0.22:
		return 1
	elif percentile < 0.48:
		return 2
	elif percentile < 0.72:
		return 3
	elif percentile < 0.90:
		return 4
	else:
		return 5