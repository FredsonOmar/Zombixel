extends RefCounted
## Original static basketball assembly accepted for the residential garage.
## Cosmetic only: no collision, scoring or opening mechanism.
const BOARD_CENTER:=Vector3(11.5,2.91,9.135)
const RIM_CENTER:=Vector3(11.5,2.70,9.43)
const RIM_RADIUS: float=0.22
const PLACEMENT_OFFSET:=Vector3(2.6,-0.21,-0.075)
var owned_root: Node3D
var cord_ledger: Array[Dictionary]=[]
var rim_points: Array[Vector3]=[]
var board_outline: PackedVector2Array
var target_outline: Array[Vector3]=[]
static func build(parent: Node3D) -> Node3D:
    if parent==null:
        push_error("Garage hoop requires a house parent")
        return null
    var existing: Node3D=parent.get_node_or_null("GarageBasketballHoop") as Node3D
    if existing!=null:return existing
    var builder: RefCounted=load("res://codigo/mundo/residencial/residential_garage_hoop.gd").new()
    var assembly: Node3D=builder._construct()
    parent.add_child(assembly)
    return assembly
func _construct() -> Node3D:
    owned_root=Node3D.new()
    owned_root.name="GarageBasketballHoop"
    owned_root.position=PLACEMENT_OFFSET
    var board_material: StandardMaterial3D=matte(Color(0.52,0.53,0.51),0.86)
    var edge: StandardMaterial3D=matte(Color(0.16,0.17,0.15),0.80)
    var red: StandardMaterial3D=matte(Color(0.37,0.065,0.035),0.56,0.55)
    var rope: StandardMaterial3D=matte(Color(0.77,0.74,0.65),0.96)
    remember_mesh("RoundedBackboard",board_mesh(),board_material)
    var edges: Array[Dictionary]=[]
    for i in board_outline.size():
        var a: Vector2=board_outline[i];var b: Vector2=board_outline[(i+1)%board_outline.size()]
        edges.append({"a":BOARD_CENTER+Vector3(a.x,a.y,0.024),"b":BOARD_CENTER+Vector3(b.x,b.y,0.024),"radius":0.009})
    target_outline=[BOARD_CENTER+Vector3(-0.22,-0.23,0.027),BOARD_CENTER+Vector3(0.22,-0.23,0.027),BOARD_CENTER+Vector3(0.22,0.05,0.027),BOARD_CENTER+Vector3(-0.22,0.05,0.027)]
    for i in range(4):edges.append({"a":target_outline[i],"b":target_outline[(i+1)%4],"radius":0.008})
    remember_mesh("BoardEdgeAndTarget",tube_mesh(edges),edge)
    remember_mesh("OpenRedRim",ring_mesh(),red)
    var brackets: Array[Dictionary]=[]
    for sign_value: float in [-1.0,1.0]:
        brackets.append({"a":Vector3(11.5+sign_value*0.075,2.70,9.16),"b":Vector3(11.5+sign_value*0.075,2.70,9.25),"radius":0.013})
        brackets.append({"a":Vector3(11.5+sign_value*0.075,2.58,9.16),"b":Vector3(11.5+sign_value*0.075,2.70,9.25),"radius":0.009})
    remember_mesh("RimMountBrackets",tube_mesh(brackets),red)
    for knot in range(12):
        for direction: float in [-1.0,1.0]:
            var previous: Vector3
            for row in range(6):
                var t: float=float(row)/5.0
                var angle: float=TAU*float(knot)/12.0+direction*t*PI*0.55
                var radius: float=lerpf(0.217,0.115,t)
                var point: Vector3=RIM_CENTER+Vector3(cos(angle)*radius,-0.36*t,sin(angle)*radius)
                if row>0:cord_ledger.append({"a":previous,"b":point,"radius":0.0025,"strand":knot*2+(0 if direction<0 else 1),"row":row})
                previous=point
    remember_mesh("OpenDiamondCordNet",tube_mesh(cord_ledger,5),rope)
    return owned_root
func matte(color: Color,roughness: float,metallic: float=0.0) -> StandardMaterial3D:
    var material:=StandardMaterial3D.new()
    material.albedo_color=color;material.roughness=roughness;material.metallic=metallic
    return material
func remember_mesh(name_: String,mesh: Mesh,material: Material) -> MeshInstance3D:
    var n:=MeshInstance3D.new();n.name=name_;n.mesh=mesh;n.material_override=material;n.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
    owned_root.add_child(n)
    return n
