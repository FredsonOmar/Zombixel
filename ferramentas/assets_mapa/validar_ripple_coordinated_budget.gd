extends SceneTree
const Smooth = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_smooth.gd")
var checks := 0
var failures := 0
var policy := Smooth.CoordinatedBudget.new()
var modes := Vector3i(3,3,2)
var allowed := Vector3i.ONE
var caps := Vector3i(3,3,2)
var serial := true
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func feed(cpu: float,gpu: float,n: int) -> void:
	for i in range(n):
		var before := modes
		modes = policy.observe(modes,allowed,caps,cpu,gpu,.05,1000,10)
		var d := modes-before
		serial = serial and absi(d.x)+absi(d.y)+absi(d.z)<=1
func _initialize() -> void:
	feed(2000,20,4)
	check("short overload holds all modes",modes==Vector3i(3,3,2))
	feed(2000,20,6)
	check("GPU pressure takes priority and reduces foam first",modes==Vector3i(3,3,1) and policy.last_reason=="gpu_pressure")
	feed(2000,20,10)
	check("shared cooldown prevents another transition",modes==Vector3i(3,3,1))
	feed(2000,20,60)
	check("foam exhausted before temporal reduction",modes.z==0 and modes.y<3 and modes.x==3)
	feed(2000,20,220)
	check("sustained GPU overload removes all optional work",modes==Vector3i.ZERO)
	policy.reset()
	modes = Vector3i(3,3,2)
	feed(2000,1,10)
	check("CPU pressure reduces temporal before geometry",modes==Vector3i(3,2,2))
	feed(2000,1,120)
	check("CPU pressure preserves foam and maximum offload",modes==Vector3i(3,0,2))
	policy.reset()
	modes = Vector3i(0,0,2)
	feed(2000,1,10)
	check("CPU overload with GPU room promotes offload",modes==Vector3i(1,0,2))
	policy.reset()
	modes = Vector3i(3,0,0)
	feed(100,1,20)
	check("recovery needs sustained headroom",modes==Vector3i(3,0,0))
	feed(100,1,15)
	check("recovery restores foam first",modes==Vector3i(3,0,1))
	feed(100,1,200)
	check("recovery restores temporal after foam",modes==Vector3i(3,3,2))
	policy.reset()
	allowed = Vector3i(0,1,0)
	modes = Vector3i(3,3,2)
	feed(2000,20,150)
	check("manual geometry and foam not overridden",modes==Vector3i(3,0,2))
	policy.reset()
	allowed = Vector3i.ONE
	modes = Vector3i(3,0,0)
	feed(NAN,1,200)
	check("missing CPU cannot promote",modes==Vector3i(3,0,0))
	feed(100,NAN,10)
	check("missing GPU safely reduces offload",modes==Vector3i(2,0,0))
	check("load decisions change at most one level",serial)
	modes = Vector3i(3,3,2)
	caps = Vector3i(2,3,1)
	feed(100,1,1)
	check("explicit caps and dependency apply immediately",modes==Vector3i(2,0,1))
	policy.reset()
	check("reset clears shared history",policy.cpu_mean==0 and policy.gpu_mean==0 and policy.cooldown==0 and policy.pending==Vector3i.ZERO)
	print("RIPPLE_COORDINATED_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==17 and failures==0 else 1)
