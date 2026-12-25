extends RefCounted
## Render the strongest tracer cells on the existing wet surface.
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const MAX_PATCHES := 8
const MIN_MASS := .001
const MAX_ASPECT := 3.5
const MAX_SEGMENTS := 24
const MAX_BANK_BANDS := 8

# One controller per streamer, not one per water job. Timings describe
# the whole frame, not the isolated cost of the foam.
class QualityBudget:
	const OVER_TIME := .35
	const UNDER_TIME := 1.5
	const COOLDOWN := .6
	var quality := 2
	var mean_ms := 0.0
	var over := 0.0
	var under := 0.0
	var cooldown := 0.0

	func reset(cap: int) -> void:
		quality = clampi(cap,0,2)
		mean_ms = 0.0
		over = 0.0
		under = 0.0
		cooldown = 0.0

	func observe(sample_ms: float,delta: float,budget_ms: float,cap: int) -> int:
		cap = clampi(cap,0,2)
		quality = mini(quality,cap)
		if not is_finite(sample_ms) or sample_ms<=0.0 or not is_finite(delta) or delta<=0.0 or not is_finite(budget_ms) or budget_ms<=0.0:
			over = 0.0
			under = 0.0
			return quality
		# A single stall cannot satisfy a sustained-load threshold.
		var elapsed := minf(delta,.1)
		var sample := minf(sample_ms,budget_ms*4.0)
		mean_ms = sample if mean_ms<=0.0 else lerpf(mean_ms,sample,1.0-exp(-elapsed*5.0))
		cooldown = maxf(0.0,cooldown-elapsed)
		if cooldown>0.0:
			return quality
		if mean_ms>budget_ms*1.10 and sample>budget_ms*1.10:
			over += elapsed
			under = 0.0
		elif mean_ms<budget_ms*.75 and sample<budget_ms*.75:
			under += elapsed
			over = 0.0
		else:
			over = 0.0
			under = 0.0
		if over>=OVER_TIME and quality>0:
			quality -= 1
		elif under>=UNDER_TIME and quality<cap:
			quality += 1
		else:
			return quality
		over = 0.0
		under = 0.0
		cooldown = COOLDOWN
		return quality

# The geometry of the strip is restricted to the blocked portion of a
# face, inset into its wet cell. Openings are centred, as in the tracer.
static func prepare_bands(model: Model,origin: Vector2) -> Dictionary:
	var lines := PackedVector4Array()
	var weights := PackedVector4Array()
	lines.resize(MAX_BANK_BANDS)
	weights.resize(MAX_BANK_BANDS)
	var candidates: Array[Dictionary] = []
	if model!=null and model.foam.retention_enabled and origin.is_finite():
		for i in range(model.cells.size()):
			var amount := float(model.foam.retained[i])
			if amount<MIN_MASS:
				continue
			var cell := model.cells[i]
			var center := Vector2(cell.point)-origin
			for direction in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
				var edge_index: int = model.tracers._edge(cell.id,direction)
				var opening := float(model.edges[edge_index].aperture) if edge_index>=0 else 0.0
				if opening>=.999:
					continue
				var normal := Vector2(direction)
				var tangent := Vector2(-normal.y,normal.x)
				var half := .5*absf(normal.dot(model.spacing))
				var span := .5*absf(tangent.dot(model.spacing))
				var width := minf(model.spacing.x,model.spacing.y)*.12
				var face_center := center+normal*(half-width)
				var ranges := [Vector2(-span,span)] if opening<=0.0 else [Vector2(-span,-span*opening),Vector2(span*opening,span)]
				for interval in ranges:
					var a := face_center+tangent*float(interval.x)
					var b := face_center+tangent*float(interval.y)
					var score := amount*float(interval.y-interval.x)/(2.0*span)
					candidates.append({"line":Vector4(a.x,a.y,b.x,b.y),"weight":Vector4(width,clampf(amount/.12,0.0,1.0),model.foam.maturity(i),float(model.foam.packing[i]) if model.foam.packing_enabled else 0.0),"score":score,"order":candidates.size()})
	candidates.sort_custom(func(a,b):return a.score>b.score if a.score!=b.score else a.order<b.order)
	var count := mini(MAX_BANK_BANDS,candidates.size())
	for i in range(count):
		lines[i] = candidates[i].line
		weights[i] = candidates[i].weight
	return {"count":count,"lines":lines,"weights":weights}

