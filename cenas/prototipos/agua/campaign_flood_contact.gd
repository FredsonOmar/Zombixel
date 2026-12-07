extends Node3D
const EFFECT := preload("res://cenas/prototipos/agua/campaign_flood_contact.gdshader")
const LIMIT:=64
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
						_emit(point,heading,contact,true)
					elif contact.mud>0.35:
						_emit(point,heading,contact,false)
		tracks[id]=prev
	for id in tracks.keys():
		if not seen.has(id): tracks.erase(id)

func _emit(point: Vector3,heading: Vector2,s: Dictionary,splash: bool) -> void:
	if effects.size()>=LIMIT:
		effects[0].node.free()
		effects.remove_at(0)
	var mesh:=PlaneMesh.new()
	mesh.size=Vector2(0.95,0.95) if splash else Vector2(0.16,0.29)
	var mat:=ShaderMaterial.new()
	mat.shader=EFFECT
	mat.render_priority=3
	mat.set_shader_parameter("splash",splash)
	mat.set_shader_parameter("strength",clampf(s.depth/0.04,0.35,1.0) if splash else s.mud)
	var n:=MeshInstance3D.new()
	n.mesh=mesh
	n.material_override=mat
	n.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)
	n.position=Vector3(point.x-grid.origin.x,(s.surface if splash else s.ground)+0.014,point.z-grid.origin.y)
	n.rotation.y=atan2(heading.x,heading.y)
	effects.append({"node":n,"age":0.0,"life":0.65 if splash else 45.0,"key":grid.layout.chunk_key(Vector2(point.x,point.z)),"splash":splash})
	emitted+=1

func prune() -> void:
	for i in range(effects.size()-1,-1,-1):
		if not grid.resident.has(effects[i].key):
			effects[i].node.free()
			effects.remove_at(i)
	tracks.clear()
