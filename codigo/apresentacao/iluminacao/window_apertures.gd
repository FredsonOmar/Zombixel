extends RefCounted
## Experimental visual apertures for the authored facade windows.
## Preserve all physics bodies and layout data. Use native sun/moon shadows.
var _active: Dictionary={}
const MAX_WINDOWS := 2
const SKY_RAYS: Array[Vector3]=[
	Vector3(0,0.2,1),Vector3(-0.65,0.25,1),Vector3(0.65,0.25,1),
	Vector3(0,0.75,1),Vector3(-0.65,0.8,1),Vector3(0.65,0.8,1),
	Vector3(0,1.7,1),Vector3(-0.65,1.7,1),Vector3(0.65,1.7,1)]
const SKY_REFRESH_MS:=1000
const SKY_MAX_RAYS_PER_SYNC:=9
var sky_rays_last:=0
var sky_scan_count:=0

const OpticalGlass = preload("res://codigo/apresentacao/iluminacao/window_glass.gdshader")
var _glass_material: ShaderMaterial
var _shadow_material: StandardMaterial3D
const DustShader = preload("res://codigo/apresentacao/iluminacao/window_dust.gdshader")

func sync(buildings: Dictionary, enabled: bool, optical: bool = false) -> void:
	var wanted: Dictionary={}
	if enabled:
		for value: Variant in buildings.values():
			if not is_instance_valid(value) or not value is Node3D or not value.is_inside_tree():
				continue
			var b: Node3D=value
			var state: Vector2i=b.get_meta("cutaway",Vector2i.ZERO)
			if state.x!=1:
				continue
			var key:=b.get_instance_id()
			wanted[key]=true
			if _active.has(key) and _active[key].state==state and _active[key].optical==optical and is_instance_valid(_active[key].holder):
				continue
			_release(key)
			var entry:=_build(b,state.y,optical)
			entry.optical=optical
			entry.state=state
			_active[key]=entry
	for key in _active.keys():
		if not wanted.has(key):
			_release(key)

func _bounds(b: Node3D,m: MeshInstance3D) -> AABB:
	return (b.global_transform.affine_inverse()*m.global_transform)*m.get_aabb()

func _box(holder: Node3D,label: String,lo: Vector3,hi: Vector3,material: Material,floor_index: int) -> void:
	var size:=hi-lo
	if minf(size.x,minf(size.y,size.z))<0.005:
		return
	var m:=MeshInstance3D.new()
	m.name=label
	var mesh:=BoxMesh.new()
	mesh.size=size
	m.mesh=mesh
	m.material_override=material
	m.position=(lo+hi)*0.5
	m.set_meta("floor",floor_index)
	holder.add_child(m)

