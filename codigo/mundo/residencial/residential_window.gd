extends Node3D
## Top-hung outward sash; all moving solid parts follow the visible frame.
const OPEN_ANGLE := -1.05
const SPEED := 1.6
var width: float
var height: float
var sash: AnimatableBody3D
var pane: MeshInstance3D
var glass_shape: CollisionShape3D
var shards: Node3D
var curtain_panels: Array[Node3D] = []
var trim_material: StandardMaterial3D
var original_trim: Color
var broken: bool = false
var target_open: bool = false
var curtain_closed: bool = false
var curtain_fraction: float = 0.0
var obstructed: bool = false
var wear: float = 0.0
var breeze_active: bool = false
var floor_name: String
var sweep := BoxShape3D.new()

func build(w: float,h: float,glass: Material,trim: Material,storey: String) -> void:
	width = w-0.14
	height = h-0.14
	floor_name = storey
	trim_material = trim.duplicate()
	trim_material.vertex_color_use_as_albedo = false
	original_trim = trim_material.albedo_color
	sash = AnimatableBody3D.new()
	sash.name = "Sash"
	sash.sync_to_physics = false
	sash.position.y = height*0.5
	add_child(sash)
	pane = make_box(sash,"Glass",Vector3(width-0.05,height-0.05,0.014),Vector3(0,-height*0.5,0),glass)
	glass_shape = make_collision(sash,pane)
	# Transparent glazing must not act as an opaque daylight occluder.
	pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for side: float in [-1.0,1.0]:
		make_collision(sash,make_box(sash,"SashStile",Vector3(0.032,height,0.04),Vector3(side*(width*0.5-0.016),-height*0.5,0),trim_material))
		make_collision(sash,make_box(sash,"SashRail",Vector3(width,0.032,0.04),Vector3(0,-height*0.5+side*(height*0.5-0.016),0),trim_material))
	make_collision(sash,make_box(sash,"Mullion",Vector3(0.028,height-0.064,0.032),Vector3(0,-height*0.5,0),trim_material))
	make_collision(sash,make_box(sash,"Transom",Vector3(width-0.064,0.045,0.04),Vector3(0,-height*0.5,0),trim_material))
	make_box(sash,"WindowHandle",Vector3(0.12,0.025,0.055),Vector3(0,-height+0.075,-0.04),trim_material)
	shards = Node3D.new()
	shards.name = "BrokenGlassEdges"
	sash.add_child(shards)
	# Small triangular remnants along the sash perimeter, not loose physics debris.
	var shard_material: Material = glass.duplicate()
	if shard_material is StandardMaterial3D:
		shard_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_material(shard_material)
	for side: float in [-1.0,1.0]:
		for i: int in range(5):
			var x: float = -width*0.5+0.05+(width-0.10)*float(i)/5.0
			var y: float = -height*0.5+side*(height*0.5-0.035)
			for pt: Vector3 in [Vector3(x,y,0),Vector3(x+(width-0.10)/5.0,y,0),Vector3(x+(width-0.10)/10.0,y-side*(0.045+0.022*(i%3)),0)]:
				st.add_vertex(pt)
	st.generate_normals()
	var remnant := MeshInstance3D.new()
	remnant.mesh = st.commit()
	shards.add_child(remnant)
	shards.hide()
	build_curtains()
	update_curtains()
	set_physics_process(false)

func make_box(parent: Node3D,label: String,size: Vector3,center: Vector3,surface: Material) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = surface
	var node := MeshInstance3D.new()
	node.name = label
	node.mesh = mesh
	node.position = center
	parent.add_child(node,true)
	return node

func make_collision(parent: CollisionObject3D,visual: MeshInstance3D) -> CollisionShape3D:
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = visual.mesh.size
	collision.shape = shape
	collision.position = visual.position
	parent.add_child(collision)
	return collision