func tube_mesh(lines: Array[Dictionary],sides: int=8) -> ArrayMesh:
    var tool:=SurfaceTool.new();tool.begin(Mesh.PRIMITIVE_TRIANGLES)
    for line: Dictionary in lines:
        var a: Vector3=line.a;var b: Vector3=line.b
        var axis: Vector3=(b-a).normalized()
        var across: Vector3=axis.cross(Vector3.UP)
        if across.length_squared()<0.01:across=axis.cross(Vector3.RIGHT)
        across=across.normalized();var other: Vector3=axis.cross(across).normalized()
        for side in range(sides):
            var t: float=TAU*float(side)/float(sides)
            var q: float=TAU*float(side+1)/float(sides)
            var p0: Vector3=a+(across*cos(t)+other*sin(t))*float(line.radius)
            var p1: Vector3=b+(across*cos(t)+other*sin(t))*float(line.radius)
            var p2: Vector3=b+(across*cos(q)+other*sin(q))*float(line.radius)
            var p3: Vector3=a+(across*cos(q)+other*sin(q))*float(line.radius)
            for vertex: Vector3 in [p0,p1,p2,p0,p2,p3]:tool.add_vertex(vertex)
    tool.generate_normals();return tool.commit()
func ring_mesh() -> ArrayMesh:
    var tool:=SurfaceTool.new();tool.begin(Mesh.PRIMITIVE_TRIANGLES)
    for ring in range(64):
        var t: float=TAU*float(ring)/64.0
        var q: float=TAU*float(ring+1)/64.0
        rim_points.append(RIM_CENTER+Vector3(cos(t),0,sin(t))*RIM_RADIUS)
        for side in range(8):
            var s: float=TAU*float(side)/8.0
            var r: float=TAU*float(side+1)/8.0
            var a: Vector3=RIM_CENTER+Vector3(cos(t)*(RIM_RADIUS+0.011*cos(s)),0.011*sin(s),sin(t)*(RIM_RADIUS+0.011*cos(s)))
            var b: Vector3=RIM_CENTER+Vector3(cos(q)*(RIM_RADIUS+0.011*cos(s)),0.011*sin(s),sin(q)*(RIM_RADIUS+0.011*cos(s)))
            var c: Vector3=RIM_CENTER+Vector3(cos(q)*(RIM_RADIUS+0.011*cos(r)),0.011*sin(r),sin(q)*(RIM_RADIUS+0.011*cos(r)))
            var d: Vector3=RIM_CENTER+Vector3(cos(t)*(RIM_RADIUS+0.011*cos(r)),0.011*sin(r),sin(t)*(RIM_RADIUS+0.011*cos(r)))
            for vertex: Vector3 in [a,b,c,a,c,d]:tool.add_vertex(vertex)
    tool.generate_normals();return tool.commit()
func board_mesh() -> ArrayMesh:
    # Rounded-top board profile, narrow chamfer represented by an edge tube.
    board_outline=PackedVector2Array([Vector2(-0.50,-0.44),Vector2(0.50,-0.44),Vector2(0.50,0.19)])
    for i in range(1,9):
        var t: float=PI*0.5*float(i)/8.0
        board_outline.append(Vector2(0.25+0.25*cos(t),0.19+0.25*sin(t)))
    board_outline.append(Vector2(-0.25,0.44))
    for i in range(1,9):
        var t: float=PI*0.5+PI*0.5*float(i)/8.0
        board_outline.append(Vector2(-0.25+0.25*cos(t),0.19+0.25*sin(t)))
    var tool:=SurfaceTool.new();tool.begin(Mesh.PRIMITIVE_TRIANGLES)
    for i in board_outline.size():
        var a: Vector2=board_outline[i];var b: Vector2=board_outline[(i+1)%board_outline.size()]
        var front_a: Vector3=BOARD_CENTER+Vector3(a.x,a.y,0.022)
        var front_b: Vector3=BOARD_CENTER+Vector3(b.x,b.y,0.022)
        var back_a: Vector3=BOARD_CENTER+Vector3(a.x,a.y,-0.022)
        var back_b: Vector3=BOARD_CENTER+Vector3(b.x,b.y,-0.022)
        for point: Vector3 in [BOARD_CENTER+Vector3(0,0,0.022),front_b,front_a,BOARD_CENTER-Vector3(0,0,0.022),back_a,back_b,front_a,back_b,back_a,front_a,front_b,back_b]:tool.add_vertex(point)
    tool.generate_normals();return tool.commit()