func _build(b: Node3D,floor_index: int,optical: bool) -> Dictionary:
	var holder:=Node3D.new()
	holder.name="LightingWindowApertures"
	b.add_child(holder)
	var changes: Array[Dictionary]=[]
	var windows: Array[MeshInstance3D]=[]
	var walls: Array[MeshInstance3D]=[]
	for node in b.find_children("*","MeshInstance3D",true,false):
		var m:=node as MeshInstance3D
		if not m.mesh is BoxMesh or int(m.get_meta("floor",-1))!=floor_index or not m.is_visible_in_tree():
			continue
		var a:=_bounds(b,m)
		var plan: Dictionary=b.get_meta("plan",{})
		var size: Vector2=plan.get("size",Vector2.ZERO)
		if m.get_parent()==b and m.mesh.size.is_equal_approx(Vector3(2.4,1.1,0.06)) and absf(a.get_center().z-(size.y*0.5+0.02))<0.02 and absf(a.get_center().y-(floor_index*3.2+1.8))<0.02:
			windows.append(m)
		elif m.get_parent() is StaticBody3D and m.get_parent().get_parent()==b and a.size.y>=3.19 and a.size.y<=3.21:
			walls.append(m)
	var used: Dictionary={}
	for window in windows:
		if changes.size()>=MAX_WINDOWS:
			break
		var w:=_bounds(b,window)
		for wall in walls:
			if used.has(wall.get_instance_id()):
				continue
			var a:=_bounds(b,wall)
			# Authored windows are on the +Z facade. Refuse ambiguous or clipped holes.
			var transform:=b.global_transform.affine_inverse()*wall.global_transform
			if not transform.basis.is_equal_approx(Basis.IDENTITY):
				continue
			if absf(a.end.z-w.position.z)>0.15 or a.size.z>0.5 or a.size.z<0.12:
				continue
			if w.position.x<a.position.x+0.10 or w.end.x>a.end.x-0.10 or w.position.y<a.position.y+0.10 or w.end.y>a.end.y-0.10:
				continue
			var mat:=wall.get_active_material(0)
			if mat==null:
				continue
			var z0:=a.position.z
			var z1:=a.end.z
			_box(holder,"JambLeft",a.position,Vector3(w.position.x,a.end.y,z1),mat,floor_index)
			_box(holder,"JambRight",Vector3(w.end.x,a.position.y,z0),a.end,mat,floor_index)
			_box(holder,"Sill",Vector3(w.position.x,a.position.y,z0),Vector3(w.end.x,w.position.y,z1),mat,floor_index)
			_box(holder,"Lintel",Vector3(w.position.x,w.end.y,z0),Vector3(w.end.x,a.end.y,z1),mat,floor_index)
			var trim:=StandardMaterial3D.new()
			trim.albedo_color=Color("5d615e")
			trim.roughness=0.72
			var frame_z0:=z1-0.065
			var frame_z1:=z1+0.035
			const T:=0.065
			_box(holder,"FrameLeft",Vector3(w.position.x,w.position.y,frame_z0),Vector3(w.position.x+T,w.end.y,frame_z1),trim,floor_index)
			_box(holder,"FrameRight",Vector3(w.end.x-T,w.position.y,frame_z0),Vector3(w.end.x,w.end.y,frame_z1),trim,floor_index)
			_box(holder,"FrameBottom",Vector3(w.position.x+T,w.position.y,frame_z0),Vector3(w.end.x-T,w.position.y+T,frame_z1),trim,floor_index)
			_box(holder,"FrameTop",Vector3(w.position.x+T,w.end.y-T,frame_z0),Vector3(w.end.x-T,w.end.y,frame_z1),trim,floor_index)
			_box(holder,"Mullion",Vector3(w.get_center().x-T*0.5,w.position.y+T,frame_z0),Vector3(w.get_center().x+T*0.5,w.end.y-T,frame_z1),trim,floor_index)
			changes.append({"wall":weakref(wall),"window":weakref(window),"wall_shadow":wall.cast_shadow,"window_shadow":window.cast_shadow,"window_material":window.material_override,"floor":floor_index})
			wall.hide()
			wall.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			# The solid collision still represents an intact window barrier.
			# Transparent glass is visual only, not colored shadow transmission.
			var glass:=StandardMaterial3D.new()
			glass.albedo_color=Color(0.55,0.73,0.77,0.16)
			glass.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
			glass.roughness=0.22
			glass.metallic=0.0
			window.material_override=_optical_material() if optical else glass
			if optical:
				_add_transmission_shadow(holder,w,floor_index)
			window.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			used[wall.get_instance_id()]=true
			break
	return {"holder":holder,"changes":changes,"building":weakref(b)}

func _release(key: int) -> void:
	if not _active.has(key):
		return
	var entry: Dictionary=_active[key]
	var b: Variant=entry.building.get_ref()
	for change in entry.changes:
		var wall: Variant=change.wall.get_ref()
		var window: Variant=change.window.get_ref()
		var state: Vector2i=b.get_meta("cutaway",Vector2i.ZERO) if is_instance_valid(b) else Vector2i.ZERO
		var visible: bool=state.x!=1 or change.floor<=state.y
		if is_instance_valid(wall):
			wall.visible=visible
			wall.cast_shadow=change.wall_shadow
		if is_instance_valid(window):
			window.visible=visible
			window.cast_shadow=change.window_shadow
			window.material_override=change.window_material
	if is_instance_valid(entry.holder):
		entry.holder.free()
	_active.erase(key)