func build_curtains() -> void:
	var fabric := StandardMaterial3D.new()
	fabric.albedo_color = Color("c5bba4")
	fabric.roughness = 0.98
	fabric.cull_mode = BaseMaterial3D.CULL_DISABLED
	make_box(self,"CurtainRod",Vector3(width+0.16,0.025,0.025),Vector3(0,height*0.5+0.065,-0.18),trim_material)
	for side: float in [-1.0,1.0]:
		var panel := Node3D.new()
		panel.name = "CurtainPanel"
		add_child(panel,true)
		curtain_panels.append(panel)
		for i: int in range(8):
			make_box(panel,"FabricFold",Vector3(width/16.0+0.002,height+0.12,0.022),Vector3(side*(float(i)+0.5)*width/16.0,-0.015,0.013*cos(float(i)*PI)),fabric)

func toggle() -> void:
	target_open = not target_open
	set_physics_process(true)

func toggle_curtain() -> void:
	curtain_closed = not curtain_closed
	set_physics_process(true)

func set_broken(value: bool) -> bool:
	if not value and broken:
		var query := PhysicsShapeQueryParameters3D.new()
		query.shape = glass_shape.shape
		query.transform = glass_shape.global_transform
		query.collision_mask = 2 | 4
		query.exclude = [sash.get_rid()]
		if not get_world_3d().direct_space_state.intersect_shape(query,1).is_empty():
			return false
	broken = value
	pane.visible = not value
	glass_shape.set_deferred("disabled",value)
	shards.visible = value
	return true

func set_wear(value: float) -> void:
	if not is_finite(value):
		return
	wear = clampf(value,0.0,1.0)
	trim_material.albedo_color = original_trim.lerp(Color("8b8374"),wear*0.65)
	trim_material.roughness = lerpf(0.72,0.98,wear)

func update_curtains() -> void:
	var spread: float = lerpf(0.20,1.0,curtain_fraction)
	for i: int in range(2):
		var side: float = -1.0 if i == 0 else 1.0
		curtain_panels[i].scale.x = spread
		curtain_panels[i].position = Vector3(side*width*0.5*(1.0-spread),0,-0.18)

func apply_breeze(strength: float, time: float) -> void:
	# Fabric motion is decorative and remains independent of sash collision.
	var amplitude: float = clampf(strength,0.0,1.0)*0.045
	if amplitude <= 0.00001 and not breeze_active:
		return
	breeze_active = amplitude > 0.00001
	for panel in curtain_panels:
		for i: int in range(panel.get_child_count()):
			var fold: MeshInstance3D = panel.get_child(i)
			fold.position.z = 0.013*cos(float(i)*PI) + amplitude*sin(time*2.1+float(i)*0.71)
			fold.rotation.x = amplitude*2.0*sin(time*1.7+float(i)*0.63)

func _physics_process(delta: float) -> void:
	var goal: float = OPEN_ANGLE if target_open else 0.0
	var next: float = move_toward(sash.rotation.x,goal,SPEED*delta)
	var travel: float = absf(next-sash.rotation.x)
	obstructed = false
	if travel > 0.00001:
		var padding: float = height*travel+0.018
		sweep.size = Vector3(width+padding*2.0,height+padding*2.0,0.06+padding*2.0)
		var query := PhysicsShapeQueryParameters3D.new()
		query.shape = sweep
		query.transform = sash.global_transform*Transform3D(Basis.IDENTITY,Vector3(0,-height*0.5,0))
		query.collision_mask = 2 | 4
		query.exclude = [sash.get_rid()]
		obstructed = not get_world_3d().direct_space_state.intersect_shape(query,1).is_empty()
		if not obstructed:
			sash.rotation.x = next
	curtain_fraction = move_toward(curtain_fraction,1.0 if curtain_closed else 0.0,2.0*delta)
	update_curtains()
	if is_equal_approx(sash.rotation.x,goal) and is_equal_approx(curtain_fraction,1.0 if curtain_closed else 0.0):
		set_physics_process(false)