static func fragmentation(speed: float) -> float:
	return smoothstep(.025,.12,absf(speed))

static func cell_speeds(model: Model) -> PackedFloat32Array:
	var speeds := PackedFloat32Array()
	speeds.resize(model.cells.size())
	if not model.foam.retention_enabled and not model.foam.generation_enabled:
		return speeds
	for edge in model.edges:
		var a: Vector2i = model.cells[edge.a].id
		var b: Vector2i = model.cells[edge.b].id
		var length := model.spacing.x if a.x!=b.x else model.spacing.y
		var speed := absf(float(edge.q))*float(edge.inertance)/length
		if is_finite(speed):
			speeds[edge.a] = maxf(speeds[edge.a],speed)
			speeds[edge.b] = maxf(speeds[edge.b],speed)
	return speeds

# Bounded one-pass corner rounding for visual history only. A convex
# combination of points inside the same wet cell cannot leave that cell.
# Cross-cell endpoints and reversals remain fixed.
static func smooth_history(history: Array) -> Array:
	var out := history.duplicate(true)
	for i in range(out.size()):
		out[i].width_a = float(history[i].radius)
		out[i].width_b = float(history[i].radius)
		out[i].time_a = float(history[i].start)
		out[i].time_b = float(history[i].end)
	for i in range(1,history.size()):
		var left: Dictionary = history[i-1]
		var right: Dictionary = history[i]
		var joint := Vector2(left.b)
		if joint.distance_to(Vector2(right.a))>.000001:
			continue
		var width := minf(float(left.radius),float(right.radius))
		var stamp := .5*(float(left.end)+float(right.start))
		out[i-1].width_b = width
		out[i].width_a = width
		out[i-1].time_b = stamp
		out[i].time_a = stamp
		if left.id!=right.id:
			continue
		var a := Vector2(left.a)
		var b := Vector2(right.b)
		var incoming := joint-a
		var outgoing := b-joint
		if incoming.length()<.000001 or outgoing.length()<.000001 or incoming.normalized().dot(outgoing.normalized())<-.5:
			continue
		var limit := minf(width*.5,minf(incoming.length(),outgoing.length())*.25)
		var shift := ((a+b)*.5-joint)*.5
		var rounded := joint+shift.limit_length(limit)
		out[i-1].b = rounded
		out[i].a = rounded
	return out

static func prepare_history(model: Model,origin: Vector2) -> Dictionary:
	var lines := PackedVector4Array()
	var limits := PackedVector4Array()
	var weights := PackedVector4Array()
	lines.resize(MAX_SEGMENTS)
	limits.resize(MAX_SEGMENTS)
	weights.resize(MAX_SEGMENTS)
	var count := 0
	if model!=null and model.particles_enabled and origin.is_finite():
		# Smooth each short history once, then share the budget fairly.
		var histories: Array = []
		for p in model.tracers.particles:
			histories.append(smooth_history(p.history))
		for rank in range(model.Particles.HISTORY_CAP):
			for index in range(model.tracers.particles.size()):
				var p: Dictionary = model.tracers.particles[index]
				if count>=MAX_SEGMENTS:
					break
				var history: Array = histories[index]
				if rank>=history.size():
					continue
				var seg: Dictionary = history[history.size()-1-rank]
				if not model.tracers.centers.has(seg.id):
					continue
				var strength := float(p.strength)*maxf(0.0,1.0-float(p.age)/model.Particles.LIFETIME)*.7
				var alpha_a := strength*maxf(0.0,1.0-(float(p.age)-float(seg.time_a))/model.Particles.HISTORY_AGE)
				var alpha_b := strength*maxf(0.0,1.0-(float(p.age)-float(seg.time_b))/model.Particles.HISTORY_AGE)
				if maxf(alpha_a,alpha_b)<=.001:
					continue
				var a := Vector2(seg.a)-origin
				var b := Vector2(seg.b)-origin
				var center := Vector2(model.tracers.centers[seg.id])-origin
				lines[count] = Vector4(a.x,a.y,b.x,b.y)
				limits[count] = Vector4(center.x,center.y,model.spacing.x*.5,model.spacing.y*.5)
				weights[count] = Vector4(float(seg.width_a),alpha_a,float(seg.width_b),alpha_b)
				count += 1
			if count>=MAX_SEGMENTS:
				break
	return {"count":count,"lines":lines,"limits":limits,"weights":weights}

