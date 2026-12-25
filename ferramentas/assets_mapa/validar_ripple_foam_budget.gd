extends SceneTree
const Visual = preload("res://assets/3d/mapas/colecao_vila_ripple_foam_material.gd")
const Budget = Visual.QualityBudget
var checks := 0
var failures := 0
const TARGET := 1000.0/60.0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func feed(b: Budget,ms: float,count: int,cap: int=2) -> void:
	for i in range(count):
		b.observe(ms,.05,TARGET,cap)
func _initialize() -> void:
	var b := Budget.new()
	check("starts at full quality",b.quality==2)
	b.observe(1000.0,1.0,TARGET,2)
	feed(b,TARGET,40)
	check("single hitch cannot trigger sustained downgrade",b.quality==2)
	feed(b,25.0,6)
	check("short overload does not downgrade",b.quality==2)
	feed(b,25.0,6)
	check("sustained overload reduces one level",b.quality==1)
	feed(b,25.0,8)
	check("cooldown prevents immediate second downgrade",b.quality==1)
	feed(b,25.0,20)
	check("continued overload reaches economical level",b.quality==0)
	feed(b,25.0,100)
	check("quality never drops below zero",b.quality==0)
	feed(b,8.0,20)
	check("short recovery does not raise quality",b.quality==0)
	feed(b,8.0,30)
	check("sustained recovery raises one level",b.quality==1)
	feed(b,8.0,60)
	check("prolonged recovery restores full quality",b.quality==2)
	b.reset(1)
	for i in range(200):
		b.observe(18.0 if i%2==0 else 14.0,.05,TARGET,2)
	check("near-budget oscillation stays stable",b.quality==1)
	feed(b,8.0,80,1)
	check("manual cap limits automatic recovery",b.quality==1)
	b.observe(NAN,.05,TARGET,0)
	check("manual cap takes effect even with invalid sample",b.quality==0)
	b.reset(2)
	feed(b,25.0,5)
	b.observe(NAN,.05,TARGET,2)
	feed(b,25.0,3)
	check("invalid samples break sustained overload",b.quality==2)
	print("RIPPLE_BUDGET_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==14 and failures==0 else 1)
