extends RefCounted
## Resolution only: never reuse stale reflection cameras or object poses.
const FACTORS: Array[float]=[1.0,0.80,0.65]
var enabled:=true
var tier:=0
var elapsed:=0.0
var samples:=0
var slow_windows:=0
var fast_windows:=0
var last_ms:=0.0

func reset() -> void:
	tier=0
	elapsed=0.0
	samples=0
	slow_windows=0
	fast_windows=0
	last_ms=0.0

func observe(dt: float,active: bool) -> void:
	if not enabled or not active:
		reset()
		return
	# Ignore pauses/debugger stalls, rather than penalizing the next frame.
	if not is_finite(dt) or dt<=0.0 or dt>0.25: return
	elapsed+=dt
	samples+=1
	if elapsed<0.75: return
	last_ms=1000.0*elapsed/float(samples)
	elapsed=0.0
	samples=0
	if last_ms>20.0:
		slow_windows+=1
		fast_windows=0
	elif last_ms<13.0:
		fast_windows+=1
		slow_windows=0
	else:
		slow_windows=0
		fast_windows=0
	if slow_windows>=2:
		tier=mini(tier+1,FACTORS.size()-1)
		slow_windows=0
	elif fast_windows>=3:
		tier=maxi(tier-1,0)
		fast_windows=0

func scale(base: float) -> float:
	return base*FACTORS[tier] if enabled else base
