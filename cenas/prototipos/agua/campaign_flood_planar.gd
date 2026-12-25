extends Node3D
## Explicit planar reflection for a known level, with an isolated proxy world.
## Opaque rigid meshes crossing the plane use clipped reflection-only geometry.
const CLIP:=preload("res://cenas/prototipos/agua/campaign_flood_reflection_clip.gd")
const SPRITE:=preload("res://cenas/prototipos/agua/campaign_flood_sprite_reflection.gd")
const BATCH:=preload("res://cenas/prototipos/agua/campaign_flood_batch_reflection.gd")
const LIMIT:=64
var batch_budget:=1536

func batch_instances() -> int:
	var count:=0
	for entry in sources.values():
		if entry.get("batch",false): count+=int(entry.instance_count)
	return count

func register_batch(source: MultiMeshInstance3D) -> bool:
	if not is_instance_valid(source) or not source.is_inside_tree() or not BATCH.supported(source,plane_y) or sources.size()>=LIMIT or sources.has(source.get_instance_id()): return false
	if batch_instances()+source.multimesh.instance_count>batch_budget: return false
	var proxy:=BATCH.create(source,plane_y)
	proxy.visible=false
	view.add_child(proxy)
	sources[source.get_instance_id()]={"source":weakref(source),"proxy":proxy,"batch":true,"instance_count":source.multimesh.instance_count}
	return true
const FADE_START:=0.04
const FADE_END:=0.30
var plane_y:=0.0
var view: SubViewport
var mirror: Camera3D
var sources: Dictionary={}
var material: ShaderMaterial
var enabled:=false
var scale_factor:=0.5
var slot:=0

func parameter(suffix: String) -> String:
	return "planar_"+suffix+("_secondary" if slot==1 else "")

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
	material.set_shader_parameter(parameter("texture"),view.get_texture())
	material.set_shader_parameter(parameter("level"),plane_y)

var source_sun: DirectionalLight3D
var proxy_sun: DirectionalLight3D

func sync_lighting(camera: Camera3D) -> void:
	var env: Environment=camera.environment
	if env==null: env=camera.get_world_3d().environment
	if env!=null:
		mirror.environment.ambient_light_color=env.ambient_light_color
		mirror.environment.ambient_light_energy=env.ambient_light_energy
		mirror.environment.sky=env.sky
		mirror.environment.ambient_light_sky_contribution=env.ambient_light_sky_contribution
		mirror.environment.ambient_light_source=Environment.AMBIENT_SOURCE_SKY if env.sky!=null and env.ambient_light_source==Environment.AMBIENT_SOURCE_SKY else Environment.AMBIENT_SOURCE_COLOR
		mirror.environment.reflected_light_source=env.reflected_light_source
	if is_instance_valid(source_sun):
		if proxy_sun==null:
			proxy_sun=DirectionalLight3D.new()
			view.add_child(proxy_sun)
		proxy_sun.global_transform=source_sun.global_transform
		proxy_sun.light_color=source_sun.light_color
		proxy_sun.light_energy=source_sun.light_energy
		proxy_sun.light_specular=source_sun.light_specular
		proxy_sun.light_angular_distance=source_sun.light_angular_distance
		proxy_sun.light_negative=source_sun.light_negative
		proxy_sun.visible=source_sun.is_visible_in_tree()
		proxy_sun.shadow_enabled=false
	elif is_instance_valid(proxy_sun):
		proxy_sun.visible=false

func remove_source(id: int) -> void:
	if sources.has(id):
		sources[id].proxy.free()
		sources.erase(id)

func register_sprite(source: AnimatedSprite3D) -> bool:
	if not is_instance_valid(source) or not source.is_inside_tree() or not SPRITE.supported(source) or sources.size()>=LIMIT or sources.has(source.get_instance_id()): return false
	var proxy:=SPRITE.create(plane_y)
	proxy.visible=false
	view.add_child(proxy)
	sources[source.get_instance_id()]={"source":weakref(source),"proxy":proxy,"sprite":true}
	return true

