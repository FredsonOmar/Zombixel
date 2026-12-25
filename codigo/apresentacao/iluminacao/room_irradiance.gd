extends "res://codigo/apresentacao/iluminacao/local_irradiance_samples.gd"
## Opt-in automatic sampling of solid, opaque surfaces of one revealed room.
## Uses actual physics hits, not imaginary walls at room bounds.
var _building: WeakRef
var _room := Rect2()
var _floor := -1
var _refresh_clock := 0.0
var _markers: Array[Marker3D] = []
var scan_count := 0
var inward_bounce := false
var _solar: WeakRef
var solar_energy := 0.0
var solar_candidates := 0
var _solar_blockers: Array[WeakRef]=[]
const SOLAR_DISTANCE := 32.0
const SOLAR_GAIN := 0.20
const SOLAR_RAYS := [Vector2(0.22,0.28),Vector2(0.78,0.28),Vector2(0.22,0.72),Vector2(0.78,0.72),Vector2(0.38,0.5),Vector2(0.62,0.5)]

func bind_solar(sun: DirectionalLight3D) -> void:
	if (_solar.get_ref() if _solar!=null else null)==sun:
		return
	_solar=weakref(sun) if is_instance_valid(sun) else null
	_solar_blockers.clear()
	_refresh_clock=1.0
	if _solar==null:
		solar_energy=0.0
		solar_candidates=0
		for sample in _samples:
			sample.lamp.light_energy=0.0
			sample.lamp.hide()

@export var portal_transfer_enabled: bool = false
const PORTAL_GAIN := 0.16
const PORTAL_ANGLE := 35.0
const PORTAL_MAX_GAP := 2.5
const PORTAL_MAX_PATH := 4.0
var portal_active := false
var portal_aperture_geometry := false
var _portal_position := Vector3.ZERO
const PORTAL_RAY_BUDGET := 45
const PORTAL_RELAY_BUDGET := 90
const PORTAL_MAX_SHARE := 0.45
@export var portal_calibrated: bool = true
var portal_energy: float = 0.0
var portal_sample_index: int = -1
var _portal_ray_count: int = 0
@export var confine_bounce_to_room: bool = true
@export_range(30.0,75.0,1.0) var confined_half_angle: float = 55.0
const MIN_BOUNCE_RANGE := 0.25
const POSITION_BLEND := 0.35
@export_range(1, 4, 1) var sample_limit: int = 4
const FLOOR_HEIGHT := 3.2
const RAYS = [Vector2.ZERO,Vector2(-0.33,0),Vector2(0.33,0),Vector2(0,-0.33),Vector2(0,0.33),Vector2(-0.65,0),Vector2(0.65,0),Vector2(0,-0.65),Vector2(0,0.65),Vector2(-0.45,-0.45),Vector2(0.45,-0.45),Vector2(-0.45,0.45),Vector2(0.45,0.45)]

func bind_room(building: Node3D, floor_index: int, room: Rect2, source: SpotLight3D) -> bool:
	if not is_instance_valid(building) or not building.is_inside_tree() or not is_instance_valid(source) or not source.is_inside_tree() or source.get_world_3d()!=get_world_3d() or building.get_world_3d()!=get_world_3d() or room.size.x<0.8 or room.size.y<0.8 or floor_index<0:
		clear_room()
		return false
	if _building != null and _building.get_ref()==building and _room==room and _floor==floor_index and _source!=null and _source.get_ref()==source:
		return true
	clear_room()
	_building=weakref(building)
	_room=room
	_floor=floor_index
	bind_source(source)
	_refresh_clock=1.0
	return true

func clear_room() -> void:
	solar_energy=0.0
	solar_candidates=0
	_solar_blockers.clear()
	portal_active=false
	portal_energy=0.0
	portal_sample_index=-1
	clear_samples()
	for m in _markers:
		if is_instance_valid(m):
			m.free()
	_markers.clear()
	_building=null
	_floor=-1
	bind_source(null)

