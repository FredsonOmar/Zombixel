extends RefCounted
const SHADER:=preload("res://cenas/prototipos/agua/campaign_flood_sprite_reflection.gdshader")

static func supported(node: Node) -> bool:
	return node is AnimatedSprite3D and node.sprite_frames!=null and node.billboard==BaseMaterial3D.BILLBOARD_FIXED_Y and not node.shaded and node.axis==Vector3.AXIS_Z

static func create(level: float) -> MeshInstance3D:
	var proxy:=MeshInstance3D.new()
	proxy.mesh=QuadMesh.new()
	var mat:=ShaderMaterial.new()
	mat.shader=SHADER
	mat.set_shader_parameter("water_level",level)
	proxy.material_override=mat
	proxy.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return proxy

static func sync(source: AnimatedSprite3D,proxy: MeshInstance3D,cam: Camera3D) -> bool:
	if not supported(source) or not source.is_visible_in_tree(): return false
	var frames:=source.sprite_frames
	if not frames.has_animation(source.animation) or source.frame>=frames.get_frame_count(source.animation): return false
	var tex:=frames.get_frame_texture(source.animation,source.frame)
	if tex==null: return false
	var extent:=tex.get_size()
	var region:=Vector4(0,0,1,1)
	var atlas: Texture2D=tex
	if tex is AtlasTexture:
		atlas=tex.atlas
		if atlas==null or tex.margin!=Rect2(): return false
		var size:=atlas.get_size()
		region=Vector4(tex.region.position.x/size.x,tex.region.position.y/size.y,tex.region.size.x/size.x,tex.region.size.y/size.y)
	var mat: ShaderMaterial=proxy.material_override
	mat.set_shader_parameter("atlas",atlas)
	mat.set_shader_parameter("atlas_region",region)
	mat.set_shader_parameter("tint",source.modulate)
	mat.set_shader_parameter("flip_h",source.flip_h)
	mat.set_shader_parameter("flip_v",source.flip_v)
	mat.set_shader_parameter("cutoff",maxf(source.alpha_scissor_threshold,0.001))
	var forward:=cam.global_basis.z if cam.projection==Camera3D.PROJECTION_ORTHOGONAL else cam.global_position-source.global_position
	forward.y=0.0
	if forward.length_squared()<0.000001: return false
	forward=forward.normalized()
	var right:=Vector3.UP.cross(forward).normalized()
	var basis:=Basis(right,Vector3.UP,forward)*Basis(Vector3.BACK,source.rotation.z)
	basis=basis.scaled_local(source.global_basis.get_scale().abs())
	var quad: QuadMesh=proxy.mesh
	quad.size=extent*source.pixel_size
	var offset:=source.offset*source.pixel_size
	if not source.centered: offset+=extent*source.pixel_size*0.5
	proxy.global_transform=Transform3D(basis,source.global_position+basis*Vector3(offset.x,offset.y,0))
	return true