func register_mesh(source: MeshInstance3D) -> bool:
	if not is_instance_valid(source) or source.mesh==null or source.skin!=null or not source.is_inside_tree() or sources.size()>=LIMIT or sources.has(source.get_instance_id()):
		return false
	var bounds: AABB=source.global_transform*source.get_aabb()
	if bounds.end.y<plane_y+0.005:
		return false
	# No transparent or custom scene-reading material in the auxiliary pass.
	for i in source.mesh.get_surface_count():
		var mat:=source.get_active_material(i)
		if not mat is StandardMaterial3D or mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:
			return false
	var proxy:=MeshInstance3D.new()
	var mats: Array[Material]=[]
	for i in source.mesh.get_surface_count(): mats.append(source.get_active_material(i))
	var entry: Dictionary={"source":weakref(source),"proxy":proxy,"mesh":source.mesh,"materials":mats,"clip_key":Vector4(INF,INF,INF,INF)}
	if not sync_geometry(source,entry,bounds):
		proxy.free()
		return false
	proxy.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	view.add_child(proxy)
	proxy.global_transform=source.global_transform
	sources[source.get_instance_id()]=entry
	return true

func sync_geometry(source: MeshInstance3D,entry: Dictionary,bounds: AABB) -> bool:
	if bounds.end.y<=plane_y+0.005: return false
	var pose:=source.global_transform
	var clipped:=bounds.position.y<plane_y
	var key:=Vector4(pose.basis.x.y,pose.basis.y.y,pose.basis.z.y,pose.origin.y-plane_y) if clipped else Vector4.ZERO
	if entry.clip_key==key: return true
	var proxy: MeshInstance3D=entry.proxy
	var geometry: Mesh=CLIP.build(source.mesh,pose,plane_y) if clipped else source.mesh
	if geometry==null: return false
	proxy.mesh=geometry
	proxy.material_override=null
	for i in geometry.get_surface_count():
		var surface: int=geometry.get_meta("source_surface_"+str(i),i) if clipped else i
		proxy.set_surface_override_material(i,entry.materials[surface])
	entry.clip_key=key
	return true

func update_view(camera: Camera3D,active: bool) -> void:
	if view==null: return
	var clearance: float=camera.global_position.y-plane_y if is_instance_valid(camera) else 0.0
	var target:=Vector2i((camera.get_viewport().get_visible_rect().size*scale_factor).round()) if is_instance_valid(camera) else Vector2i.ZERO
	enabled=active and is_instance_valid(camera) and clearance>FADE_START and target.x>=2 and target.y>=2
	material.set_shader_parameter(parameter("enabled"),enabled)
	material.set_shader_parameter(parameter("strength"),smoothstep(FADE_START,FADE_END,clearance) if enabled else 0.0)
	view.render_target_update_mode=SubViewport.UPDATE_ALWAYS if enabled else SubViewport.UPDATE_DISABLED
	if not enabled: return
	sync_lighting(camera)
	for id in sources.keys():
		var entry: Dictionary=sources[id]
		var source: Node3D=entry.source.get_ref()
		var proxy: GeometryInstance3D=entry.proxy
		if not is_instance_valid(source) or not source.is_inside_tree():
			proxy.free()
			sources.erase(id)
			continue
		if entry.get("batch",false):
			if source.multimesh!=proxy.multimesh or source.multimesh==null or source.multimesh.instance_count!=entry.instance_count:
				remove_source(id)
				continue
			proxy.visible=BATCH.sync(source,proxy,plane_y)
			continue
		if entry.get("sprite",false):
			proxy.visible=SPRITE.sync(source,proxy,camera)
			continue
		var bounds: AABB=source.global_transform*source.get_aabb()
		# Changed mesh/material may no longer match the registered opaque proxy.
		var compatible: bool=source.mesh==entry.mesh and source.skin==null
		if compatible:
			for i in source.mesh.get_surface_count():
				var mat: Material=source.get_active_material(i)
				if mat!=entry.materials[i] or not mat is StandardMaterial3D or mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:
					compatible=false
					break
		if not compatible:
			remove_source(id)
			continue
		proxy.visible=source.is_visible_in_tree() and sync_geometry(source,entry,bounds)
		proxy.global_transform=source.global_transform
	# Avoid rendering an empty automatic pass; keep explicit manual behavior.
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
	material.set_shader_parameter(parameter("vp"),mirror.get_camera_projection()*Projection(mirror.get_camera_transform().affine_inverse()))

func _exit_tree() -> void:
	if is_instance_valid(material): material.set_shader_parameter(parameter("enabled"),false)
