extends Node
## Persistent GPU atlas, one readback, then assemble one face per process frame.
const FILTER=preload("res://codigo/apresentacao/iluminacao/reflection_ggx_filter.gdshader")
var vp:SubViewport
var mat:ShaderMaterial
var atlas:Image
var raw:Array[Image]=[]
var result:Array[Image]=[]
var output:Cubemap
var busy:=false
var waiting_draw:=false
var failed:=false
var elapsed_ms:=0.0
var read_ms:=0.0
var max_pack_ms:=0.0
var started:=0
func _ready()->void:
	vp=SubViewport.new()
	vp.size=Vector2i(384,127)
	vp.use_hdr_2d=true
	vp.render_target_update_mode=SubViewport.UPDATE_DISABLED
	add_child(vp)
	var rect:=ColorRect.new()
	rect.size=Vector2(384,127)
	vp.add_child(rect)
	mat=ShaderMaterial.new()
	mat.shader=FILTER
	rect.material=mat
	RenderingServer.frame_post_draw.connect(_on_draw)
func _exit_tree()->void:
	if RenderingServer.frame_post_draw.is_connected(_on_draw):
		RenderingServer.frame_post_draw.disconnect(_on_draw)
	cancel()
func begin(source:Cubemap, images:Array[Image])->bool:
	if busy or source==null or images.size()!=6:return false
	for im in images:
		if im==null or im.get_size()!=Vector2i(128,128):return false
		if im.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH] or im.get_format()!=images[0].get_format():return false
	raw.assign(images)
	result.clear()
	output=null
	failed=false
	busy=true
	waiting_draw=true
	started=Time.get_ticks_usec()
	mat.set_shader_parameter("source_cube",source)
	vp.render_target_update_mode=SubViewport.UPDATE_ONCE
	return true
func _on_draw()->void:
	if not busy or not waiting_draw:return
	waiting_draw=false
	var start:=Time.get_ticks_usec()
	atlas=vp.get_texture().get_image()
	read_ms=float(Time.get_ticks_usec()-start)/1000.0
	mat.set_shader_parameter("source_cube",null)
	if atlas==null or atlas.get_size()!=Vector2i(384,127):
		cancel()
		failed=true
func _process(_delta:float)->void:
	if not busy or waiting_draw or atlas==null:return
	var start:=Time.get_ticks_usec()
	var face:=result.size()
	if face<6:
		var im:=raw[face].duplicate() as Image
		im.clear_mipmaps()
		var fmt:=im.get_format()
		var bytes:=im.get_data()
		var y:=0
		var side:=64
		while side>=1:
			var mip:=atlas.get_region(Rect2i(face*64,y,side,side))
			if mip.get_format()!=fmt:mip.convert(fmt)
			bytes.append_array(mip.get_data())
			y+=side
			side/=2
		result.append(Image.create_from_data(128,128,true,fmt,bytes))
	else:
		var next:=Cubemap.new()
		if next.create_from_images(result)==OK:output=next
		else:failed=true
		raw.clear()
		result.clear()
		atlas=null
		busy=false
		elapsed_ms=float(Time.get_ticks_usec()-started)/1000.0
	max_pack_ms=maxf(max_pack_ms,float(Time.get_ticks_usec()-start)/1000.0)
func take()->Cubemap:
	var value:=output
	output=null
	return value
func cancel()->void:
	busy=false
	waiting_draw=false
	failed=false
	output=null
	atlas=null
	raw.clear()
	result.clear()
	if is_instance_valid(vp):vp.render_target_update_mode=SubViewport.UPDATE_DISABLED
	if mat!=null:mat.set_shader_parameter("source_cube",null)
