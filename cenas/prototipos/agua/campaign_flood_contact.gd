extends Node3D
const EFFECT := preload("res://cenas/prototipos/agua/campaign_flood_contact.gdshader")
const LIMIT:=64
const WAVE_LIMIT:=16
const WALL_LIMIT:=4
var wave_walls := PackedVector4Array()
const DROPS:=18
const SPLASH := preload("res://cenas/prototipos/agua/campaign_step_splash.gdshader")
var wave_events := PackedVector4Array()
var wave_motion := PackedVector4Array()
var grid: RefCounted
var tracks: Dictionary={}
var effects: Array[Dictionary]=[]
var emitted:=0

func advance(dt: float,samples: Array[Dictionary]) -> void:
	if not is_finite(dt) or dt<=0.0:
		return
	for i in range(effects.size()-1,-1,-1):
		var e:=effects[i]
		e.age+=dt
		if e.age>=e.life or not grid.resident.has(e.key):
			e.node.free()
			effects.remove_at(i)
		else:
			e.node.material_override.set_shader_parameter("age",e.age/e.life)
	var seen: Dictionary={}
	for s in samples:
		if not s.has("id") or not s.get("foot") is Vector3 or not s.get("velocity") is Vector3:
			continue
		var id: String=str(s.id)
		var foot: Vector3=s.foot
		var velocity: Vector3=s.velocity
		if not foot.is_finite() or not velocity.is_finite() or seen.has(id):
			continue
		seen[id]=true
		var prev: Dictionary=tracks.get(id,{"foot":foot,"distance":0.0,"left":false})
		var travel:=Vector2(foot.x-prev.foot.x,foot.z-prev.foot.z)
		prev.foot=foot
		if travel.length()>1.0 or absf(velocity.y)>2.0:
			prev.distance=0.0
		elif Vector2(velocity.x,velocity.z).length()>0.2:
			prev.distance+=travel.length()
			if prev.distance>=0.48:
				prev.distance=fmod(prev.distance,0.48)
				prev.left=not prev.left
				var heading:=Vector2(velocity.x,velocity.z).normalized()
				var side:=Vector2(-heading.y,heading.x)*(0.11 if prev.left else -0.11)
				var point:=foot+Vector3(side.x,0,side.y)
				var contact: Dictionary=grid.sample_contact(point)
				if not contact.is_empty() and grid.resident.has(grid.layout.chunk_key(Vector2(point.x,point.z))):
					if contact.depth>=0.008:
						_emit(point,heading,contact,true,Vector2(velocity.x,velocity.z).length())
					elif contact.mud>0.35:
						_emit(point,heading,contact,false,0.0)
		tracks[id]=prev
	for id in tracks.keys():
		if not seen.has(id): tracks.erase(id)

func _emit(point: Vector3,heading: Vector2,s: Dictionary,splash: bool,speed: float) -> void:
	if effects.size()>=LIMIT:
		effects[0].node.free()
		effects.remove_at(0)
	var strength:=clampf(s.depth/0.04,0.35,1.0) if splash else float(s.mud)
	var mat:=ShaderMaterial.new()
	mat.shader=SPLASH if splash else EFFECT
	mat.render_priority=3
	mat.set_shader_parameter("strength",strength)
	var n: GeometryInstance3D
	if splash:
		mat.set_shader_parameter("heading",heading)
		var mm:=MultiMesh.new()
		mm.transform_format=MultiMesh.TRANSFORM_3D
		mm.use_custom_data=true
		var drop:=SphereMesh.new()
		drop.radius=0.5
		drop.height=1.0
		drop.radial_segments=6
		drop.rings=3
		mm.mesh=drop
		mm.instance_count=DROPS
		var rng:=RandomNumberGenerator.new()
		rng.seed=emitted*7919+int(grid.layout.seed_value)
		for j in DROPS:
			mm.set_instance_transform(j,Transform3D.IDENTITY)
			mm.set_instance_custom_data(j,Color(rng.randf(),rng.randf(),rng.randf(),rng.randf()))
		var multi:=MultiMeshInstance3D.new()
		multi.multimesh=mm
		multi.custom_aabb=AABB(Vector3(-1.3,-0.1,-1.3),Vector3(2.6,1.0,2.6))
		n=multi
	else:
		var mesh:=PlaneMesh.new()
		mesh.size=Vector2(0.16,0.29)
		var instance:=MeshInstance3D.new()
		instance.mesh=mesh
		n=instance
	n.material_override=mat
	n.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)
	n.position=Vector3(point.x-grid.origin.x,(s.surface if splash else s.ground)+0.014,point.z-grid.origin.y)
	if not splash: n.rotation.y=atan2(heading.x,heading.y)
	effects.append({"node":n,"age":0.0,"life":1.35 if splash else 45.0,"key":grid.layout.chunk_key(Vector2(point.x,point.z)),"splash":splash,"heading":heading,"speed":speed,"depth":s.depth,"strength":strength,"walls":reflection_faces(Vector2(n.position.x,n.position.z)) if splash else PackedVector4Array()})
	emitted+=1

