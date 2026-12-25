extends SceneTree
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var caps := PackedFloat32Array()
	caps.resize(16)
	caps.fill(.45)
	var raw := {"center":Vector3(.1,0,0),"radius":.22,"strength":1.0,"age":0.0,"lifetime":.8,"sectors":caps}
	var bare := Wave.prepare_sources(Vector3.ZERO,[raw])
	var wall := raw.duplicate(true)
	wall.wall = {"a":Vector2(0,-.2),"b":Vector2(0,.2),"reflectivity":.7}
	var reflected := Wave.prepare_sources(Vector3.ZERO,[wall])
	var p := Vector2(.12,0)
	check("reflected crest adds signed height",Wave.evaluate(p,reflected).x>Wave.evaluate(p,bare).x+.001)
	wall.radius = .247
	raw.radius = .247
	var trough := Wave.evaluate(p,Wave.prepare_sources(Vector3.ZERO,[wall])).x-Wave.evaluate(p,Wave.prepare_sources(Vector3.ZERO,[raw])).x
	check("reflected trough contributes negative height",trough<-.0005)
	check("dry side gets no reflected contribution",Wave.evaluate(Vector2(-.03,0),reflected).is_equal_approx(Wave.evaluate(Vector2(-.03,0),bare)))
	wall.radius = .05
	raw.radius = .05
	check("precontact field is unchanged",Wave.evaluate(p,Wave.prepare_sources(Vector3.ZERO,[wall])).is_equal_approx(Wave.evaluate(p,Wave.prepare_sources(Vector3.ZERO,[raw]))))
	var material := Wave.make_material(reflected)
	check("reflection uniforms carry bounded data",material.get_shader_parameter("reflection_data")[0].z>.69 and material.get_shader_parameter("reflection_data")[1]==Vector4.ZERO)
	Wave.update_material(material,bare)
	check("unused reflection parameters reset",material.get_shader_parameter("reflection_data")[0]==Vector4.ZERO)
	raw.radius = .22
	wall.radius = .22
	var baseline := Wave.evaluate(p,Wave.prepare_sources(Vector3.ZERO,[raw])).x
	var gains := []
	for name in ["concrete","stone","wood","earth","vegetation","unknown"]:
		wall.wall.material = name
		var prepared := Wave.prepare_sources(Vector3.ZERO,[wall])
		gains.append(Wave.evaluate(p,prepared).x-baseline)
	check("material specific coherent reflection",gains[0]>gains[1] and gains[1]>gains[2] and gains[2]>0.0)
	check("soft and unknown shores absorb despite explicit coefficient",absf(gains[3])+absf(gains[4])+absf(gains[5])<.000001)
	wall.wall.material = "wood"
	Wave.update_material(material,Wave.prepare_sources(Vector3.ZERO,[wall]))
	check("material roughness reaches shader",is_equal_approx(material.get_shader_parameter("reflection_roughness")[0],.36) and is_equal_approx(material.get_shader_parameter("reflection_data")[0].z,.48))
	Wave.update_material(material,bare)
	check("unused material uniforms reset",material.get_shader_parameter("reflection_roughness")[0]==0.0)
	print("RIPPLE_REFLECTED_FIELD_CHECKS=",checks," FAILURES=",failures)
	quit(failures)
