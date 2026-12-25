extends RefCounted
## Lumped storage and discharge model. Volumes in m³, time in seconds.
## A monotone, piecewise-linear storage curve is sampled from the local grid.
var stages := PackedFloat64Array()
var volumes := PackedFloat64Array()
var volume := 0.0
var initial_volume := 0.0
var inlet_total := 0.0
var rain_total := 0.0
var outlet_total := 0.0
var overflow_total := 0.0
var elapsed := 0.0
var last_outlet := 0.0
var last_overflow := 0.0
const CATCHMENT := 180.0
const RUNOFF := 0.65
const OUTLET_CREST := -0.08
const OUTLET_COEFFICIENT := 2.8

func _init(levels: PackedFloat64Array,storage: PackedFloat64Array,offset: float=0.0) -> void:
	assert(levels.size()==storage.size() and levels.size()>=2)
	stages=levels.duplicate()
	volumes=storage.duplicate()
	for i in range(1,stages.size()):
		assert(stages[i]>stages[i-1] and volumes[i]>volumes[i-1])
	volume=storage_at(offset)
	initial_volume=volume

func storage_at(offset: float) -> float:
	var h:=clampf(offset,stages[0],stages[-1])
	for i in range(1,stages.size()):
		if h<=stages[i]:
			return lerpf(volumes[i-1],volumes[i],inverse_lerp(stages[i-1],stages[i],h))
	return volumes[-1]

func stage() -> float:
	for i in range(1,volumes.size()):
		if volume<=volumes[i]:
			return lerpf(stages[i-1],stages[i],inverse_lerp(volumes[i-1],volumes[i],volume))
	return stages[-1]

func advance(dt: float,inlet_m3s: float,rain_mm_h: float,outlet_gate: float=1.0) -> void:
	dt=maxf(dt,0.0)
	var input:=maxf(inlet_m3s,0.0)*dt
	var rainfall:=maxf(rain_mm_h,0.0)/3600000.0*CATCHMENT*RUNOFF*dt
	var head:=maxf(0.0,stage()-OUTLET_CREST)
	var requested:=OUTLET_COEFFICIENT*pow(head,1.5)*clampf(outlet_gate,0.0,1.0)*dt
	var available:=maxf(0.0,volume+input+rainfall-volumes[0])
	var drained:=minf(requested,available)
	volume+=input+rainfall-drained
	var spill:=maxf(0.0,volume-volumes[-1])
	volume-=spill
	inlet_total+=input
	rain_total+=rainfall
	outlet_total+=drained
	overflow_total+=spill
	elapsed+=dt
	last_outlet=drained/maxf(dt,0.000001)
	last_overflow=spill/maxf(dt,0.000001)

func diagnostics() -> Dictionary:
	return {"time_s":elapsed,"stage_m":stage(),"volume_m3":volume,"inlet_m3":inlet_total,"rain_m3":rain_total,"outlet_m3":outlet_total,"overflow_m3":overflow_total,"balance_error_m3":volume-(initial_volume+inlet_total+rain_total-outlet_total-overflow_total)}
