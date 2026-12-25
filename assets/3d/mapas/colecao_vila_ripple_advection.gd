extends RefCounted
## Bounded cosmetic transport of a wave centre by a supplied surface flow.
## Positions and velocities are in metres and metres per second.
## The caller owns the water simulation and must revalidate the footprint.
const MAX_FLOW := .65
const MAX_OFFSET := .18
const MAX_STEP := 1.0/60.0
const MAX_SUBSTEPS := 12
const RESPONSE := 9.0

var origin := Vector2.ZERO
var offset := Vector2.ZERO
var velocity := Vector2.ZERO
var time_debt := 0.0
var blocked := false

func reset(at: Vector2) -> void:
	origin = at
	offset = Vector2.ZERO
	velocity = Vector2.ZERO
	time_debt = 0.0
	blocked = false

func advance(delta: float, flow_at: Callable, can_move: Callable) -> Vector2:
	if not is_finite(delta) or delta <= 0.0 or not flow_at.is_valid() or not can_move.is_valid():
		return origin+offset
	# Bound catch-up work; cosmetic motion never needs unbounded time debt.
	time_debt = minf(time_debt+delta,MAX_STEP*MAX_SUBSTEPS)
	var steps := 0
	while time_debt+0.000001 >= MAX_STEP and steps < MAX_SUBSTEPS:
		var here := origin+offset
		var supplied: Variant = flow_at.call(here)
		var flow := Vector2.ZERO
		if supplied is Vector2 and supplied.is_finite():
			flow = supplied.limit_length(MAX_FLOW)
		velocity = velocity.lerp(flow,1.0-exp(-RESPONSE*MAX_STEP))
		var next_offset := (offset+velocity*MAX_STEP).limit_length(MAX_OFFSET)
		var next := origin+next_offset
		# Check midpoint and endpoint so small dry gaps cannot be skipped.
		blocked = not bool(can_move.call(here.lerp(next,.5))) or not bool(can_move.call(next))
		if blocked:
			velocity = Vector2.ZERO
		else:
			offset = next_offset
		time_debt = maxf(0.0,time_debt-MAX_STEP)
		steps += 1
	return origin+offset
