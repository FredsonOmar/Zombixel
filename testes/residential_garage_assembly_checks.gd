extends SceneTree
## Static house integration; no basketball gameplay or door animation claim.
var passed: Array[String]=[]
var failed: Array[String]=[]
func _initialize() -> void:call_deferred("run")
func check(ok: bool,label: String) -> void:
    (passed if ok else failed).append(label)
    print(("PASS " if ok else "FAIL ")+label)
func pull_triangles(mesh: Mesh) -> int:
    var count: int=0
    for surface in mesh.get_surface_count():
        var arrays: Array=mesh.surface_get_arrays(surface)
        var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
        var indices:=PackedInt32Array()
        if arrays[Mesh.ARRAY_INDEX] is PackedInt32Array:indices=arrays[Mesh.ARRAY_INDEX]
        if indices.is_empty():
            indices.resize(vertices.size())
            for i in vertices.size():indices[i]=i
        for i in range(0,indices.size(),3):
            var inside: bool=true
            for k in range(3):
                var point: Vector3=vertices[indices[i+k]]
                inside=inside and point.y>=1.1499 and point.y<=1.3201 and point.z>=9.0409 and point.z<=9.0691 and (absf(point.x-11.38)<=0.0141 or absf(point.x-11.62)<=0.0141)
            if inside:count+=1
    return count
func run() -> void:
    var holder:=Node3D.new();root.add_child(holder)
    var factory: GDScript=load("res://codigo/mundo/residencial/residential_house_detail.gd")
    var materials: Dictionary=load("res://codigo/mundo/residencial/residential_materials.gd").create()
    var house: Node3D=factory.build(holder,materials)
    var door: MeshInstance3D=house.get_node("GarageDoor/ClosedSingleGarageDoor")
    var metal: MeshInstance3D=house.get_node("GarageDoor/MetalDetailBatch")
    check(door.mesh is BoxMesh and door.mesh.size==Vector3(3.28,2.38,0.065),"real single garage panel dimensions preserved")
    check(door.get_node_or_null("SolidSurface")!=null,"garage panel original collision remains")
    check(pull_triangles(metal.mesh)==0,"garage lift-up panel has no paired vertical pulls")
    var hoop: Node3D=house.get_node_or_null("GarageBasketballHoop")
    check(hoop!=null,"real house factory automatically includes approved garage hoop")
    if hoop!=null:
        check(hoop.position==Vector3(2.6,-0.21,-0.075) and hoop.basis==Basis.IDENTITY,"approved right garage-front root placement retained")
        check(hoop.get_child_count()==5,"one complete five-part basketball assembly")
        var triangles: int=0
        var finite: bool=true
        var bounds: AABB
        var first: bool=true
        for child: Node in hoop.get_children():
            if not child is MeshInstance3D:finite=false;continue
            var visual: MeshInstance3D=child as MeshInstance3D
            finite=finite and visual.material_override is StandardMaterial3D
            for surface in visual.mesh.get_surface_count():
                var arrays: Array=visual.mesh.surface_get_arrays(surface)
                var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
                var indices=arrays[Mesh.ARRAY_INDEX]
                triangles+=(indices.size() if indices is PackedInt32Array and not indices.is_empty() else vertices.size())/3
                for point: Vector3 in vertices:
                    finite=finite and point.is_finite()
                    var world: Vector3=hoop.transform*(visual.transform*point)
                    if first:bounds=AABB(world,Vector3.ZERO);first=false
                    else:bounds=bounds.expand(world)
        check(finite and triangles==2752,"actual accepted native hoop has2752finite triangles and analytical materials")
        check(bounds.position.x>13.4 and bounds.end.x<14.85 and bounds.position.z>9.03,"whole hoop clears garage opening and corner")
        check(hoop.find_children("*","CollisionObject3D",true,false).is_empty(),"cosmetic hoop adds no physical gameplay blockers")
        var builder: GDScript=load("res://codigo/mundo/residencial/residential_garage_hoop.gd")
        var again: Node3D=builder.build(house)
        check(again==hoop and house.find_children("GarageBasketballHoop","Node3D",true,false).size()==1,"repeat build returns same assembly without duplicate")
    check(ProjectSettings.get_setting("application/run/main_scene")=="res://cenas/principal/expedition_campaign.tscn","campaign main entry unchanged")
    holder.free();await process_frame
    var rebuilt_holder:=Node3D.new();root.add_child(rebuilt_holder)
    var rebuilt: Node3D=factory.build(rebuilt_holder,materials)
    check(pull_triangles(rebuilt.get_node("GarageDoor/MetalDetailBatch").mesh)==0 and rebuilt.get_node_or_null("GarageBasketballHoop")!=null,"fresh reconstruction retains corrected panel and hoop")
    rebuilt_holder.free();await process_frame
    print("RESULT "+JSON.stringify({"passed":passed,"failed":failed,"kind":"resource"}))
    quit(0 if failed.is_empty() else 1)
