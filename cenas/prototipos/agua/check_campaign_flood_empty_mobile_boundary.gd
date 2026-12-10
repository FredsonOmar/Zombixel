extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
const GRID:=preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	for phase in ["zero","foam","sediment","legacy"]:
		var a=GRID.new(layout,Vector2(-2891,-1990),Vector2i(8,8))
		var b=GRID.new(layout,Vector2(-2891,-1990),Vector2i(8,8))
		a.fast_empty_mobile_transport=false
		b.fast_empty_mobile_transport=true
		var edge: Vector2i=a.faces[0]
		for g in [a,b]:
			g.enable_sediments()
			g.contact_enabled=true
			var isolated: Array[Vector2i]=[edge]
			g.faces=isolated
			g.weather_bed[edge.x]=0.0
			g.weather_bed[edge.y]=0.0
			g.natural_bed[edge.x]=0.0
			g.natural_bed[edge.y]=0.0
			g.inject(edge.x,0.16)
			g.suspended[edge.x]=-0.0
			g.foam_mass[edge.x]=-0.0
			if phase=="foam": g.foam_mass[edge.x]=0.03
			if phase=="sediment":
				g.add_sediment(edge.x,0.01)
				g.suspended[edge.x]=g.settled[edge.x]
				g.settled[edge.x]=0.0
			g.fast_wet_updates=phase!="legacy"
			g.advance_weather(0.1)
		check(a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.sediment_delta.to_byte_array()==b.sediment_delta.to_byte_array() and a.foam_delta.to_byte_array()==b.foam_delta.to_byte_array(),"exact state and scratch "+phase)
		check(b.empty_mobile_steps==(1 if phase=="zero" else 0),"guard eligibility "+phase)
		if phase=="foam": check(b.foam_delta[edge.y]>0.0,"foam-only transport retained")
		if phase=="sediment": check(b.sediment_delta[edge.y]>0.0,"sediment-only transport retained")
		check(absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001,"budgets "+phase)
	print("V156 MOBILE BOUNDARY RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