func _physics_process(delta: float) -> void:
	var building: Node3D = _building.get_ref() as Node3D if _building!=null else null
	var source: SpotLight3D = _source.get_ref() as SpotLight3D if _source!=null else null
	if not is_instance_valid(building) or not building.is_inside_tree() or not is_instance_valid(source) or not source.is_inside_tree():
		if _building!=null:
			clear_room()
		return
	var cutaway: Vector2i = building.get_meta("cutaway",Vector2i.ZERO)
	var local := building.to_local(source.global_position)
	if cutaway!=Vector2i(1,_floor) or not _room.has_point(Vector2(local.x,local.z)) or local.y<_floor*FLOOR_HEIGHT or local.y>=(_floor+1)*FLOOR_HEIGHT:
		clear_room()
		return
	_refresh_clock+=delta
	if _refresh_clock>=0.25:
		_refresh_clock=0.0
		_scan(building,source)
	super._physics_process(delta)

func _surface(body: Object) -> MeshInstance3D:
	if not body is StaticBody3D:
		return null
	if body.get_parent() is MeshInstance3D:
		return body.get_parent()
	for child in body.get_children():
		if child is MeshInstance3D:
			return child
	return null

func _scan(building: Node3D, source: SpotLight3D) -> void:
	scan_count+=1
	var candidates: Array[Dictionary]=[]
	if source.is_visible_in_tree() and source.light_energy>0.0:
		var basis := source.global_basis.orthonormalized()
		var width := tan(deg_to_rad(source.spot_angle))
		for offset: Vector2 in RAYS:
			var ray := (basis*Vector3(offset.x*width,offset.y*width,-1.0)).normalized()
			var query := PhysicsRayQueryParameters3D.create(source.global_position,source.global_position+ray*source.spot_range,occluder_mask)
			var hit := _room_surface_hit(building,query)
			if hit.is_empty():
				continue
			var mesh := _surface(hit.collider)
			if mesh==null or not building.is_ancestor_of(mesh) or not mesh.is_visible_in_tree() or mesh.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				continue
			if not mesh.mesh is BoxMesh or int(mesh.get_meta("floor",-1))!=_floor:
				continue
			var mat := _bounce_material(mesh)
			if mat==null or mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED or mat.shading_mode==BaseMaterial3D.SHADING_MODE_UNSHADED or mat.metallic>0.5:
				continue
			var pos: Vector3=hit.position
			var normal: Vector3=hit.normal.normalized()
			var inside := building.to_local(pos+normal*0.12)
			if not _room.has_point(Vector2(inside.x,inside.z)):
				continue
			var dist := source.global_position.distance_to(pos)
			var cosine := maxf(0.0,normal.dot(-ray))
			var score := cosine/maxf(1.0,dist*dist)*(1.0-offset.length_squared()*0.6)
			if score<=0.0:
				continue
			var duplicate := false
			for candidate in candidates:
				if candidate.pos.distance_to(pos)<0.65:
					duplicate=true
					break
			if not duplicate:
				var surface_id := mesh.get_instance_id()
				for j in range(_markers.size()):
					if int(_samples[j].get("surface_id",0))==surface_id and _markers[j].global_position.distance_to(pos)<0.35 and (-_markers[j].global_basis.z).dot(normal)>0.999:
						score*=1.15
						break
				candidates.append({"pos":pos,"normal":normal,"color":mat.albedo_color,"score":score,"surface_id":surface_id})
	solar_candidates=0
	if _solar!=null:
		_collect_solar(building,source,candidates)
	candidates.sort_custom(func(a: Dictionary,b: Dictionary)->bool: return a.score>b.score)
	var limit := clampi(sample_limit,1,MAX_SAMPLES)
	if candidates.size()>limit:
		candidates.resize(limit)
	while _markers.size()>limit:
		var sample: Dictionary=_samples.pop_back()
		sample.lamp.free()
		_markers.pop_back().free()
	# Reuse a fixed pool; clear old energy before moving a proxy to another surface.
	while _markers.size()<candidates.size():
		var marker := Marker3D.new()
		add_child(marker)
		_markers.append(marker)
		add_sample(marker,Color.WHITE,0.65)
	for i in range(_markers.size()):
		var sample := _samples[i]
		if i>=candidates.size():
			sample.area=0.0
			sample.target=0.0
			sample.surface_id=0
			sample.lamp.light_energy=0.0
			sample.lamp.hide()
			continue
		var marker := _markers[i]
		# Prefer the closest already selected surface to keep proxy identities stable.
		var best := i
		var cost := INF
		for j in range(i,candidates.size()):
			var distance: float = marker.global_position.distance_squared_to(candidates[j].pos)
			if (-marker.global_basis.z).dot(candidates[j].normal)<0.95:
				distance+=4.0
			if distance<cost:
				cost=distance
				best=j
		var c := candidates[best]
		candidates[best]=candidates[i]
		candidates[i]=c
		var normal: Vector3=c.normal
		var stable: bool = int(sample.get("surface_id",0))==int(c.surface_id) and marker.global_position.distance_to(c.pos)<=0.30 and (-marker.global_basis.z).dot(normal)>0.999
		if stable:
			marker.global_position=marker.global_position.lerp(c.pos,POSITION_BLEND)
		else:
			sample.lamp.light_energy=0.0
			sample.lamp.hide()
			marker.global_position=c.pos
		sample.surface_id=c.surface_id
		marker.look_at(marker.global_position+normal,Vector3.UP if absf(normal.y)<0.98 else Vector3.FORWARD)
		sample.albedo=Color(c.color).srgb_to_linear().clamp()
		sample.area=0.65
	sample_incident()


