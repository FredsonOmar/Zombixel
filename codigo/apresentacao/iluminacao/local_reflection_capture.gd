extends Node
## One viewport, one occupied room, one complete cubemap published per capture.
## This laboratory manager accepts only simple, explicitly opted-in receivers.
const SHADER=preload("res://codigo/apresentacao/iluminacao/local_reflection_pbr.gdshader")
const ANISO_SHADER=preload("res://codigo/apresentacao/iluminacao/local_reflection_anisotropic.gdshader")
const RECEIVER_LAYER:=1<<17
const CAPTURE_LAYER:=1<<16
const DIRECTIONS:Array[Vector3]=[Vector3.RIGHT,Vector3.LEFT,Vector3.UP,Vector3.DOWN,Vector3.BACK,Vector3.FORWARD]
const UPS:Array[Vector3]=[Vector3.UP,Vector3.UP,Vector3.FORWARD,Vector3.BACK,Vector3.UP,Vector3.UP]
const GGXQueue=preload("res://codigo/apresentacao/iluminacao/reflection_ggx_queue.gd")
var ggx_enabled:=true
var ggx:Node
var filtering:=false
var filter_generation:=0
var viewport:SubViewport
var eye:Camera3D
var cube:Cubemap
var previous_cube:Cubemap
var blend:=1.0
const BLEND_SECONDS:=0.30
var faces:Array[Image]=[]
var receivers:Array[Dictionary]=[]
var proxies:Array[Node3D]=[]
var key:Array=[]
var pending:=false
var gap:=0
var captures:=0
var canceled:=0
var max_read_ms:=0.0
var published_generation:=0
var generation:=0
var camera_ref:WeakRef
var camera_mask:=0
var env:Environment
var center:Vector3
var bounds:AABB
var refresh_at:=0
const REFRESH_MS:=2500
const MAX_AGE_MS:=30000
var adaptive_refresh:=false
var frame_ema_ms:=16.0
var published_signature:Array=[]
var requested_signature:Array=[]
var capture_signature:Array=[]
var published_at:=0
var revision:=0
var capture_gap:=3
var deferred_refreshes:=0
var warming:=false
var warmed:=false
var cache_enabled:=false
var automatic_metal: Array[Material]=[]
var active_cutaway:=Vector2i.ZERO
const CACHE_LIMIT:=3
var _cache:Dictionary={}
var cache_hits:=0
var cache_evictions:=0
var cache_serial:=0
var _active_building:WeakRef

# Cache only complete, compatible captures from still-loaded buildings.
func _cache_key()->String:
	return str(key.slice(0,3))

func _prune_cache(stream:Node3D)->void:
	if not cache_enabled or not is_instance_valid(stream):
		_cache.clear()
		return
	var loaded:Dictionary=stream.get("building_nodes")
	var ids:Dictionary={}
	for b in loaded.values():
		if is_instance_valid(b) and b.is_inside_tree():ids[b.get_instance_id()]=true
	var now:=Time.get_ticks_msec()
	for k in _cache.keys():
		var e:Dictionary=_cache[k]
		var b:Node3D=e.building.get_ref() as Node3D
		if not is_instance_valid(b) or not ids.has(b.get_instance_id()) or now-int(e.time)>=MAX_AGE_MS:
			_cache.erase(k)

func _store_cache()->void:
	if not cache_enabled or key.is_empty() or cube==null or _active_building==null:return
	cache_serial+=1
	_cache[_cache_key()]={"cube":cube,"building":_active_building,"signature":published_signature.duplicate(),"time":published_at,"serial":cache_serial,"bounds":bounds,"ggx":ggx_enabled}
	while _cache.size()>CACHE_LIMIT:
		var victim:Variant=null
		for k in _cache:
			if victim==null or int(_cache[k].serial)<int(_cache[victim].serial):victim=k
		_cache.erase(victim)
		cache_evictions+=1

func _restore_cached()->bool:
	if not cache_enabled:return false
	var k:=_cache_key()
	if not _cache.has(k):return false
	var e:Dictionary=_cache[k]
	if e.signature!=requested_signature or e.bounds!=bounds or e.ggx!=ggx_enabled or Time.get_ticks_msec()-int(e.time)>=MAX_AGE_MS:
		_cache.erase(k)
		return false
	cache_serial+=1
	e.serial=cache_serial
	generation+=1
	capture_signature=requested_signature.duplicate()
	_publish(e.cube,false,int(e.time))
	cache_hits+=1
	return true