# Conservative ellipse: bound both axis projections by the current
# cell's available clearance. No visible support crosses a closed face.
static func trail_shape(at: Vector2,center: Vector2,spacing: Vector2,velocity: Vector2) -> Vector4:
	var clearance := spacing*.5-(at-center).abs()
	var radius := minf(spacing.x,spacing.y)*.18
	var speed := velocity.length()
	var axis := velocity.normalized() if speed>.0001 else Vector2.RIGHT
	var aspect := lerpf(1.0,MAX_ASPECT,smoothstep(.002,.08,speed))
	var major := radius*aspect
	var minor := radius
	var extent := Vector2(sqrt(pow(axis.x*major,2)+pow(axis.y*minor,2)),sqrt(pow(axis.y*major,2)+pow(axis.x*minor,2)))
	var scale := clampf(minf(clearance.x/maxf(extent.x,.000001),clearance.y/maxf(extent.y,.000001)),0.0,1.0)
	return Vector4(axis.x,axis.y,major*scale,minor*scale)

static func prepare(model: Model,origin: Vector2) -> Dictionary:
	var patches := PackedVector4Array()
	patches.resize(MAX_PATCHES)
	patches.fill(Vector4.ZERO)
	var shapes := PackedVector4Array()
	shapes.resize(MAX_PATCHES)
	shapes.fill(Vector4.ZERO)
	var fragments := PackedFloat32Array()
	fragments.resize(MAX_PATCHES)
	var ages := PackedFloat32Array()
	ages.resize(MAX_PATCHES)
	var strains := PackedVector2Array()
	strains.resize(MAX_PATCHES)
	var packing := PackedFloat32Array()
	packing.resize(MAX_PATCHES)
	if model==null or not origin.is_finite():
		return {"count":0,"patches":patches,"shapes":shapes,"fragments":fragments,"ages":ages,"strains":strains,"packing":packing}
	# Particle mode uses the same bounded patch budget, rather than
	# rendering a second foam layer. Keep support inside the current cell.
	if model.particles_enabled:
		var count := 0
		for p in model.tracers.particles:
			var at: Vector2 = p.point
			var center: Vector2 = model.tracers.centers[p.id]
			var shape := trail_shape(at,center,model.spacing,Vector2(p.get("velocity",Vector2.ZERO)))
			if shape.w<=.0001:
				continue
			var local := at-origin
			var strength := float(p.strength)*maxf(0.0,1.0-float(p.age)/model.Particles.LIFETIME)
			patches[count] = Vector4(local.x,local.y,shape.w,strength)
			shapes[count] = shape
			if model.foam.retention_enabled or model.foam.generation_enabled:
				fragments[count] = fragmentation(Vector2(p.get("velocity",Vector2.ZERO)).length())
			if model.foam.aging_enabled:
				ages[count] = 1.0-exp(-Model.Foam.AGING_RATE*float(p.age))
			if model.foam.deformation_enabled:
				strains[count] = model.foam.deformation[model.indices[p.id]]
			if model.foam.packing_enabled:
				packing[count] = model.foam.packing[model.indices[p.id]]
			count += 1
		return {"count":count,"patches":patches,"shapes":shapes,"fragments":fragments,"ages":ages,"strains":strains,"packing":packing}
	var speeds := cell_speeds(model)
	var ranked: Array[int] = []
	for i in range(model.foam.mass.size()):
		if model.foam.visible_mass(i)>=MIN_MASS:
			ranked.append(i)
	ranked.sort_custom(func(a,b):return model.foam.visible_mass(a)>model.foam.visible_mass(b) if model.foam.visible_mass(a)!=model.foam.visible_mass(b) else a<b)
	var count := mini(MAX_PATCHES,ranked.size())
	var radius := minf(model.spacing.x,model.spacing.y)*.48
	for i in range(count):
		var index := ranked[i]
		var p := Vector2(model.cells[index].point)-origin
		patches[i] = Vector4(p.x,p.y,radius,clampf(model.foam.visible_mass(index)/.12,0.0,1.0))
		shapes[i] = Vector4(1.0,0.0,radius,radius)
		# Retained foam is less prone to breaking into flecks.
		fragments[i] = fragmentation(speeds[index])*float(model.foam.mass[index])/maxf(model.foam.visible_mass(index),MIN_MASS)
		ages[i] = model.foam.maturity(index)
		if model.foam.deformation_enabled:
			strains[i] = model.foam.deformation[index]*float(model.foam.mass[index])/maxf(model.foam.visible_mass(index),MIN_MASS)
		if model.foam.packing_enabled:
			packing[i] = model.foam.packing[index]
	return {"count":count,"patches":patches,"shapes":shapes,"fragments":fragments,"ages":ages,"strains":strains,"packing":packing}