# Maximal component of any unit vector inside a cone along an outward plane normal.
# A range bounded by all six planes keeps the entire outgoing light cone inside
# the authored room prism, independent of camera or missing visual walls.
func _cone_axis_extent(forward: Vector3, outward: Vector3, half_angle: float) -> float:
	var cosine := clampf(forward.dot(outward),-1.0,1.0)
	var c := cos(half_angle)
	if cosine>=c:
		return 1.0
	return maxf(0.0,cosine*c+sqrt(maxf(0.0,1.0-cosine*cosine))*sin(half_angle))

func _confined_range(building: Node3D, marker: Node3D, angle: float) -> float:
	var forward := -marker.global_basis.z.normalized()
	return _range_in_rect(building,_room,marker.global_position+forward*0.08,forward,angle)

func _range_in_rect(building: Node3D, rect: Rect2, world_origin: Vector3, world_direction: Vector3, angle: float, floor_contact: bool = false) -> float:
	var origin := building.to_local(world_origin)
	var direction := (building.global_basis.inverse()*world_direction).normalized()
	# Buildings in the campaign are unscaled; reject unsupported scaled transforms.
	if not building.global_basis.get_scale().is_equal_approx(Vector3.ONE):
		return 0.0
	var lo := Vector3(rect.position.x,_floor*FLOOR_HEIGHT,rect.position.y)
	var hi := Vector3(rect.end.x,(_floor+1)*FLOOR_HEIGHT,rect.end.y)
	if not AABB(lo,hi-lo).has_point(origin):
		return 0.0
	var result := bounce_range
	var a := deg_to_rad(angle)
	for i in range(3):
		for sign_value: float in [-1.0,1.0]:
			var axis := Vector3.ZERO
			axis[i]=sign_value
			var extent := _cone_axis_extent(direction,axis,a)
			if extent>0.0001:
				var margin := hi[i]-origin[i] if sign_value>0.0 else origin[i]-lo[i]
				var boundary_margin := -0.06 if floor_contact and i==1 and sign_value<0.0 else 0.015
				result=minf(result,maxf(0.0,margin-boundary_margin)/extent)
	return result

