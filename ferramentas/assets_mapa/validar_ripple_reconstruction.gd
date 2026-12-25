extends SceneTree
const Adapter = preload("res://assets/3d/mapas/colecao_vila_ripple_echo_material.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
const Echo = preload("res://assets/3d/mapas/colecao_vila_ripple_echo_field.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 74031
	var raw := Image.create_empty(7,11,false,Image.FORMAT_RGBAF)
	var bounded := true
	var nodal_error := 0.0
	var seam_error := 0.0
	var gradient_error := 0.0
	var sample_count := 0
	var eps := .0002
	for trial in range(20):
		for y in range(11):
			for x in range(7):
				raw.set_pixel(x,y,Color(rng.randf_range(-.012,.012),0,0,1))
		var image := Adapter.reconstruction_image(raw)
		for y in range(11):
			for x in range(7):
				var uv := Vector2(float(x)/6.0,float(y)/10.0)
				nodal_error = maxf(nodal_error,absf(Adapter.reconstruct(image,uv).x-raw.get_pixel(x,y).r))
		for y in range(10):
			for x in range(6):
				var a := image.get_pixel(x,y)
				var b := image.get_pixel(x+1,y)
				var c := image.get_pixel(x,y+1)
				var d := image.get_pixel(x+1,y+1)
				var lo: float = minf(minf(a.r,b.r),minf(c.r,d.r))
				var hi: float = maxf(maxf(a.r,b.r),maxf(c.r,d.r))
				for j in range(9):
					for i in range(9):
						var f := Vector2(i,j)/8.0
						var result := Adapter.reconstruct_cell(a,b,c,d,f)
						bounded = bounded and result.x>=lo-.00000001 and result.x<=hi+.00000001
						sample_count += 1
				for t in [.0,.25,.5,.75,1.0]:
					if x<5:
						var other := Adapter.reconstruct_cell(b,image.get_pixel(x+2,y),d,image.get_pixel(x+2,y+1),Vector2(0,t))
						seam_error = maxf(seam_error,Adapter.reconstruct_cell(a,b,c,d,Vector2(1,t)).distance_to(other))
					if y<9:
						var other := Adapter.reconstruct_cell(c,d,image.get_pixel(x,y+2),image.get_pixel(x+1,y+2),Vector2(t,0))
						seam_error = maxf(seam_error,Adapter.reconstruct_cell(a,b,c,d,Vector2(t,1)).distance_to(other))
				var f := Vector2(.37,.61)
				var v := Adapter.reconstruct_cell(a,b,c,d,f)
				var dx := (Adapter.reconstruct_cell(a,b,c,d,f+Vector2(eps,0)).x-Adapter.reconstruct_cell(a,b,c,d,f-Vector2(eps,0)).x)/(2.0*eps)
				var dy := (Adapter.reconstruct_cell(a,b,c,d,f+Vector2(0,eps)).x-Adapter.reconstruct_cell(a,b,c,d,f-Vector2(0,eps)).x)/(2.0*eps)
				gradient_error = maxf(gradient_error,Vector2(dx,dy).distance_to(Vector2(v.y,v.z)))
	check("monotone reconstruction never overshoots local nodal bounds",bounded)
	check("all original signed heights preserved",nodal_error<.00000001)
	check("shared boundaries preserve height and both first derivatives",seam_error<.00000001)
	check("analytic gradient agrees with finite differences",gradient_error<.00002)
	raw.fill(Color(0,0,0,1))
	raw.set_pixel(0,0,Color(.01,0,0,1))
	var dry := Adapter.reconstruction_image(raw)
	check("zero plateau stays zero despite adjacent wet crest",Adapter.reconstruct(dry,Vector2(.20,.1))==Vector3.ZERO)
	var walls := [{"a":Vector2(0,-.3),"b":Vector2(0,.3),"material":"concrete"},{"a":Vector2(.16,-.3),"b":Vector2(.16,.3),"material":"concrete"}]
	var field := Echo.new()
	var area := Rect2(.02,-.1,.12,.2)
	field.begin(Vector2(.06,0),area,Vector2i(7,11),walls,func(p: Vector2):return p.x>=-.00001 and p.x<=.16001)
	while not field.complete:
		field.advance()
	var queries := field.queries
	var adapter := Adapter.new()
	var material := Wave.make_material([])
	check("live field texture published",adapter.update(material,field,area.get_center(),.30))
	var tex := adapter.texture
	var encoded := tex.get_image()
	var signed := field.make_image(.30)
	check("texture preserves signed samples and contains limited tangents",encoded.get_pixel(3,5).r==signed.get_pixel(3,5).r and encoded.get_format()==Image.FORMAT_RGBAF)
	var nonzero := false
	for y in range(11):
		for x in range(7):
			var v := encoded.get_pixel(x,y)
			nonzero = nonzero or absf(v.g)+absf(v.b)>.00000001
	check("live field has nonzero reconstructed tangents",nonzero)
	check("animation reuses texture without water queries",adapter.update(material,field,area.get_center(),.32) and adapter.texture==tex and field.queries==queries)
	check("shader uses four texel fetches and shared cubic reconstruction",material.shader.code.count("texelFetch(echo_field")==4 and material.shader.code.contains("echo_reconstruct"))
	print("RIPPLE_RECONSTRUCTION_V74 samples=",sample_count," nodal_error=",nodal_error," seam_error=",seam_error," gradient_error=",gradient_error," queries=",queries)
	print("RIPPLE_RECONSTRUCTION_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==10 and failures==0 else 1)
