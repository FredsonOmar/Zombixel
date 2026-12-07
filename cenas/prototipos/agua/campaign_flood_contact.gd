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
var wave_flow := PackedVector4Array()
var wave_transport := PackedVector4Array()
var grid: RefCounted
var tracks: Dictionary={}
var effects: Array[Dictionary]=[]
var emitted:=0
var adaptive_splashes:=true
var guard_splashes:=true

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
			if e.splash: advance_foam(e,dt)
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
		var last: Vector3=prev.foot
		var travel:=Vector2(foot.x-last.x,foot.z-last.z)
		prev.foot=foot
		var length_m:=travel.length()
		if length_m>1.0 or absf(velocity.y)>2.0:
			prev.distance=0.0
		elif Vector2(velocity.x,velocity.z).length()>0.2 and length_m>0.000001:
			# Locate every stride crossing along the actual capsule segment.
			# A long but valid sample may cross more than one stride.
			var crossed:=0.48-float(prev.distance)
			var heading:=Vector2(velocity.x,velocity.z).normalized()
			while crossed<=length_m+0.000001:
				var fraction:=clampf(crossed/length_m,0.0,1.0)
				prev.left=not prev.left
				var side:=Vector2(-heading.y,heading.x)*(0.11 if prev.left else -0.11)
				var point:=last.lerp(foot,fraction)+Vector3(side.x,0,side.y)
				var contact: Dictionary=grid.sample_contact(point)
				var elapsed:=dt*(1.0-fraction)
				if not contact.is_empty() and grid.resident.has(grid.layout.chunk_key(Vector2(point.x,point.z))):
					if contact.depth>=0.008 and elapsed<1.35:
						_emit(point,heading,contact,true,Vector2(velocity.x,velocity.z).length(),elapsed)
					elif contact.depth<0.008 and contact.mud>0.35 and elapsed<45.0:
						_emit(point,heading,contact,false,0.0,elapsed)
				crossed+=0.48
			prev.distance=clampf(length_m-crossed+0.48,0.0,0.48)

		tracks[id]=prev
	for id in tracks.keys():
		if not seen.has(id): tracks.erase(id)

func _emit(point: Vector3,heading: Vector2,s: Dictionary,splash: bool,speed: float,elapsed: float=0.0) -> void:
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
		mat.set_shader_parameter("adaptive_splash",adaptive_splashes)
		mat.set_shader_parameter("impact_speed",clampf(speed,0.0,6.0))
		mat.set_shader_parameter("impact_depth",clampf(s.depth,0.008,0.65))
		mat.set_shader_parameter("current_m_s",Vector2(s.get("flow",Vector2.ZERO)).limit_length(2.0))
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
		var stops:=PackedFloat32Array()
		var source:=Vector2(point.x-grid.origin.x,point.z-grid.origin.y)
		var current:=Vector2(s.get("flow",Vector2.ZERO)).limit_length(2.0)
		for j in DROPS:
			mm.set_instance_transform(j,Transform3D.IDENTITY)
			var data:=Color(rng.randf(),rng.randf(),rng.randf(),rng.randf())
			mm.set_instance_custom_data(j,data)
			var v:=drop_velocity(data,heading,speed,s.depth,current)
			stops.append(splash_stop(source,v) if guard_splashes else 0.63)
		mat.set_shader_parameter("stop_times",stops)
		mat.set_shader_parameter("guard_splash",guard_splashes)
		var multi:=MultiMeshInstance3D.new()
		multi.multimesh=mm
		multi.custom_aabb=AABB(Vector3(-3.0,-0.15,-3.0),Vector3(6.0,1.65,6.0))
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
	mat.set_shader_parameter("age",elapsed/(1.35 if splash else 45.0))
	effects.append({"node":n,"age":elapsed,"life":1.35 if splash else 45.0,"key":grid.layout.chunk_key(Vector2(point.x,point.z)),"splash":splash,"heading":heading,"speed":speed,"depth":s.depth,"strength":strength,"flow":Vector2(s.get("flow",Vector2.ZERO)).limit_length(1.5),"drift":Vector2.ZERO,"distance":0.0,"walls":reflection_faces(Vector2(n.position.x,n.position.z)) if splash else PackedVector4Array()})
	if splash and elapsed>0.0: advance_foam(effects.back(),elapsed,true)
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
	wave_flow.resize(WAVE_LIMIT)
	wave_transport.resize(WAVE_LIMIT)
	wave_walls.resize(WAVE_LIMIT*WALL_LIMIT)
	wave_walls.fill(Vector4.ZERO)
	wave_events.fill(Vector4.ZERO)
	wave_motion.fill(Vector4.ZERO)
	wave_flow.fill(Vector4.ZERO)
	wave_transport.fill(Vector4.ZERO)
	var transporting:=false
	var flowing:=false
	var count:=0
	for i in range(effects.size()-1,-1,-1):
		var e:=effects[i]
		if not e.splash: continue
		var p: Vector3=e.node.position
		wave_events[count]=Vector4(p.x,p.z,e.age,e.strength)
		wave_motion[count]=Vector4(e.heading.x,e.heading.y,e.speed,e.depth)
		var v: Vector2=e.get("flow",Vector2.ZERO)
		wave_flow[count]=Vector4(v.x,v.y,0,0)
		flowing=flowing or v.length_squared()>0.0001
		var drift: Vector2=e.drift
		wave_transport[count]=Vector4(drift.x,drift.y,e.distance,0.0)
		transporting=transporting or drift.length_squared()>0.0001 or e.distance>0.01
		for j in e.walls.size():
			wave_walls[count*WALL_LIMIT+j]=e.walls[j]
		count+=1
		if count>=WAVE_LIMIT: break
	material.set_shader_parameter("contact_events",wave_events)
	material.set_shader_parameter("contact_motion",wave_motion)
	if material.shader.code.contains("uniform vec4 contact_walls[64]"):
		material.set_shader_parameter("contact_walls",wave_walls)
	if material.shader.code.contains("uniform vec4 contact_flow[16]"):
		material.set_shader_parameter("contact_flow",wave_flow)
		material.set_shader_parameter("contact_flow_active",flowing)
	if material.shader.code.contains("uniform vec4 contact_transport[16]"):
		material.set_shader_parameter("contact_transport",wave_transport)
		material.set_shader_parameter("contact_transport_active",transporting)
	material.set_shader_parameter("contact_count",count)