func sample_incident() -> void:
	var old_portal := portal_active
	var old_index := portal_sample_index
	portal_active=false
	portal_energy=0.0
	portal_sample_index=-1
	_portal_ray_count=0
	super.sample_incident()
	solar_energy=0.0
	for sample in _samples:
		sample.solar_target=0.0
	var building: Node3D = _building.get_ref() as Node3D if _building!=null else null
	if not is_instance_valid(building):
		return
	if _solar!=null:
		_apply_solar(building)
	var portal: Dictionary={}
	# Reserve at most the last slot for transfer; at least one local sample remains.
	if portal_transfer_enabled and confine_bounce_to_room and _samples.size()>=2:
		if portal_calibrated:
			var best_score := 0.0
			# Evaluate the two strongest illuminated samples, but keep one local.
			var indices: Array[int]=[]
			for j in range(_samples.size()):
				indices.append(j)
			indices.sort_custom(func(a:int,b:int)->bool: return float(_samples[a].target)>float(_samples[b].target))
			for j in indices.slice(0,2):
				var candidate:=_find_portal(building,_markers[j],_samples[j])
				if candidate.is_empty():
					continue
				var score:=float(_samples[j].target)*float(candidate.weight)
				if j==old_index:
					score*=1.12
				if score>best_score:
					best_score=score
					portal=candidate
					portal_sample_index=j
		else:
			portal=_find_portal(building,_markers.back(),_samples.back())
			if not portal.is_empty():
				portal_sample_index=_samples.size()-1
	for i in range(_samples.size()):
		var sample := _samples[i]
		var lamp: SpotLight3D = sample.lamp
		var use_portal := i==portal_sample_index and not portal.is_empty()
		if use_portal:
			portal_active=true
			lamp.global_position=portal.position
			lamp.look_at(lamp.global_position+Vector3(portal.direction),Vector3.UP)
			lamp.spot_angle=portal.get("angle",PORTAL_ANGLE)
			lamp.spot_range=portal.range
			sample.target=float(sample.target)*float(portal.weight)
			portal_energy=float(sample.target)
			if not old_portal or old_index!=i or _portal_position.distance_to(lamp.global_position)>0.25:
				lamp.light_energy=0.0
				lamp.hide()
			_portal_position=lamp.global_position
			continue
		if old_portal and i==old_index:
			lamp.light_energy=0.0
			lamp.hide()
		if not confine_bounce_to_room:
			lamp.spot_angle=75.0
			lamp.spot_range=bounce_range
			continue
		lamp.spot_angle=confined_half_angle
		var allowed := _confined_range(building,_markers[i],confined_half_angle)
		if inward_bounce and confined_half_angle<=60.0 and (-_markers[i].global_basis.z).dot(Vector3.UP)>0.99:
			var local:=building.to_local(_markers[i].global_position)
			var to_center:=building.to_global(Vector3(_room.get_center().x,local.y,_room.get_center().y))-_markers[i].global_position
			if to_center.length()>0.8:
				# Bias a bounded diffuse cone inward, not the incident surface normal.
				# With 25 degrees tilt and 55 degrees half-angle no ray points below the floor.
				var outgoing:=Vector3.UP*cos(deg_to_rad(25.0))+to_center.normalized()*sin(deg_to_rad(25.0))
				var reach:=_range_in_rect(building,_room,lamp.global_position,outgoing,confined_half_angle)
				if reach>=allowed*0.9 and reach>=MIN_BOUNCE_RANGE:
					lamp.look_at(lamp.global_position+outgoing,Vector3.UP)
					allowed=reach
		lamp.spot_range=maxf(allowed,MIN_BOUNCE_RANGE)
		if allowed<MIN_BOUNCE_RANGE:
			solar_energy=maxf(0.0,solar_energy-float(sample.get("solar_target",0.0)))
			sample.target=0.0
			lamp.light_energy=0.0
			lamp.hide()