func _optical_material() -> ShaderMaterial:
	if _glass_material==null:
		_glass_material=ShaderMaterial.new()
		_glass_material.shader=OpticalGlass
	return _glass_material

func _add_transmission_shadow(holder: Node3D,bounds: AABB,floor_index: int) -> void:
	# Native alpha-hash shadow: neutral approximate transmittance, not refraction.
	if _shadow_material==null:
		_shadow_material=StandardMaterial3D.new()
		_shadow_material.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_HASH
		_shadow_material.albedo_color=Color(1,1,1,0.14)
		_shadow_material.cull_mode=BaseMaterial3D.CULL_DISABLED
		_shadow_material.alpha_hash_scale=0.3
	var m:=MeshInstance3D.new()
	m.name="GlassTransmissionShadow"
	var quad:=QuadMesh.new()
	quad.size=Vector2(bounds.size.x,bounds.size.y)
	m.mesh=quad
	m.material_override=_shadow_material
	m.position=bounds.get_center()
	m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	m.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
	m.set_meta("floor",floor_index)
	holder.add_child(m)

# Local aerosols use the existing native volumetric lighting and shadow maps.
# No additional lights or fake emissive shafts. The holder owns their lifecycle.
func sync_scatter(enabled: bool, sun: DirectionalLight3D, cloudiness: float, density: float) -> void:
	for entry: Dictionary in _active.values():
		if not is_instance_valid(entry.holder):
			continue
		if not enabled:
			for volume in entry.get("dust",[]):
				if is_instance_valid(volume):
					volume.free()
			entry.erase("dust")
			continue
		if not entry.has("dust"):
			entry.dust=_build_dust(entry)
		var building: Node3D=entry.building.get_ref() as Node3D
		if not is_instance_valid(building):
			continue
		var normal:=building.global_basis.z.normalized()
		var incidence:=maxf(0.0,normal.dot(sun.global_basis.z.normalized()))
		var gate:=smoothstep(0.02,0.25,sun.light_energy)*smoothstep(0.0,0.18,incidence)
		var value:=clampf(density,0.0,0.06)*gate*lerpf(1.0,0.25,smoothstep(0.55,1.0,cloudiness))
		for volume: FogVolume in entry.dust:
			volume.visible=value>0.0001
			if not is_equal_approx(float(volume.get_meta("density",-1.0)),value):
				volume.material.set_shader_parameter("dust_density",value)
				volume.set_meta("density",value)

func _build_dust(entry: Dictionary) -> Array[FogVolume]:
	var result: Array[FogVolume]=[]
	var b: Node3D=entry.building.get_ref() as Node3D
	if not is_instance_valid(b):
		return result
	var plan: Dictionary=b.get_meta("plan",{})
	var footprint: Vector2=plan.get("size",Vector2.ZERO)
	if footprint.x<2.0 or footprint.y<2.0:
		return result
	for change in entry.changes:
		var window: MeshInstance3D=change.window.get_ref() as MeshInstance3D
		if not is_instance_valid(window):
			continue
		var w:=_bounds(b,window)
		var floor_y:=float(change.floor)*3.2
		var low:=Vector3(maxf(-footprint.x*0.5+0.32,w.position.x-1.0),floor_y+0.08,maxf(-footprint.y*0.5+0.32,w.position.z-6.0))
		var high:=Vector3(minf(footprint.x*0.5-0.32,w.end.x+1.0),floor_y+3.05,minf(footprint.y*0.5-0.32,w.position.z-0.28))
		if minf(high.x-low.x,minf(high.y-low.y,high.z-low.z))<0.3:
			continue
		var volume:=FogVolume.new()
		volume.name="WindowDust"
		volume.shape=RenderingServer.FOG_VOLUME_SHAPE_BOX
		volume.size=high-low
		volume.position=(high+low)*0.5
		var material:=ShaderMaterial.new()
		material.shader=DustShader
		material.set_shader_parameter("dust_density",0.0)
		volume.material=material
		volume.hide()
		entry.holder.add_child(volume)
		result.append(volume)
	return result