static func update(material: ShaderMaterial,model: Model,origin: Vector2) -> int:
	if not is_instance_valid(material):
		return 0
	var field := prepare(model,origin)
	material.set_shader_parameter("foam_count",field.count)
	material.set_shader_parameter("foam_patches",field.patches)
	material.set_shader_parameter("foam_shapes",field.shapes)
	material.set_shader_parameter("foam_fragments",field.fragments)
	material.set_shader_parameter("foam_ages",field.ages)
	material.set_shader_parameter("foam_strains",field.strains)
	material.set_shader_parameter("foam_packing",field.packing)
	var bands := prepare_bands(model,origin)
	material.set_shader_parameter("foam_bank_count",bands.count)
	if bands.count>0:
		material.set_shader_parameter("foam_bank_lines",bands.lines)
		material.set_shader_parameter("foam_bank_weights",bands.weights)
	var history := prepare_history(model,origin)
	material.set_shader_parameter("foam_trail_count",history.count)
	material.set_shader_parameter("foam_trail_lines",history.lines)
	material.set_shader_parameter("foam_trail_limits",history.limits)
	material.set_shader_parameter("foam_trail_weights",history.weights)
	return field.count

# Simulation clock, not wall time: deterministic and freezes when paused.
static func update_bubbles(material: ShaderMaterial,model: Model,enabled: bool) -> void:
	if not is_instance_valid(material):
		return
	material.set_shader_parameter("foam_bubbles_enabled",enabled and model!=null)
	if enabled and model!=null:
		material.set_shader_parameter("foam_bubble_phase",fmod(float(model.steps)*Model.STEP*8.0,TAU))

static func update_film(material: ShaderMaterial,enabled: bool) -> void:
	if is_instance_valid(material):
		material.set_shader_parameter("foam_film_enabled",enabled)

static func update_curvature(material: ShaderMaterial,enabled: bool) -> void:
	if is_instance_valid(material):
		material.set_shader_parameter("foam_curvature_enabled",enabled)

static func update_network(material: ShaderMaterial,enabled: bool) -> void:
	if is_instance_valid(material):
		material.set_shader_parameter("foam_network_enabled",enabled)

# 2: full detail, 1: irregular network only on coarse population,
# 0: analytic subpixel average. All preserve macroscopic foam.
static func update_quality(material: ShaderMaterial,quality: int) -> void:
	if is_instance_valid(material):
		material.set_shader_parameter("foam_quality",clampi(quality,0,2))

static func clear(material: ShaderMaterial) -> void:
	if is_instance_valid(material):
		material.set_shader_parameter("foam_count",0)
		material.set_shader_parameter("foam_trail_count",0)
		material.set_shader_parameter("foam_bank_count",0)
		material.set_shader_parameter("foam_bubbles_enabled",false)
		material.set_shader_parameter("foam_film_enabled",false)
		material.set_shader_parameter("foam_curvature_enabled",false)
		material.set_shader_parameter("foam_network_enabled",false)