func prune() -> void:
	for i in range(effects.size()-1,-1,-1):
		if not grid.resident.has(effects[i].key):
			effects[i].node.free()
			effects.remove_at(i)
	tracks.clear()

# Exposed axial faces within the travel radius. Cache at impact, not per frame.
# Each face is a real edge of a solid hydraulic cell facing the source.
func reflection_faces(source: Vector2) -> PackedVector4Array:
	var result:=PackedVector4Array()
	var center:=Vector2i((source/grid.DX).floor())
	var candidates: Array[Dictionary]=[]
	for z in range(maxi(0,center.y-4),mini(grid.size.y,center.y+5)):
		for x in range(maxi(0,center.x-4),mini(grid.size.x,center.x+5)):
			if grid.solid[z*grid.size.x+x]==0: continue
			for dir in [Vector2i(-1,0),Vector2i(1,0),Vector2i(0,-1),Vector2i(0,1)]:
				var neighbor: Vector2i=Vector2i(x,z)+dir
				if neighbor.x<0 or neighbor.y<0 or neighbor.x>=grid.size.x or neighbor.y>=grid.size.y: continue
				if grid.solid[neighbor.y*grid.size.x+neighbor.x]!=0: continue
				var normal:=Vector2(dir)
				var mid: Vector2=(Vector2(x,z)+Vector2(0.5,0.5)+normal*0.5)*grid.DX
				if (source-mid).dot(normal)<=0.001: continue
				var tangent: Vector2=Vector2(-normal.y,normal.x)*grid.DX*0.5
				var d:=source.distance_to(mid)
				if d<=1.8:
					candidates.append({"d":d,"face":Vector4(mid.x-tangent.x,mid.y-tangent.y,mid.x+tangent.x,mid.y+tangent.y)})
	candidates.sort_custom(func(a: Dictionary,b: Dictionary)->bool: return a.d<b.d)
	for j in mini(WALL_LIMIT,candidates.size()):
		result.append(candidates[j].face)
	return result

# Upload the newest bounded set of impacts to the shared water material.
func sync_waves(material: ShaderMaterial) -> void:
	wave_events.resize(WAVE_LIMIT)
	wave_motion.resize(WAVE_LIMIT)
	wave_walls.resize(WAVE_LIMIT*WALL_LIMIT)
	wave_walls.fill(Vector4.ZERO)
	wave_events.fill(Vector4.ZERO)
	wave_motion.fill(Vector4.ZERO)
	var count:=0
	for i in range(effects.size()-1,-1,-1):
		var e:=effects[i]
		if not e.splash: continue
		var p: Vector3=e.node.position
		wave_events[count]=Vector4(p.x,p.z,e.age,e.strength)
		wave_motion[count]=Vector4(e.heading.x,e.heading.y,e.speed,e.depth)
		for j in e.walls.size():
			wave_walls[count*WALL_LIMIT+j]=e.walls[j]
		count+=1
		if count>=WAVE_LIMIT: break
	material.set_shader_parameter("contact_events",wave_events)
	material.set_shader_parameter("contact_motion",wave_motion)
	if material.shader.resource_path.ends_with("v41.gdshader") or material.shader.resource_path.ends_with("v42.gdshader") or material.shader.resource_path.ends_with("v43.gdshader") or material.shader.resource_path.ends_with("v44.gdshader") or material.shader.resource_path.ends_with("v49.gdshader") or material.shader.resource_path.ends_with("v50.gdshader") or material.shader.resource_path.ends_with("v51.gdshader") or material.shader.resource_path.ends_with("v52.gdshader") or material.shader.resource_path.ends_with("v55.gdshader") or material.shader.resource_path.ends_with("v57.gdshader") or material.shader.resource_path.ends_with("v59.gdshader") or material.shader.resource_path.ends_with("v60.gdshader") or material.shader.resource_path.ends_with("v61.gdshader") or material.shader.resource_path.ends_with("v62.gdshader") or material.shader.resource_path.ends_with("v63.gdshader") or material.shader.resource_path.ends_with("v64.gdshader") or material.shader.resource_path.ends_with("v65.gdshader"):
		material.set_shader_parameter("contact_walls",wave_walls)
	material.set_shader_parameter("contact_count",count)