# Single-hop approximation. A corridor gap is allowed only if the actual
# incident path is clear. No exterior, vertical, or recursive propagation.
func _find_portal(building: Node3D, marker: Node3D, sample: Dictionary) -> Dictionary:
	if float(sample.target)<=0.0 or not building.global_basis.get_scale().is_equal_approx(Vector3.ONE):
		return {}
	var plan: Dictionary=building.get_meta("plan",{})
	var normal: Vector3=-marker.global_basis.z.normalized()
	var origin: Vector3=marker.global_position+normal*0.08
	var local:=building.to_local(origin)
	var best: Dictionary={}
	var best_weight:=0.0
	var ray_count:=0
	for entry: Dictionary in plan.get("rooms",[]):
		var rect: Rect2=entry.rect
		if int(entry.floor)!=_floor or rect==_room or rect.intersects(_room):
			continue
		for axis in range(2):
			var tangent:=1-axis
			for sign_value: float in [-1.0,1.0]:
				var edge:=_room.end[axis] if sign_value>0.0 else _room.position[axis]
				var dest_edge:=rect.position[axis] if sign_value>0.0 else rect.end[axis]
				var gap: float=(dest_edge-edge)*sign_value
				if gap< -0.001 or gap>PORTAL_MAX_GAP:
					continue
				var low:=maxf(_room.position[tangent],rect.position[tangent])+0.18
				var high:=minf(_room.end[tangent],rect.end[tangent])-0.18
				if high-low<0.25:
					continue
				for aperture:Vector2 in _portal_apertures(plan,axis,edge,dest_edge,low,high):
					for ratio: float in [0.25,0.5,0.75]:
						var flat:=Vector2.ZERO
						flat[axis]=dest_edge+sign_value*0.18
						flat[tangent]=lerpf(aperture.x,aperture.y,ratio)
						var target_local:=Vector3(flat.x,clampf(local.y,_floor*FLOOR_HEIGHT+0.6,(_floor+1)*FLOOR_HEIGHT-0.6),flat.y)
						var target:=building.to_global(target_local)
						var ray:=target-origin
						var distance:=ray.length()
						if distance<0.05 or distance>PORTAL_MAX_PATH:
							continue
						var incidence:=normal.dot(ray/distance)
						if incidence<0.2:
							continue
						# Confirm the path and a small aperture around it; reject narrow cracks.
						var lateral:=Vector3.ZERO
						lateral[0 if tangent==0 else 2]=0.10
						lateral=building.global_basis*lateral
						var clear:=true
						for offset: Vector3 in [Vector3.ZERO,lateral,-lateral,Vector3.UP*0.10,-Vector3.UP*0.10]:
							if ray_count>=PORTAL_RAY_BUDGET or _portal_ray_count>=PORTAL_RELAY_BUDGET:
								return best
							ray_count+=1
							_portal_ray_count+=1
							var q:=PhysicsRayQueryParameters3D.create(origin,target+offset,occluder_mask)
							q.hit_from_inside=true
							if not get_world_3d().direct_space_state.intersect_ray(q).is_empty():
								clear=false
								break
						if not clear:
							continue
						var forward_local:=Vector3.ZERO
						forward_local[0 if axis==0 else 2]=sign_value
						var forward: Vector3=(building.global_basis*forward_local).normalized()
						var angle:=PORTAL_ANGLE
						var floor_contact:=false
						if portal_calibrated and _solid_destination_floor(building,rect,target):
							floor_contact=true
							forward=(forward+Vector3.DOWN*0.85).normalized()
							angle=18.0
						var allowed:=_range_in_rect(building,rect,target,forward,angle,floor_contact)
						if allowed<MIN_BOUNCE_RANGE:
							continue
						var weight:=PORTAL_GAIN*incidence/maxf(1.0,distance*distance)
						if portal_calibrated:
							# Estimate finite-aperture coupling; inverse square is already
							# included in the direct surface sample. This is a bounded
							# virtual-light energy allocation, not a radiometric solver.
							var aperture_width:=minf(aperture.y-aperture.x,2.8)
							var aperture_factor:=aperture_width/(aperture_width+distance)
							var path_factor:=1.0-smoothstep(1.0,PORTAL_MAX_PATH,distance)
							weight=clampf(PORTAL_MAX_SHARE*incidence*aperture_factor*path_factor,0.0,PORTAL_MAX_SHARE)
						if weight>best_weight:
							best_weight=weight
							best={"position":target,"direction":forward,"range":allowed,"weight":weight,"angle":angle,"floor_contact":floor_contact}
	return best