# Broad diffuse skylight proxy, separate from the directional sun.
# At most two shadowed emitters per active building, no extra GI volumes.
func sync_skylight(enabled: bool, color: Color, daylight: float, strength: float, sky_visibility:bool=false) -> void:
	sky_rays_last=0
	for entry: Dictionary in _active.values():
		if not is_instance_valid(entry.holder):
			continue
		if not enabled:
			for light in entry.get("skylight",[]):
				if is_instance_valid(light):
					light.free()
			entry.erase("skylight")
			continue
		if not entry.has("skylight"):
			entry.skylight=_build_skylight(entry)
		var energy:=clampf(strength,0.0,1.0)*clampf(daylight,0.0,1.0)
		for light: SpotLight3D in entry.skylight:
			light.light_color=color
			var access:=1.0
			if sky_visibility and energy>0.001:
				var now:=Time.get_ticks_msec()
				if now>=int(light.get_meta("sky_refresh_at",0)) and sky_rays_last+SKY_RAYS.size()<=SKY_MAX_RAYS_PER_SYNC:
					light.set_meta("sky_access",_sample_sky(entry,light))
					light.set_meta("sky_refresh_at",now+SKY_REFRESH_MS)
				access=float(light.get_meta("sky_access",1.0))
			else:
				light.remove_meta("sky_access")
				light.remove_meta("sky_refresh_at")
			# Residual approximates unmodeled diffuse bounce from surroundings.
			light.light_energy=energy*float(light.get_meta("area_factor",1.0))*lerpf(0.15,1.0,access)
			light.visible=light.light_energy>0.001

