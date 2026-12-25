extends SceneTree
const Smooth = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_smooth.gd")
var checks := 0
var failures := 0
var policy := Smooth.CoordinatedBudget.new()
var mode := Vector3i(3,0,0)
var allowed := Vector3i(0,1,0)
var caps := Vector3i(3,1,0)
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func feed(cpu: float,gpu: float,n: int) -> void:
	for i in range(n):
		mode = policy.observe(mode,allowed,caps,cpu,gpu,.05,1000,10)
func _initialize() -> void:
	policy.predictive_enabled = true
	feed(100,1,35)
	check("first upgrade is allowed and baseline learned",mode.y==1 and policy.costs.has(Vector3i(3,0,0)) and not policy.trial.is_empty())
	feed(2000,1,32)
	check("CPU pressure downgrades and records failed trial",mode.y==0 and policy.rejected.size()==1 and policy.costs.has(Vector3i(3,1,0)))
	var record: Dictionary = policy.rejected.values()[0]
	check("records CPU failure and source baseline",record.cpu_failed and not record.gpu_failed and absf(record.cpu-100)<.01)
	feed(100,1,120)
	check("unchanged load does not repeat known failed upgrade",mode.y==0 and policy.blocked>0)
	feed(70,1,40)
	check("improved baseline permits earlier retry",mode.y==1 and policy.rejected.is_empty())
	feed(2000,1,32)
	check("second failure creates new bounded rejection",mode.y==0 and policy.rejected.size()==1)
	feed(70,1,300)
	check("expiry permits a new trial even without load change",mode.y==1 and policy.rejected.is_empty())
	policy.reset_history()
	mode = Vector3i.ZERO
	allowed = Vector3i(1,0,0)
	caps = Vector3i(1,0,0)
	feed(2000,1,10)
	check("CPU overload with GPU room tests offload",mode.x==1)
	feed(500,20,32)
	check("GPU overload reverses trial and learns failure",mode.x==0 and policy.rejected.size()==1 and policy.rejected.values()[0].gpu_failed)
	feed(2000,1,100)
	check("historical GPU failure blocks repeated offload",mode.x==0)
	feed(2000,.7,12)
	check("GPU headroom improvement permits retry",mode.x==1)
	policy.reset_history()
	mode = Vector3i(3,0,0)
	allowed = Vector3i(0,1,0)
	caps = Vector3i(3,1,0)
	feed(100,1,35)
	feed(100,NAN,32)
	check("missing GPU reduces quality but does not poison history",mode.y==0 and policy.rejected.is_empty())
	policy.reset_history()
	feed(100,1,35)
	feed(100,1,130)
	feed(2000,1,32)
	check("late unrelated overload is not blamed on old trial",mode.y==0 and policy.rejected.is_empty())
	policy.reset_history()
	check("context reset clears learned data",policy.costs.is_empty() and policy.rejected.is_empty() and policy.trial.is_empty() and policy.clock==0)
	policy.predictive_enabled = false
	feed(100,1,35)
	feed(2000,1,32)
	feed(100,1,65)
	check("disabled predictor preserves legacy recovery",mode.y==1 and policy.costs.is_empty())
	print("RIPPLE_PREDICTIVE_CHECKS=",checks," FAILURES=",failures," BLOCKED_TRIALS=",policy.blocked)
	quit(0 if checks==15 and failures==0 else 1)