# Only allow the cone to enter the first 6cm of an authored solid slab.
# Require one slab covering the whole destination (no stairwell / split slabs),
# plus a real collision at the projected emitter position.
func _solid_destination_floor(building: Node3D, rect: Rect2, target: Vector3) -> bool:
	var plan: Dictionary=building.get_meta("plan",{})
	var covered:=false
	for slab: Dictionary in plan.get("slabs",[]):
		if int(slab.floor)==_floor and Rect2(slab.rect).encloses(rect):
			covered=true
			break
	if not covered:
		return false
	if _portal_ray_count>=PORTAL_RELAY_BUDGET:
		return false
	_portal_ray_count+=1
	var local:=building.to_local(target)
	var bottom:=building.to_global(Vector3(local.x,_floor*FLOOR_HEIGHT-0.08,local.z))
	var q:=PhysicsRayQueryParameters3D.create(target,bottom,occluder_mask)
	var hit:=get_world_3d().direct_space_state.intersect_ray(q)
	if hit.is_empty():
		return false
	var mesh:=_surface(hit.collider)
	if mesh==null or not building.is_ancestor_of(mesh) or int(mesh.get_meta("floor",-1))!=_floor or hit.normal.dot(Vector3.UP)<0.99 or absf(building.to_local(hit.position).y-_floor*FLOOR_HEIGHT)>=0.03 or not mesh.mesh is BoxMesh:
		return false
	var body := hit.collider as StaticBody3D
	if body==null:
		return false
	# Match the actual collision box against the full destination, not only the plan.
	for child in body.get_children():
		if child is CollisionShape3D and not child.disabled and child.shape is BoxShape3D:
			var t: Transform3D=building.global_transform.affine_inverse()*child.global_transform
			if not t.basis.is_equal_approx(Basis.IDENTITY):
				continue
			var bounds:=AABB(-child.shape.size*0.5,child.shape.size)
			bounds=t*bounds
			if bounds.size.y>=0.12 and absf(bounds.end.y-_floor*FLOOR_HEIGHT)<0.03 and Rect2(bounds.position.x,bounds.position.z,bounds.size.x,bounds.size.z).encloses(rect):
				return true
	return false

# Solar visibility is a split physical ray across an actual render aperture.
# The collider across the glass remains solid for gameplay; only the aperture
# segment bypasses it. Render-only casters (frames, awnings, cutaway roof)
# are conservatively checked using their actual transformed local AABBs.
func _solar_context(building: Node3D, source: SpotLight3D) -> Dictionary:
	var sun: DirectionalLight3D=_solar.get_ref() as DirectionalLight3D if _solar!=null else null
	if not is_instance_valid(sun) or not sun.is_visible_in_tree() or sun.light_energy<=0.001 or not is_instance_valid(source) or not source.has_meta("solar_wall_bounds"):
		return {}
	var direction:=sun.global_basis.z.normalized()
	var local_dir:Vector3=(building.global_basis.inverse()*direction).normalized()
	if local_dir.z<=0.06 or direction.y<=0.01:
		return {}
	return {"sun":sun,"dir":direction,"local":local_dir,"glass":source.get_meta("solar_glass_bounds"),"wall":source.get_meta("solar_wall_bounds"),"transmission":0.86 if source.get_meta("solar_optical",false) else 1.0}

func _cache_solar_blockers(building: Node3D) -> void:
	_solar_blockers.clear()
	for node in building.find_children("*","MeshInstance3D",true,false):
		var m:=node as MeshInstance3D
		if m.mesh==null or not m.is_visible_in_tree() or m.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			continue
		# Stochastic glass is already accounted for by the transmission factor.
		var mat:=m.get_active_material(0) as BaseMaterial3D
		if mat!=null and mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:
			continue
		_solar_blockers.append(weakref(m))

func _solar_clear(building: Node3D, pos: Vector3, ctx: Dictionary) -> bool:
	var local:=building.to_local(pos)
	var d:Vector3=ctx.local
	var wall:AABB=ctx.wall
	var glass:AABB=ctx.glass
	var t0:float=(wall.position.z-local.z)/d.z
	var t1:float=(wall.end.z-local.z)/d.z
	if t0<0.025 or t1>=SOLAR_DISTANCE:
		return false
	for t:float in [t0,t1]:
		var q:=local+d*t
		if q.x<glass.position.x+0.075 or q.x>glass.end.x-0.075 or q.y<glass.position.y+0.075 or q.y>glass.end.y-0.075:
			return false
	var space:=get_world_3d().direct_space_state
	var a:=pos+Vector3(ctx.dir)*0.025
	var end:=pos+Vector3(ctx.dir)*SOLAR_DISTANCE
	var inner:=building.to_global(local+d*maxf(0.026,t0-0.025))
	var outer:=building.to_global(local+d*(t1+0.025))
	for segment: Array in [[a,inner],[outer,end]]:
		var ray:=PhysicsRayQueryParameters3D.create(segment[0],segment[1],occluder_mask)
		ray.hit_from_inside=true
		if not space.intersect_ray(ray).is_empty():
			return false
	for ref: WeakRef in _solar_blockers:
		var m:=ref.get_ref() as MeshInstance3D
		if not is_instance_valid(m) or not m.is_visible_in_tree() or m.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			continue
		var inv:=m.global_transform.affine_inverse()
		if m.get_aabb().intersects_segment(inv*a,inv*end)!=null:
			return false
	return true

