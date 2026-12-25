extends RefCounted
## Shared deterministic, tileable microtexture; never edits source materials.
const RES:=64
const LEVELS:=16
var pattern: Image
var normal: ImageTexture
var cache: Dictionary={}

func prepare() -> void:
	if pattern!=null: return
	var noise:=FastNoiseLite.new()
	noise.seed=7919
	noise.frequency=0.085
	noise.fractal_octaves=3
	pattern=noise.get_seamless_image(RES,RES)
	var normals:=pattern.duplicate()
	normals.bump_map_to_normal_map(2.0)
	normals.generate_mipmaps()
	normal=ImageTexture.create_from_image(normals)

func maps(level: int,bark: bool) -> Dictionary:
	prepare()
	var key:=Vector2i(level,int(bark))
	if cache.has(key): return cache[key]
	var rough:=Image.create_empty(RES,RES,false,Image.FORMAT_RGB8)
	var tint:=Image.create_empty(RES,RES,false,Image.FORMAT_RGB8)
	var fill:=float(level)/LEVELS
	for y in RES:
		for x in RES:
			var n:=pattern.get_pixel(x,y).r
			var coverage:=smoothstep(0.24,0.78,n)
			var local:=fill*lerpf(0.22,1.0,coverage)
			var r:=1.0-local*(0.54 if bark else 0.49)
			var t:=1.0-local*(0.32 if bark else 0.23)
			rough.set_pixel(x,y,Color(r,r,r))
			tint.set_pixel(x,y,Color(t,t,t))
	rough.generate_mipmaps()
	tint.generate_mipmaps()
	var result: Dictionary={"rough":ImageTexture.create_from_image(rough),"tint":ImageTexture.create_from_image(tint)}
	cache[key]=result
	return result

func apply(wet: StandardMaterial3D,original: StandardMaterial3D,fill: float,bark: bool) -> void:
	var level:=clampi(roundi(fill*LEVELS),0,LEVELS)
	var textures:=maps(level,bark)
	wet.albedo_color=original.albedo_color
	wet.albedo_texture=textures.tint
	wet.roughness=original.roughness
	wet.roughness_texture=textures.rough
	wet.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_RED
	wet.metallic_specular=original.metallic_specular
	wet.uv1_triplanar=true
	wet.uv1_world_triplanar=true
	wet.uv1_scale=Vector3(1.7,0.55,1.7) if bark else Vector3.ONE*2.3
	wet.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	wet.normal_enabled=true
	wet.normal_texture=normal
	wet.normal_scale=fill*(0.46 if bark else 0.35)
