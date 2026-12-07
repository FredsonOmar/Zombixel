extends SceneTree
const CLIP:=preload("res://cenas/prototipos/agua/campaign_flood_reflection_clip.gd")
const PLANAR:=preload("res://cenas/prototipos/agua/campaign_flood_planar.gd")
const OPTICS:=preload("res://cenas/prototipos/agua/campaign_flood_surface_v44.gdshader")
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var box:=BoxMesh.new()
	box.size=Vector3(1,2,1)
	var pose:=Transform3D(Basis(Vector3.FORWARD,0.25),Vector3(4,0.3,2))
	var clipped:=CLIP.build(box,pose,0.4)
	check(clipped!=null,"partially submerged rigid mesh clipped")
	if clipped!=null:
		var low:=INF
		var high:=-INF
		for i in clipped.get_surface_count():
			var a:=clipped.surface_get_arrays(i)
			for v in a[Mesh.ARRAY_VERTEX]:
				low=minf(low,(pose*v).y)
				high=maxf(high,(pose*v).y)
		check(low>=0.3999 and low<0.4001 and high>1.0,"clipped vertices stay above water")
		check(clipped.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV].size()==clipped.surface_get_arrays(0)[Mesh.ARRAY_VERTEX].size(),"texture coordinates preserved")
	check(CLIP.build(box,Transform3D(Basis.IDENTITY,Vector3.DOWN*4),0.4)==null,"fully submerged geometry omitted")
	var source:=MeshInstance3D.new()
	source.mesh=box
	var mat:=StandardMaterial3D.new()
	source.material_override=mat
	root.add_child(source)
	source.global_transform=pose
	var water:=ShaderMaterial.new()
	water.shader=OPTICS
	var planar:=PLANAR.new()
	root.add_child(planar)
	planar.setup(water,0.4)
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=Vector3(5,8,6)
	cam.look_at(Vector3.ZERO)
	check(planar.register_mesh(source),"partial source registered")
	if planar.sources.has(source.get_instance_id()):
		var proxy: MeshInstance3D=planar.sources[source.get_instance_id()].proxy
		check(proxy.mesh!=source.mesh and proxy.get_active_material(0)==mat,"isolated clipped mesh keeps material")
		var saved_mesh:=proxy.mesh
		source.position.x+=1.0
		planar.update_view(cam,true)
		check(proxy.mesh==saved_mesh and proxy.visible,"horizontal movement reuses clip geometry")
		source.position.y+=3.0
		planar.update_view(cam,true)
		check(proxy.mesh==box and proxy.visible,"emerged mesh uses original geometry")
		source.position.y-=8.0
		planar.update_view(cam,true)
		check(not proxy.visible,"submerged source hidden")
		source.global_transform=pose
		planar.update_view(cam,true)
		check(proxy.visible and proxy.mesh!=box,"resurfacing restores clipped mesh")
		check(source.mesh==box and source.material_override==mat,"original scene mesh untouched")
	planar.free()
	source.free()
	cam.free()
	print("CLIP RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