func _collect_solar(building: Node3D, source: SpotLight3D, candidates: Array[Dictionary]) -> void:
	var ctx:=_solar_context(building,source)
	if ctx.is_empty():
		return
	_cache_solar_blockers(building)
	var glass:AABB=ctx.glass
	var wall:AABB=ctx.wall
	var d:Vector3=ctx.local
	for uv:Vector2 in SOLAR_RAYS:
		var pane:=Vector3(glass.position.x+glass.size.x*uv.x,glass.position.y+glass.size.y*uv.y,wall.position.z)
		var start:=building.to_global(pane-d*0.04)
		var ray:=PhysicsRayQueryParameters3D.create(start,start-Vector3(ctx.dir)*12.0,occluder_mask)
		ray.hit_from_inside=true
		var hit:=_room_surface_hit(building,ray)
		if hit.is_empty():
			continue
		var mesh:=_surface(hit.collider)
		if mesh==null or not building.is_ancestor_of(mesh) or not mesh.is_visible_in_tree() or not mesh.mesh is BoxMesh or int(mesh.get_meta("floor",-1))!=_floor:
			continue
		var mat:=_bounce_material(mesh)
		if mat==null or mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED or mat.shading_mode==BaseMaterial3D.SHADING_MODE_UNSHADED or mat.metallic>0.5:
			continue
		var pos:Vector3=hit.position
		var normal:Vector3=hit.normal.normalized()
		var local:=building.to_local(pos+normal*0.12)
		if not _room.has_point(Vector2(local.x,local.z)) or normal.dot(ctx.dir)<=0.01 or not _solar_clear(building,pos,ctx):
			continue
		var score:float=normal.dot(ctx.dir)*ctx.sun.light_energy*2.2
		var duplicate:=-1
		for j in range(candidates.size()):
			if candidates[j].pos.distance_to(pos)<0.65:
				duplicate=j
				break
		var candidate:Dictionary={"pos":pos,"normal":normal,"color":mat.albedo_color,"score":score,"surface_id":mesh.get_instance_id()}
		if duplicate<0:
			candidates.append(candidate)
		elif score>float(candidates[duplicate].score):
			candidates[duplicate]=candidate
		solar_candidates+=1

func _apply_solar(building: Node3D) -> void:
	var source:SpotLight3D=_source.get_ref() as SpotLight3D if _source!=null else null
	var ctx:=_solar_context(building,source)
	if ctx.is_empty() or _solar_blockers.is_empty():
		return
	var contributions:Array[float]=[]
	var total:=0.0
	for i in range(_samples.size()):
		var sample:=_samples[i]
		var marker:=_markers[i]
		var incidence:=maxf(0.0,(-marker.global_basis.z).dot(ctx.dir))
		var color:Color=sample.albedo*ctx.sun.light_color.srgb_to_linear()
		var peak:=maxf(color.r,maxf(color.g,color.b))
		var energy:=0.0
		if incidence>0.0 and float(sample.area)>0.0 and peak>0.0001 and _solar_clear(building,marker.global_position,ctx):
			energy=ctx.sun.light_energy*SOLAR_GAIN*float(sample.area)*peak*incidence*float(ctx.transmission)
		contributions.append(energy)
		total+=energy
	var scale:=minf(1.0,ctx.sun.light_energy*0.25/maxf(total,0.00001))
	for i in range(_samples.size()):
		var energy:=contributions[i]*scale
		if energy<=0.0:
			continue
		var sample:=_samples[i]
		var lamp:SpotLight3D=sample.lamp
		var color:Color=sample.albedo*ctx.sun.light_color.srgb_to_linear()
		var peak:=maxf(color.r,maxf(color.g,color.b))
		var mixed:Color=lamp.light_color.srgb_to_linear()*float(sample.target)+(color/peak)*energy
		var target:=float(sample.target)+energy
		mixed=mixed/target
		lamp.light_color=Color(mixed.r,mixed.g,mixed.b,1.0).linear_to_srgb()
		sample.target=target
		sample.solar_target=energy
		solar_energy+=energy

