extends SceneTree
const WORLD := preload("res://codigo/mundo/world_layout.gd")
const GRID := preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var layout = WORLD.new()
	layout.generate(812)
	# Choose a real parcel nearest a vertical campaign chunk boundary.
	var chosen: Dictionary = {}
	var best := INF
	for b: Dictionary in layout.buildings:
		var p := Vector2(b.position.x,b.position.z)
		var seam: float = roundf(p.x/layout.CHUNK)*layout.CHUNK
		var d := absf(p.x-seam)
		if d<best and b.size.x<32.0 and b.size.y<32.0 and layout.bounds.grow(-60).has_point(p):
			chosen=b
			best=d
	if chosen.is_empty():
		quit(1)
		return
	var center := Vector2(chosen.position.x,chosen.position.z)
	var x_seam: float = roundf(center.x/layout.CHUNK)*layout.CHUNK
	var at := Vector2(x_seam-24.0,floorf(center.y/GRID.DX)*GRID.DX-12.0)
	var grid = GRID.new(layout,at,Vector2i(96,48))
	var keys: Array=grid.chunk_cells.keys()
	var selected := Vector2i(-1,-1)
	for face: Vector2i in grid.seam_faces:
		var a: Vector2=grid.center_at(face.x)
		var b: Vector2=grid.center_at(face.y)
		if absf(a.x-x_seam)<GRID.DX and absf(b.x-x_seam)<GRID.DX and absf(a.y-center.y)<9.0 and absf(grid.bed[face.x]-grid.bed[face.y])<0.01:
			selected=face
			break
	if selected.x<0:
		print("FAIL no open seam")
		quit(1)
		return
	var from_key: Vector2i=layout.chunk_key(grid.center_at(selected.x))
	var to_key: Vector2i=layout.chunk_key(grid.center_at(selected.y))
	grid.set_resident([from_key])
	var valid: bool=grid.inject(selected.x,0.8) and grid.render_snapshot(to_key).is_empty()
	var first: Dictionary=grid.render_snapshot(from_key)
	var saved_depths: PackedFloat32Array=first.depths.duplicate()
	var control = GRID.new(layout,at,Vector2i(96,48))
	control.set_resident(keys)
	control.inject(selected.x,0.8)
	var max_error := 0.0
	for i in range(120):
		grid.advance(0.1)
		control.advance(0.1)
		max_error=maxf(max_error,absf(grid.diagnostics().error_m3))
		if i==29:
			grid.set_resident([])
		if i==89:
			grid.set_resident([to_key])
	var d: Dictionary=grid.diagnostics()
	var restored: Dictionary=grid.render_snapshot(to_key)
	var restored_water := 0.0
	var restored_moisture := 0.0
	for depth: float in restored.depths:
		restored_water+=depth*GRID.AREA
	for moisture: float in restored.moisture:
		restored_moisture+=moisture
	var difference := 0.0
	for i in range(grid.water.size()):
		difference=maxf(difference,absf(grid.water[i]-control.water[i]))
		difference=maxf(difference,absf(grid.wetness[i]-control.wetness[i]))
	var immutable: bool=first.depths==saved_depths
	var blocked_injection := false
	for i in range(grid.solid.size()):
		if grid.solid[i]!=0:
			blocked_injection=not grid.inject(i,0.1)
			break
	valid=valid and immutable and blocked_injection and grid.render_snapshot(from_key).is_empty() and restored_water>0.001 and restored_moisture>0.0 and difference==0.0 and max_error<0.000001 and d.solid_m3==0.0 and d.minimum_m3>=0.0 and d.wall_cells>0 and d.seam_transfer_m3>0.01
	var canal: Dictionary={}
	for body: Dictionary in layout.water:
		if body.type=="drainage_channel":
			canal=body
			break
	if canal.is_empty():
		print("FAIL no campaign canal")
		quit(1)
		return
	var bank_at: Vector2=(canal.rect.position/GRID.DX).floor()*GRID.DX-Vector2(2,2)
	var bank_grid = GRID.new(layout,bank_at,Vector2i(24,24))
	var bed_count := 0
	for i in range(bank_grid.bed.size()):
		if bank_grid.bed[i]==-0.65 and bank_grid.solid[i]==0:
			bed_count+=1
	valid=valid and bed_count>0 and bank_grid.bank_cells>0
	# Verify a separate sample on non-flat peripheral campaign terrain.
	var hill_span := 0.0
	var height_error := 0.0
	for p in [Vector2(2800,2000),Vector2(-3100,-2300),Vector2(2900,-2200)]:
		var hill = GRID.new(layout,p,Vector2i(16,16))
		var low := INF
		var high := -INF
		for i in range(hill.bed.size()):
			if hill.solid[i]!=0:
				continue
			low=minf(low,hill.bed[i])
			high=maxf(high,hill.bed[i])
			height_error=maxf(height_error,absf(hill.bed[i]-layout.height_at(hill.center_at(i))))
		hill_span=maxf(hill_span,high-low)
	valid=valid and hill_span>0.002 and height_error<0.000001
	var args := OS.get_cmdline_user_args()
	if args.size()>0:
		valid=valid and grid.diagnostic_image().save_png(args[0].path_join("v28_campanha_mapa.png"))==OK
		valid=valid and bank_grid.diagnostic_image().save_png(args[0].path_join("v28_canal_mapa.png"))==OK
	print("CAMPAIGN FLOOD CHECK ","PASS" if valid else "FAIL"," seed=",layout.seed_value," parcel=",chosen.id," origin=",at," seam=",x_seam," source_chunk=",from_key," target_chunk=",to_key," max_error_m3=",max_error," reloaded_m3=",restored_water," reloaded_moisture_sum=",restored_moisture," residency_difference=",difference," ",d," channel_bed_cells=",bed_count," channel_bank_cells=",bank_grid.bank_cells," hill_span_m=",hill_span," height_error_m=",height_error," blocked_injection=",blocked_injection," immutable_snapshot=",immutable)
	quit(0 if valid else 1)
