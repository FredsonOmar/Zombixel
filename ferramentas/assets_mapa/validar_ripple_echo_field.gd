extends SceneTree
const Echo = preload("res://assets/3d/mapas/colecao_vila_ripple_echo_field.gd")
const Bounce = preload("res://assets/3d/mapas/colecao_vila_ripple_multibounce.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var walls := [{"a":Vector2(0,-.3),"b":Vector2(0,.3),"material":"concrete"},{"a":Vector2(.16,-.3),"b":Vector2(.16,.3),"material":"concrete"}]
	var center := Vector2(.06,0)
	var area := Rect2(.02,-.1,.12,.2)
	var calls := [0]
	var wet := func(p: Vector2):
		calls[0]+=1
		return p.x>=-.00001 and p.x<=.16001
	var echo := Echo.new()
	check("bounded cache initializes",echo.begin(center,area,Vector2i(7,11),walls,wet))
	check("incomplete field cannot be rendered",echo.make_image(.3)==null and echo.evaluate(Vector2(.08,0),.3)==Vector3.ZERO)
	var bounded := true
	while not echo.complete:
		var old := echo.queries
		var n := echo.advance(999)
		bounded = bounded and n<=8 and echo.queries-old<=8*Bounce.MAX_QUERIES
	check("incremental build bounded and complete",bounded and echo.cursor==77)
	var total_queries := int(calls[0])
	var point := Vector2(.08,0)
	var crest := echo.evaluate(point,.30)
	check("delayed double reflection contributes signed crest",crest.x>.0001)
	check("before second bounce field is dark",echo.evaluate(point,.05)==Vector3.ZERO)
	var p := Vector2(.083,.007)
	var eps := .00001
	var v := echo.evaluate(p,.30)
	var dx := (echo.evaluate(p+Vector2(eps,0),.30).x-echo.evaluate(p-Vector2(eps,0),.30).x)/(2.0*eps)
	var dy := (echo.evaluate(p+Vector2(0,eps),.30).x-echo.evaluate(p-Vector2(0,eps),.30).x)/(2.0*eps)
	check("interpolated slope matches finite differences",Vector2(dx,dy).distance_to(Vector2(v.y,v.z))<.001)
	var image := echo.make_image(.30)
	check("signed float image ready for shader",image!=null and image.get_format()==Image.FORMAT_RGBAF and image.get_size()==Vector2i(7,11) and absf(image.get_pixel(3,5).r-crest.x)<.000001)
	check("animation and image generation do not query terrain",calls[0]==total_queries)
	check("outside cache stays dark",echo.evaluate(Vector2(.4,0),.3)==Vector3.ZERO)
	echo.begin(center,area,Vector2i(7,11),walls,func(p: Vector2):return not (p.x>.025 and p.x<.045))
	check("topology rebuild invalidates old field immediately",echo.evaluate(point,.3)==Vector3.ZERO)
	while not echo.complete:
		echo.advance()
	check("blocked corridor removes both double paths",echo.evaluate(point,.3)==Vector3.ZERO)
	print("RIPPLE_ECHO_FIELD_CHECKS=",checks," FAILURES=",failures," initial_queries=",total_queries," crest=",crest.x)
	quit(0 if checks==11 and failures==0 else 1)
