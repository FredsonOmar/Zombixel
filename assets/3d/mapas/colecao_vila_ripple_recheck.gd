extends RefCounted
## Budgeted, conservative recheck of an existing cosmetic ripple footprint.
## A dry sample contracts the affected sector; newly wet ground never extends
## an existing wave. The caller supplies current water and residency checks.

var caps := PackedFloat32Array()
var center := Vector2.ZERO
var spacing := .025
var sector := 0
var ray := 0
var radial_step := 1
var samples := 0
var complete := true

func begin(previous: PackedFloat32Array, origin: Vector2, sample_spacing := .025) -> void:
	caps = previous.duplicate()
	center = origin
	spacing = maxf(.001, sample_spacing)
	sector = 0
	ray = 0
	radial_step = 1
	samples = 0
	complete = caps.is_empty()

func _next_ray() -> void:
	radial_step = 1
	ray += 1
	if ray == 3:
		ray = 0
		sector += 1
		complete = sector >= caps.size()

## Returns the number of water samples consumed, never more than budget.
## Read caps after each slice; a newly discovered dry bank is applied immediately.
func advance(is_wet: Callable, budget: int) -> int:
	if complete or budget <= 0 or not is_wet.is_valid():
		return 0
	var consumed := 0
	while not complete and consumed < budget:
		var cap := float(caps[sector])
		if cap < spacing:
			_next_ray()
			continue
		var angle := TAU * (float(sector) + .5 * float(ray)) / float(caps.size())
		var radius := minf(float(radial_step) * spacing, cap)
		var point := center + Vector2(cos(angle), sin(angle)) * radius
		consumed += 1
		samples += 1
		if not bool(is_wet.call(point)):
			caps[sector] = minf(cap, float(radial_step - 1) * spacing)
			_next_ray()
		elif radius >= cap - .000001:
			_next_ray()
		else:
			radial_step += 1
	return consumed