# Invoke explicitly during a loading screen; no hidden work in a live room.
func begin_filter_warmup()->bool:
	if not is_instance_valid(ggx) or not key.is_empty() or ggx.busy or warmed:return false
	var raw:Array[Image]=[]
	for i in range(6):
		var im:=Image.create(128,128,false,Image.FORMAT_RGBH)
		im.fill(Color(0.18,0.18,0.18))
		im.generate_mipmaps()
		raw.append(im)
	var source:=Cubemap.new()
	if source.create_from_images(raw)!=OK:return false
	warming=ggx.begin(source,raw)
	return warming


# Explicit invalidation for known material/lighting changes.
func invalidate_capture()->void:
	revision+=1
	_cache.clear()

func _signature(minute:float,cloud:float,source_env:Environment)->Array:
	var m:=fposmod(minute,1440.0)
	return [floori(m/15.0),floori(clampf(cloud,0.0,1.0)*10.0),
		roundi(source_env.ambient_light_energy*20.0),source_env.ambient_light_color.to_html(false),
		revision]

func _should_refresh(now:int)->bool:
	if now<refresh_at:return false
	if not adaptive_refresh:return true
	var dirty:=requested_signature!=published_signature
	var overdue:=now-published_at>=MAX_AGE_MS
	if not dirty and not overdue:return false
	if frame_ema_ms>24.0 and not overdue:
		deferred_refreshes+=1
		return false
	return true

func _ready():
	ggx=GGXQueue.new()
	add_child(ggx)
	RenderingServer.frame_post_draw.connect(_on_draw)
func _exit_tree():
	if RenderingServer.frame_post_draw.is_connected(_on_draw):
		RenderingServer.frame_post_draw.disconnect(_on_draw)
	release()
	_cache.clear()
func sync(stream:Node3D, source_env:Environment, minute:float, cloud:float, enabled:bool) -> void:
	_prune_cache(stream if enabled else null)
	if warming and not enabled:
		return
	var selected:=_select(stream) if enabled and is_instance_valid(stream) else {}
	if selected.is_empty():
		release()
		return
	var building:Node3D=selected.building
	var rect:Rect2=selected.rect
	var camera:=get_viewport().get_camera_3d()
	if camera==null or not building.global_basis.is_equal_approx(Basis.IDENTITY):
		release()
		return
	var wanted:Array=[building.get_instance_id(),selected.floor,selected.id,camera.get_instance_id(),building.get_meta("cutaway",Vector2i.ZERO)]
	requested_signature=_signature(minute,cloud,source_env)+[building.get_meta("cutaway",Vector2i.ZERO)]
	if wanted!=key:
		release()
		var candidates:=_receivers(building,rect,selected.floor,selected.get("stair",false))
		if candidates.is_empty():
			return
		key=wanted
		_active_building=weakref(building)
		active_cutaway=building.get_meta("cutaway",Vector2i.ZERO)
		camera_ref=weakref(camera)
		camera_mask=camera.cull_mask
		camera.cull_mask=camera_mask & ~(CAPTURE_LAYER|RECEIVER_LAYER)
		center=building.to_global(Vector3(rect.get_center().x,selected.floor*3.2+(2.4 if selected.get("stair",false) else 1.5),rect.get_center().y))
		bounds=AABB(building.to_global(Vector3(rect.position.x,selected.floor*3.2,rect.position.y)),Vector3(rect.size.x,6.4 if selected.get("stair",false) else 3.2,rect.size.y))
		for item:Dictionary in candidates:
			var m:MeshInstance3D=item.node
			receivers.append({"node":weakref(m),"original":item.material,"shader":null,"layers":1})
		_make_proxies(building,selected.floor)
		viewport=SubViewport.new()
		viewport.size=Vector2i(128,128)
		viewport.world_3d=building.get_world_3d()
		viewport.use_hdr_2d=true
		viewport.render_target_update_mode=SubViewport.UPDATE_DISABLED
		add_child(viewport)
		eye=Camera3D.new()
		viewport.add_child(eye)
		eye.cull_mask=0xfffff
		eye.fov=90.0
		eye.near=0.05
		eye.far=36.0
		eye.current=true
		requested_signature=_signature(minute,cloud,source_env)+[building.get_meta("cutaway",Vector2i.ZERO)]
		if not _restore_cached():_start(source_env)
	elif not filtering and not pending and faces.is_empty() and previous_cube==null and _should_refresh(Time.get_ticks_msec()):
		_start(source_env)
