extends "res://assets/3d/mapas/colecao_vila_ripple_flow_stream.gd"
## V73: shared signed echo texture per composite. All contributing sources
## must certify the same domain. Never publish a partially built group.
const EchoField = preload("res://assets/3d/mapas/colecao_vila_ripple_echo_field.gd")
const EchoMaterial = preload("res://assets/3d/mapas/colecao_vila_ripple_echo_material.gd")
const EchoBounce = preload("res://assets/3d/mapas/colecao_vila_ripple_multibounce.gd")
const ECHO_MAX_JOBS := 4
var ripple_echo_enabled := false
var ripple_echo_adaptive := true
var ripple_echo_source: Callable
var ripple_echo_jobs: Dictionary = {}
var ripple_echo_cursor := 0
var ripple_echo_builds := 0
var ripple_echo_points := 0
var ripple_echo_queries := 0
var ripple_echo_uploads := 0

static func echo_grid(area: Rect2,far: bool) -> Vector2i:
	var spacing := .04 if far else .02
	return Vector2i(clampi(ceili(area.size.x/spacing-.00001)+1,3,EchoField.MAX_SIDE),clampi(ceili(area.size.y/spacing-.00001)+1,3,EchoField.MAX_SIDE))

func _echo_far(at: Vector3,previous: bool) -> bool:
	if not ripple_echo_adaptive or spill_lod_focuses.is_empty():
		return false
	var nearest := INF
	for focus in spill_lod_focuses:
		nearest = minf(nearest,Vector2(focus.x-at.x,focus.z-at.z).length())
	return nearest> (16.0 if previous else 24.0)

func _discard_echo(key: String) -> void:
	var job: Dictionary = ripple_echo_jobs.get(key,{})
	if not job.is_empty():
		job.adapter.clear(job.material)
	ripple_echo_jobs.erase(key)

func _sync_echo_jobs() -> void:
	var wanted := {}
	var total_sources := 0
	if ripple_echo_enabled and ripple_groups_enabled and spill_fx_enabled and ripple_echo_source.is_valid() and spill_water_depth_source.is_valid():
		var marks := {}
		for mark in spill_fx_marks:
			if mark.ring and is_instance_valid(mark.node):
				marks[str(mark.node.get_instance_id())] = mark
		var keys := ripple_groups.keys()
		keys.sort()
		for key in keys:
			var ids: PackedStringArray = String(key).split(":")
			if total_sources+ids.size()>ECHO_MAX_JOBS:
				continue
			var composite: MeshInstance3D = ripple_groups[key].node
			var material := composite.material_override as ShaderMaterial
			var old: Dictionary = ripple_echo_jobs.get(key,{})
			var far := _echo_far(composite.global_position,bool(old.get("far",false)))
			var area := Rect2()
			var topology := []
			var entries := []
			var valid := true
			for id in ids:
				if not marks.has(id):
					valid = false
					break
				var mark: Dictionary = marks[id]
				var at: Vector3 = mark.node.global_position
				var spec: Variant = ripple_echo_source.call(at)
				if not spec is Dictionary or not spec.has("revision") or not spec.get("bounds") is Rect2 or not spec.get("walls") is Array:
					valid = false
					break
				var walls := EchoBounce.prepare(spec.walls)
				var domain: Rect2 = spec.bounds
				if walls.size()<2 or not domain.position.is_finite() or not domain.size.is_finite() or domain.size.x<=0.0 or domain.size.y<=0.0 or domain.size.length()>1.4 or (not entries.is_empty() and domain!=area):
					valid = false
					break
				area = domain
				var owner := mark.node.get_parent() as Node3D
				var surface := float(mark.surface_y)
				topology.append([at,surface,area,walls,spec.revision,mark.sectors.duplicate(),owner.get_instance_id(),spill_water_depth_source])
				entries.append({"mark":mark,"at":at,"walls":walls,"owner":owner,"surface":surface})
			if not valid or entries.is_empty():
				continue
			var grid := echo_grid(area,far)
			topology.append(grid)
			var job := old
			if not job.is_empty() and (job.topology!=topology or job.material!=material):
				_discard_echo(key)
				job = {}
			if job.is_empty():
				var fields := []
				for entry in entries:
					var field := EchoField.new()
					var owner: Node3D = entry.owner
					var surface: float = entry.surface
					var wet := func(p: Vector2)->bool: return is_instance_valid(owner) and _flow_wet(p,surface,owner)
					if not field.begin(Vector2(entry.at.x,entry.at.z),area,grid,entry.walls,wet):
						valid = false
						break
					fields.append(field)
				if not valid:
					continue
				job = {"fields":fields,"entries":entries,"adapter":EchoMaterial.new(),"material":material,"topology":topology,"area":area,"grid":grid,"far":far,"origin":Vector2.ZERO,"published":[]}
				job.adapter.clear(material)
				ripple_echo_jobs[key] = job
				ripple_echo_builds += 1
			job.origin = Vector2(composite.global_position.x,composite.global_position.z)
			wanted[key] = true
			total_sources += ids.size()
	for key in ripple_echo_jobs.keys():
		if not wanted.has(key):
			_discard_echo(key)

# Exact shared-node sum, before shader interpolation and edge taper.
static func combine_echoes(fields: Array,radii: Array,strengths: Array,grid: Vector2i) -> Image:
	var result := Image.create_empty(grid.x,grid.y,false,Image.FORMAT_RGBAF)
	for i in range(grid.x*grid.y):
		var height := 0.0
		for j in range(fields.size()):
			height += fields[j]._height(i,float(radii[j]))*float(strengths[j])
		result.set_pixel(i%grid.x,i/grid.x,Color(clampf(height,-.012,.012),0,0,1))
	return result

func _advance_echo_jobs() -> void:
	var keys := ripple_echo_jobs.keys()
	keys.sort()
	if keys.is_empty():
		return
	# One field per update, never more than eight traced grid points total.
	for i in range(keys.size()):
		var key: String = keys[posmod(ripple_echo_cursor+i,keys.size())]
		var job: Dictionary = ripple_echo_jobs[key]
		var worked := false
		for field in job.fields:
			if field.complete:
				continue
			var before: int = field.queries
			ripple_echo_points += field.advance()
			ripple_echo_queries += field.queries-before
			worked = true
			break
		if worked:
			ripple_echo_cursor += i+1
			break
	for key in keys:
		var job: Dictionary = ripple_echo_jobs[key]
		if not job.fields.all(func(f):return f.complete):
			continue
		var radii := []
		var strengths := []
		for entry in job.entries:
			var mark: Dictionary = entry.mark
			radii.append(float(mark.radius)+float(mark.speed)*float(mark.age))
			strengths.append(clampf(float(mark.tint.a)/.56,0.0,1.0)*(1.0-smoothstep(.1,1.0,float(mark.age)/float(mark.lifetime))))
		var stamp := [radii,strengths,job.origin]
		if job.published==stamp:
			continue
		var image := combine_echoes(job.fields,radii,strengths,job.grid)
		if job.adapter.publish_image(job.material,image,job.area,job.origin):
			job.published = stamp
			ripple_echo_uploads += 1

func sync_ripple_groups() -> void:
	super.sync_ripple_groups()
	_sync_echo_jobs()

func step_spill_fx(delta: float) -> void:
	super.step_spill_fx(delta)
	if is_finite(delta) and delta>0.0:
		_advance_echo_jobs()

func clear_spill_fx() -> void:
	for key in ripple_echo_jobs.keys():
		_discard_echo(key)
	super.clear_spill_fx()
