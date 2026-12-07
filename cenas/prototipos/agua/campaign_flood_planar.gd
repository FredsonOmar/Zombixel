extends Node3D
## Explicit planar reflection for a known level, with an isolated proxy world.
## Only registered opaque meshes entirely above the plane are eligible.
const LIMIT:=64
var plane_y:=0.0
var view: SubViewport
var mirror: Camera3D
var sources: Dictionary={}
var material: ShaderMaterial
var enabled:=false
var scale_factor:=0.5

func setup(mat: ShaderMaterial,level: float) -> void:
	material=mat
	plane_y=level
	view=SubViewport.new()
	view.own_world_3d=true
	view.transparent_bg=true
	view.use_hdr_2d=true
	view.size=Vector2i(640,360)
	view.render_target_update_mode=SubViewport.UPDATE_DISABLED
	add_child(view)
	mirror=Camera3D.new()
	view.add_child(mirror)
	mirror.current=true
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0,0,0,0)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(0.85,0.9,1.0)
	env.ambient_light_energy=0.8
	mirror.environment=env
	material.set_shader_parameter("planar_texture",view.get_texture())
	material.set_shader_parameter("planar_level",plane_y)

var source_sun: DirectionalLight3D
var proxy_sun: DirectionalLight3D

func sync_lighting(camera: Camera3D) -> void:
	var env: Environment=camera.environment
	if env==null: env=camera.get_world_3d().environment
	if env!=null:
		mirror.environment.ambient_light_color=env.ambient_light_color
		mirror.environment.ambient_light_energy=env.ambient_light_energy
	if is_instance_valid(source_sun):
		if proxy_sun==null:
			proxy_sun=DirectionalLight3D.new()
			view.add_child(proxy_sun)
		proxy_sun.global_transform=source_sun.global_transform
		proxy_sun.light_color=source_sun.light_color
		proxy_sun.light_energy=source_sun.light_energy
		proxy_sun.visible=source_sun.is_visible_in_tree()
		proxy_sun.shadow_enabled=false
	elif is_instance_valid(proxy_sun):
		proxy_sun.visible=false

func remove_source(id: int) -> void:
	if sources.has(id):
		sources[id].proxy.free()
		sources.erase(id)

func register_mesh(source: MeshInstance3D) -> bool:
	if not is_instance_valid(source) or source.mesh==null or source.skin!=null or not source.is_inside_tree() or sources.size()>=LIMIT or sources.has(source.get_instance_id()):
		return false
	var bounds: AABB=source.global_transform*source.get_aabb()
	if bounds.position.y<plane_y+0.005:
		return false
	# No transparent or custom scene-reading material in the auxiliary pass.
	for i in source.mesh.get_surface_count():
		var mat:=source.get_active_material(i)
		if not mat is StandardMaterial3D or mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:
			return false
	var proxy:=MeshInstance3D.new()
	proxy.mesh=source.mesh
	proxy.material_override=source.material_override
	for i in source.mesh.get_surface_count():
		proxy.set_surface_override_material(i,source.get_surface_override_material(i))
	proxy.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	view.add_child(proxy)
	proxy.global_transform=source.global_transform
	sources[source.get_instance_id()]={"source":weakref(source),"proxy":proxy}
	return true

func update_view(camera: Camera3D,active: bool) -> void:
	if view==null: return
	enabled=active and is_instance_valid(camera) and camera.global_position.y>plane_y
	material.set_shader_parameter("planar_enabled",enabled)
	view.render_target_update_mode=SubViewport.UPDATE_ALWAYS if enabled else SubViewport.UPDATE_DISABLED
	if not enabled: return
	sync_lighting(camera)
	for id in sources.keys():
		var entry: Dictionary=sources[id]
		var source: MeshInstance3D=entry.source.get_ref()
		var proxy: MeshInstance3D=entry.proxy
		if not is_instance_valid(source) or not source.is_inside_tree():
			proxy.free()
			sources.erase(id)
			continue
		var bounds: AABB=source.global_transform*source.get_aabb()
		# Changed mesh/material may no longer match the registered opaque proxy.
		var compatible: bool=source.mesh==proxy.mesh and source.skin==null
		if compatible:
			for i in source.mesh.get_surface_count():
				var mat: Material=source.get_active_material(i)
				if mat!=proxy.get_active_material(i) or not mat is StandardMaterial3D or mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:
					compatible=false
					break
		if not compatible:
			remove_source(id)
			continue
		proxy.visible=source.is_visible_in_tree() and bounds.position.y>=plane_y+0.005
		proxy.global_transform=source.global_transform
	# Avoid rendering an empty automatic pass; keep explicit manual behavior.
	var rect:=camera.get_viewport().get_visible_rect().size
	var target:=Vector2i((rect*scale_factor).round())
	if target.x<2 or target.y<2: return
	if view.size!=target: view.size=target
	var p:=camera.global_position
	p.y=2.0*plane_y-p.y
	var forward: Vector3=-camera.global_basis.z
	var up:=camera.global_basis.y
	forward.y=-forward.y
	up.y=-up.y
	mirror.global_position=p
	mirror.look_at(p+forward,up)
	mirror.projection=camera.projection
	mirror.size=camera.size
	mirror.fov=camera.fov
	mirror.near=camera.near
	mirror.far=camera.far
	mirror.keep_aspect=camera.keep_aspect
	mirror.h_offset=-camera.h_offset
	mirror.v_offset=camera.v_offset
	material.set_shader_parameter("planar_vp",mirror.get_camera_projection()*Projection(mirror.get_camera_transform().affine_inverse()))

func _exit_tree() -> void:
	if is_instance_valid(material): material.set_shader_parameter("planar_enabled",false)