func _select(stream:Node3D)->Dictionary:
	var focus:Vector3=stream.get("focus")
	if not focus.is_finite():return {}
	for b in stream.get("building_nodes").values():
		if not is_instance_valid(b) or not b.is_inside_tree():continue
		var state:Vector2i=b.get_meta("cutaway",Vector2i.ZERO)
		if state.x!=1:continue
		var plan:Dictionary=b.get_meta("plan",{})
		var local:Vector3=b.to_local(focus)
		if state.y<0 or state.y>=int(plan.get("floors",0)) or local.y<state.y*3.2-0.25 or local.y>=(state.y+1)*3.2:continue
		# Stair volumes are authored separately from rooms. Admit only the
		# exact connected flight, never the entire building footprint.
		for stair:Dictionary in plan.get("stairs",[]):
			var lower:int=stair.floor
			if state.y!=lower and state.y!=lower+1:continue
			var start:Vector3=b.to_local(stair.start)
			var finish:Vector3=b.to_local(stair.end)
			var r:=Rect2(Vector2(minf(start.x,finish.x),minf(start.z,finish.z)),Vector2(absf(start.x-finish.x),absf(start.z-finish.z))).grow(float(stair.width)*0.5+0.18)
			if r.has_point(Vector2(local.x,local.z)) and local.y>=lower*3.2-0.25 and local.y<(lower+2)*3.2:
				return {"building":b,"rect":r,"floor":lower,"id":"stair_"+str(lower),"stair":true}
		for room:Dictionary in plan.get("rooms",[]):
			var r:Rect2=room.rect
			if int(room.floor)==state.y and minf(r.size.x,r.size.y)>1.0 and r.grow(-0.12).has_point(Vector2(local.x,local.z)):
				return {"building":b,"rect":r,"floor":state.y,"id":room.id}
	return {}
func _receivers(b:Node3D,rect:Rect2,floor_index:int, stair:bool=false)->Array[Dictionary]:
	var result:Array[Dictionary]=[]
	for node in b.find_children("*","MeshInstance3D",true,false):
		var m:=node as MeshInstance3D
		var auto_allowed:bool=stair and str(m.name).begins_with("StairHandrail") and m.mesh is BoxMesh and automatic_metal.has(m.material_override)
		if not (m.get_meta("local_reflection_opt_in",false) or auto_allowed) or not m.is_visible_in_tree() or m.layers!=1:continue
		if stair and (not str(m.name).begins_with("StairHandrail") or int(m.get_meta("floor",-1))!=floor_index):continue
		var mat:=m.material_override as StandardMaterial3D
		if mat==null or mat.metallic<0.5  or mat.emission_enabled or mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:continue
		if mat.uv1_triplanar or mat.uv2_triplanar or mat.vertex_color_use_as_albedo or mat.detail_enabled or mat.rim_enabled or mat.clearcoat_enabled or mat.heightmap_enabled:continue
		if mat.normal_enabled and mat.normal_texture==null:continue
		if mat.anisotropy_enabled and mat.anisotropy_flowmap!=null:continue
		if mat.ao_enabled and (mat.ao_texture==null or not is_zero_approx(mat.ao_light_affect) or mat.ao_texture_channel!=BaseMaterial3D.TEXTURE_CHANNEL_RED or mat.ao_on_uv2):continue
		var a:AABB=(b.global_transform.affine_inverse()*m.global_transform)*m.get_aabb()
		if not rect.grow(-0.04).encloses(Rect2(Vector2(a.position.x,a.position.z),Vector2(a.size.x,a.size.z))) or a.position.y<floor_index*3.2 or a.end.y>(floor_index+(2 if stair else 1))*3.2:continue
		result.append({"node":m,"material":mat})
		if result.size()>=8:break
	return result