# Same bounded horizontal kinematics as the shader; local hydraulic coordinates.
func drop_velocity(d: Color,heading: Vector2,speed: float,depth: float,current: Vector2) -> Vector2:
	var direction:=Vector2(cos(d.r*TAU),sin(d.r*TAU))
	if not adaptive_splashes: return direction*(0.5+d.b*1.2)+heading*0.28
	var fast:=smoothstep(0.2,5.0,clampf(speed,0.0,6.0))
	var wet:=smoothstep(0.008,0.20,clampf(depth,0.008,0.65))
	var horizontal:=lerpf(0.28,1.65,fast)*(0.65+0.7*d.b)*lerpf(0.55,1.0,wet)
	return direction*horizontal+heading*lerpf(0.08,0.65,fast)+current.limit_length(2.0)*0.18

# Conservative swept point against expanded solid-cell columns. No bounce;
# the droplets fade before entry, rather than teleporting through a wall.
func splash_stop(source: Vector2,velocity: Vector2) -> float:
	var stop:=0.63
	var end:=source+velocity*stop
	var low:=Vector2i(((source.min(end)-Vector2.ONE*0.04)/grid.DX).floor())
	var high:=Vector2i(((source.max(end)+Vector2.ONE*0.04)/grid.DX).floor())
	for z in range(maxi(0,low.y),mini(grid.size.y-1,high.y)+1):
		for x in range(maxi(0,low.x),mini(grid.size.x-1,high.x)+1):
			if grid.solid[z*grid.size.x+x]==0: continue
			var p: Vector2=Vector2(x,z)*grid.DX-Vector2.ONE*0.04
			var q: Vector2=p+Vector2.ONE*(grid.DX+0.08)
			var enter:=0.0
			var leave:=stop
			var valid:=true
			for axis in 2:
				if absf(velocity[axis])<0.000001:
					if source[axis]<p[axis] or source[axis]>q[axis]: valid=false
				else:
					var a: float=(p[axis]-source[axis])/velocity[axis]
					var b: float=(q[axis]-source[axis])/velocity[axis]
					enter=maxf(enter,minf(a,b))
					leave=minf(leave,maxf(a,b))
			if valid and enter<=leave: stop=minf(stop,enter)
	return stop

# Read-only integration of the visual foam centre in local grid space.
# Bounded steps and displacement; no write to hydraulic state.
func foam_cell(p: Vector2) -> Vector2i:
	return Vector2i((p/grid.DX).floor())

func foam_wet(c: Vector2i) -> bool:
	if c.x<0 or c.y<0 or c.x>=grid.size.x or c.y>=grid.size.y: return false
	var i: int=c.y*grid.size.x+c.x
	return grid.solid[i]==0 and grid.water[i]/grid.AREA>=0.002

func advance_foam(e: Dictionary,dt: float,captured: bool=false) -> void:
	var p: Vector3=e.node.position
	var source:=Vector2(p.x,p.z)
	var drift: Vector2=e.drift
	var steps:=clampi(ceili(dt/0.05),1,27)
	var h:=dt/steps
	for j in steps:
		var a:=foam_cell(source+drift)
		if not foam_wet(a): break
		var v: Vector2=e.flow if captured else (grid.flow[a.y*grid.size.x+a.x] if grid.contact_enabled else Vector2.ZERO)
		var next: Vector2=(drift+v.limit_length(1.5)*h*0.8).limit_length(0.75)
		var b:=foam_cell(source+next)
		if not foam_wet(b): break
		if a.x!=b.x and a.y!=b.y:
			if not foam_wet(Vector2i(a.x,b.y)) or not foam_wet(Vector2i(b.x,a.y)): break
		e.distance=minf(1.62,float(e.distance)+drift.distance_to(next))
		drift=next
	e.drift=drift