func _build_skylight(entry: Dictionary) -> Array[SpotLight3D]:
	var result: Array[SpotLight3D]=[]
	var b: Node3D=entry.building.get_ref() as Node3D
	if not is_instance_valid(b):
		return result
	var plan: Dictionary=b.get_meta("plan",{})
	for change in entry.changes:
		var window: MeshInstance3D=change.window.get_ref() as MeshInstance3D
		if not is_instance_valid(window):
			continue
		var w:=_bounds(b,window)
		var center:=w.get_center()
		# Origin just inside the inner facade; wall and mullion geometry remain.
		var position:=Vector3(center.x,center.y,w.position.z-0.45)
		var rect:=Rect2()
		var best_gap:=3.0
		for room: Dictionary in plan.get("rooms",[]):
			if int(room.floor)!=int(change.floor):
				continue
			var r: Rect2=room.rect
			if position.x<r.position.x+0.20 or position.x>r.end.x-0.20 or position.z<r.position.y:
				continue
			var gap:=maxf(0.0,position.z-r.end.y)
			if gap>=best_gap:
				continue
			var corridor:=Rect2(position.x-0.16,r.end.y-0.03,0.32,gap+0.04)
			var blocked:=false
			if gap>0.0:
				for wall: Dictionary in plan.get("walls",[]):
					if int(wall.floor)==int(change.floor) and Rect2(wall.rect).intersects(corridor):
						blocked=true
						break
			if blocked:
				continue
			best_gap=gap
			rect=r
			rect.end.y=maxf(r.end.y,position.z+0.04)
		if rect.size.x<=0.0:
			continue
		var direction:=Vector3(0,-1.35,-1).normalized()
		var angle:=deg_to_rad(33.0)
		var lo:=Vector3(rect.position.x,float(change.floor)*3.2,rect.position.y)
		var hi:=Vector3(rect.end.x,(float(change.floor)+1.0)*3.2,rect.end.y)
		var reach:=4.5
		var ground_slab:=false
		if int(change.floor)==0:
			for slab: Dictionary in plan.get("slabs",[]):
				if int(slab.floor)==0 and Rect2(slab.rect).encloses(rect):
					ground_slab=true
					break
		# Constrain cone sides, ceiling and far wall. Allow floor contact only
		# for ground floor (no lower occupied storey); otherwise stay above slab.
		for axis_index in range(3):
			for side: float in [-1.0,1.0]:
				var axis:=Vector3.ZERO
				axis[axis_index]=side
				var cosine:=clampf(direction.dot(axis),-1.0,1.0)
				var extent:=1.0 if cosine>=cos(angle) else maxf(0.0,cosine*cos(angle)+sqrt(maxf(0.0,1.0-cosine*cosine))*sin(angle))
				if extent<=0.0001:
					continue
				var margin:=hi[axis_index]-position[axis_index] if side>0.0 else position[axis_index]-lo[axis_index]
				var padding:float=-1.8 if axis_index==1 and side<0.0 and ground_slab else 0.025
				reach=minf(reach,maxf(0.0,margin-padding)/extent)
		if reach<0.45:
			continue
		var light:=SpotLight3D.new()
		light.name="WindowDiffuseSky"
		entry.holder.add_child(light)
		light.position=position
		light.look_at(b.to_global(position+direction))
		light.spot_angle=33.0
		light.spot_range=reach
		light.spot_attenuation=1.3
		light.spot_angle_attenuation=0.6
		light.light_size=0.18
		light.light_specular=0.0
		light.light_volumetric_fog_energy=0.0
		light.light_indirect_energy=0.0
		light.light_bake_mode=Light3D.BAKE_DISABLED
		light.shadow_enabled=true
		light.shadow_bias=0.035
		light.shadow_normal_bias=0.16
		light.shadow_blur=1.2
		light.set_meta("receiver_rect",rect)
		light.set_meta("solar_glass_bounds",w)
		var wall: MeshInstance3D=change.wall.get_ref() as MeshInstance3D
		if is_instance_valid(wall):
			light.set_meta("solar_wall_bounds",_bounds(b,wall))
		light.set_meta("solar_optical",entry.get("optical",false))
		light.set_meta("ground_slab",ground_slab)
		light.set_meta("area_factor",clampf(w.size.x*w.size.y/2.64,0.0,1.0))
		light.light_energy=0.0
		light.hide()
		result.append(light)
	return result

# Sample the outward upper hemisphere of the authored pane. Start just outside
# the actual facade, preserving all other collision geometry. No sun-ray changes.
func _sample_sky(entry:Dictionary,light:SpotLight3D)->float:
	var b:Node3D=entry.building.get_ref() as Node3D
	if not is_instance_valid(b) or not light.has_meta("solar_wall_bounds"):return 1.0
	var wall:AABB=light.get_meta("solar_wall_bounds")
	var pane:AABB=light.get_meta("solar_glass_bounds")
	var center:=pane.get_center()
	var space:=b.get_world_3d().direct_space_state
	var clear_weight:=0.0
	var total_weight:=0.0
	for i in range(SKY_RAYS.size()):
		var d:=SKY_RAYS[i].normalized()
		var origin:=b.to_global(Vector3(center.x+float(i%3-1)*pane.size.x*0.25,center.y,wall.end.z+0.035))
		var direction:Vector3=(b.global_basis*d).normalized()
		var q:=PhysicsRayQueryParameters3D.create(origin,origin+direction*24.0,1)
		q.hit_from_inside=true
		var weight:float=d.z
		total_weight+=weight
		sky_rays_last+=1
		if space.intersect_ray(q).is_empty():clear_weight+=weight
	sky_scan_count+=1
	return clampf(clear_weight/maxf(total_weight,0.001),0.0,1.0)