func _make_proxies(b:Node3D,floor_index:int)->void:
	var roof:=b.get_node_or_null("Roof")
	for node in b.find_children("*","MeshInstance3D",true,false):
		var source:=node as MeshInstance3D
		if source.mesh==null or source.is_visible_in_tree() or source.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:continue
		var structural:bool=(is_instance_valid(roof) and roof.is_ancestor_of(source) and source.visible) or (int(source.get_meta("floor",-1))==floor_index+1 and (str(source.name).begins_with("Floor") or str(source.name).begins_with("Wall")))
		if not structural:continue
		var proxy:=MeshInstance3D.new()
		proxy.mesh=source.mesh
		proxy.material_override=source.material_override
		for k in range(source.get_surface_override_material_count()):
			proxy.set_surface_override_material(k,source.get_surface_override_material(k))
		proxy.layers=CAPTURE_LAYER
		proxy.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		proxy.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
		b.add_child(proxy)
		proxy.global_transform=source.global_transform
		proxies.append(proxy)
func _start(source_env:Environment)->void:
	capture_signature=requested_signature.duplicate()
	capture_gap=clampi(ceili(frame_ema_ms/5.0),3,8) if adaptive_refresh else 3
	env=source_env.duplicate()
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure=1.0
	env.ssr_enabled=false
	env.ssil_enabled=false
	env.ssao_enabled=false
	env.volumetric_fog_enabled=false
	env.fog_enabled=false
	eye.environment=env
	faces.clear()
	generation+=1
	gap=0
	_schedule_face()
func _schedule_face()->void:
	var i:=faces.size()
	eye.global_position=center
	eye.look_at(center+DIRECTIONS[i],UPS[i])
	viewport.render_target_update_mode=SubViewport.UPDATE_ONCE
	pending=true
func _process(_delta:float)->void:
	if warming:
		if ggx.busy:return
		warmed=ggx.take()!=null
		warming=false
	if _delta>0.0:frame_ema_ms=lerpf(frame_ema_ms,clampf(_delta*1000.0,1.0,100.0),0.08)
	if filtering:
		if ggx.busy:return
		var finished:Cubemap=ggx.take()
		filtering=false
		if finished==null or filter_generation!=generation or key.is_empty():
			release()
			return
		_publish(finished)
	if previous_cube!=null:
		blend=minf(1.0,blend+maxf(0.0,_delta)/BLEND_SECONDS)
		for item:Dictionary in receivers:
			var shader:ShaderMaterial=item.shader
			if shader!=null:
				shader.set_shader_parameter("capture_blend",blend)
				if blend>=1.0:shader.set_shader_parameter("previous_cube",cube)
		if blend>=1.0:previous_cube=null
	if not is_instance_valid(viewport) or pending or faces.is_empty():return
	gap-=1
	if gap<=0:_schedule_face()
func _on_draw()->void:
	if not pending or not is_instance_valid(viewport):return
	pending=false
	var start:=Time.get_ticks_usec()
	var im:=viewport.get_texture().get_image()
	if im==null or im.is_empty():
		release()
		return
	im.flip_x()
	im.generate_mipmaps()
	faces.append(im)
	max_read_ms=maxf(max_read_ms,float(Time.get_ticks_usec()-start)/1000.0)
	if faces.size()<6:
		gap=capture_gap
		return
	var next:=Cubemap.new()
	if next.create_from_images(faces)!=OK:
		release()
		return
	if ggx_enabled:
		filter_generation=generation
		if not ggx.begin(next,faces):
			release()
			return
		filtering=true
		faces.clear()
		return
	_publish(next)