# The streamed terrain and ground-floor slab share y=0. The physics
# engine may return either collider at this exact seam. Only prefer the
# authored floor if a second ray confirms the same upward-facing surface.
func _room_surface_hit(building:Node3D,query:PhysicsRayQueryParameters3D)->Dictionary:
	var space:=get_world_3d().direct_space_state
	var first:=space.intersect_ray(query)
	if first.is_empty() or _floor!=0:return first
	var body:=first.collider as StaticBody3D
	var terrain:=_surface(body)
	if terrain==null or str(terrain.name)!="Terrain" or terrain.get_parent()!=building.get_parent() or building.is_ancestor_of(terrain):return first
	if Vector3(first.normal).dot(Vector3.UP)<0.99 or absf(building.to_local(first.position).y)>0.025:return first
	var original:=query.exclude
	var excluded:=original.duplicate()
	excluded.append(body.get_rid())
	query.exclude=excluded
	var second:=space.intersect_ray(query)
	query.exclude=original
	if second.is_empty() or Vector3(second.position).distance_to(first.position)>0.025 or Vector3(second.normal).dot(Vector3.UP)<0.99:return first
	var floor_mesh:=_surface(second.collider)
	if floor_mesh==null or not building.is_ancestor_of(floor_mesh) or not floor_mesh.is_visible_in_tree() or not floor_mesh.mesh is BoxMesh or not str(floor_mesh.name).begins_with("Floor") or int(floor_mesh.get_meta("floor",-1))!=0:return first
	return second

func _portal_apertures(plan:Dictionary,axis:int,edge:float,dest_edge:float,low:float,high:float)->Array[Vector2]:
	var intervals:Array[Vector2]=[Vector2(low,high)]
	if not portal_aperture_geometry or not plan.has("walls"):return intervals
	var tangent:=1-axis
	var lo:=minf(edge,dest_edge)-0.04
	var hi:=maxf(edge,dest_edge)+0.04
	for wall:Dictionary in plan.walls:
		if int(wall.floor)!=_floor:continue
		var r:Rect2=wall.rect
		if r.end[axis]<=lo or r.position[axis]>=hi:continue
		var a:float=r.position[tangent]-0.12
		var b:float=r.end[tangent]+0.12
		var next:Array[Vector2]=[]
		for interval in intervals:
			if a>=interval.y or b<=interval.x:
				next.append(interval)
				continue
			if a-interval.x>=0.25:next.append(Vector2(interval.x,minf(a,interval.y)))
			if interval.y-b>=0.25:next.append(Vector2(maxf(b,interval.x),interval.y))
		intervals=next
		if intervals.is_empty():break
	# Bound the geometric search in addition to the existing ray budgets.
	intervals.sort_custom(func(a:Vector2,b:Vector2)->bool:return a.y-a.x>b.y-b.x)
	if intervals.size()>4:intervals.resize(4)
	return intervals

# The structural floor shader changes directional visibility, not reflectance.
# Keep the original authored dielectric parameters for diffuse bounce sampling.
func _bounce_material(mesh:MeshInstance3D)->BaseMaterial3D:
	var active:=mesh.get_active_material(0)
	if active is ShaderMaterial and active.shader!=null and active.shader.resource_path=="res://codigo/apresentacao/iluminacao/structural_solar_guard.gdshader":
		return active.get_meta("structural_floor_source",null) as BaseMaterial3D
	return active as BaseMaterial3D