func _publish(next:Cubemap, fresh:bool=true, cached_time:int=0)->void:
	previous_cube=cube
	blend=0.0 if previous_cube!=null else 1.0
	cube=next
	for item:Dictionary in receivers:
		var m:=item.node.get_ref() as MeshInstance3D
		if not is_instance_valid(m):continue
		if m.material_override!=item.original and m.material_override!=item.shader:continue
		var mat:StandardMaterial3D=item.original
		var shader:ShaderMaterial=item.shader
		if shader==null:
			shader=ShaderMaterial.new()
			shader.shader=ANISO_SHADER if mat.anisotropy_enabled else SHADER
			shader.set_shader_parameter("base_color",mat.albedo_color)
			shader.set_shader_parameter("surface_metallic",mat.metallic)
			shader.set_shader_parameter("surface_roughness",mat.roughness)
			shader.set_shader_parameter("surface_specular",mat.metallic_specular)
			shader.set_shader_parameter("surface_anisotropy",mat.anisotropy if mat.anisotropy_enabled else 0.0)
			shader.set_shader_parameter("has_metallic",mat.metallic_texture!=null)
			shader.set_shader_parameter("has_roughness",mat.roughness_texture!=null)
			if mat.metallic_texture!=null:
				shader.set_shader_parameter("metallic_map",mat.metallic_texture)
				shader.set_shader_parameter("metallic_channel",_channel(mat.metallic_texture_channel))
			if mat.roughness_texture!=null:
				shader.set_shader_parameter("roughness_map",mat.roughness_texture)
				shader.set_shader_parameter("roughness_channel",_channel(mat.roughness_texture_channel))
			shader.set_shader_parameter("uv_scale",Vector2(mat.uv1_scale.x,mat.uv1_scale.y))
			shader.set_shader_parameter("uv_offset",Vector2(mat.uv1_offset.x,mat.uv1_offset.y))
			shader.set_shader_parameter("has_albedo",mat.albedo_texture!=null)
			shader.set_shader_parameter("has_normal",mat.normal_enabled)
			shader.set_shader_parameter("has_ao",mat.ao_enabled)
			if mat.albedo_texture!=null:shader.set_shader_parameter("albedo_map",mat.albedo_texture)
			if mat.normal_enabled:
				shader.set_shader_parameter("normal_map",mat.normal_texture)
				shader.set_shader_parameter("normal_strength",mat.normal_scale)
			if mat.ao_enabled:shader.set_shader_parameter("ao_map",mat.ao_texture)
			shader.set_shader_parameter("room_center",center)
			shader.set_shader_parameter("room_min",bounds.position)
			shader.set_shader_parameter("room_max",bounds.end)
			item.shader=shader
		shader.set_shader_parameter("ggx_prefiltered",ggx_enabled)
		shader.set_shader_parameter("room_cube",cube)
		shader.set_shader_parameter("previous_cube",previous_cube if previous_cube!=null else cube)
		shader.set_shader_parameter("capture_blend",blend)
		m.material_override=shader
	faces.clear()
	if fresh:captures+=1
	published_generation=generation
	published_signature=capture_signature.duplicate()
	published_at=Time.get_ticks_msec() if fresh else cached_time
	refresh_at=published_at+REFRESH_MS
	if fresh:_store_cache()
func release()->void:
	warming=false
	if filtering or pending or not faces.is_empty():canceled+=1
	filtering=false
	if is_instance_valid(ggx):ggx.cancel()
	pending=false
	faces.clear()
	for item:Dictionary in receivers:
		var m:=item.node.get_ref() as MeshInstance3D
		if is_instance_valid(m):
			if m.material_override==item.shader:m.material_override=item.original
	receivers.clear()
	for proxy in proxies:
		if is_instance_valid(proxy):proxy.free()
	proxies.clear()
	var cam:Camera3D=camera_ref.get_ref() as Camera3D if camera_ref!=null else null
	if is_instance_valid(cam):cam.cull_mask=camera_mask
	camera_ref=null
	if is_instance_valid(viewport):viewport.free()
	viewport=null
	eye=null
	cube=null
	previous_cube=null
	blend=1.0
	env=null
	key.clear()
	_active_building=null
	published_signature.clear()
	capture_signature.clear()
	requested_signature.clear()

func _channel(channel:int)->Vector4:
	match channel:
		BaseMaterial3D.TEXTURE_CHANNEL_RED:return Vector4(1,0,0,0)
		BaseMaterial3D.TEXTURE_CHANNEL_GREEN:return Vector4(0,1,0,0)
		BaseMaterial3D.TEXTURE_CHANNEL_BLUE:return Vector4(0,0,1,0)
		BaseMaterial3D.TEXTURE_CHANNEL_ALPHA:return Vector4(0,0,0,1)
		_:return Vector4(0.33333334,0.33333334,0.33333334,0)

func prepare_cutaways()->void:
	if key.is_empty():return
	var b:Node3D=_active_building.get_ref() as Node3D if _active_building!=null else null
	if not is_instance_valid(b) or b.get_meta("cutaway",Vector2i.ZERO)!=active_cutaway:
		release()
