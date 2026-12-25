shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform vec4 base_color : source_color = vec4(0.9,0.9,0.9,1.0);
uniform float surface_metallic : hint_range(0.0,1.0) = 1.0;
uniform float local_weight : hint_range(0.0,1.0) = 0.85;
uniform float surface_ao : hint_range(0.0,1.0) = 1.0;
uniform sampler2D albedo_map : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D ao_map : filter_linear_mipmap, repeat_enable;
uniform sampler2D metallic_map : filter_linear_mipmap, repeat_enable;
uniform sampler2D roughness_map : filter_linear_mipmap, repeat_enable;
uniform vec4 metallic_channel=vec4(1.0,0.0,0.0,0.0);
uniform vec4 roughness_channel=vec4(1.0,0.0,0.0,0.0);
uniform float surface_anisotropy=0.0;
uniform bool has_metallic=false;
uniform bool has_roughness=false;
uniform bool has_albedo=false;
uniform bool has_normal=false;
uniform bool has_ao=false;
uniform vec2 uv_scale=vec2(1.0);
uniform vec2 uv_offset=vec2(0.0);
uniform float normal_strength=1.0;
uniform float surface_specular=0.5;
uniform bool ggx_prefiltered=false;
uniform samplerCube room_cube : filter_linear_mipmap;
uniform samplerCube previous_cube : filter_linear_mipmap;
uniform float capture_blend : hint_range(0.0,1.0)=1.0;
uniform vec3 room_center;
uniform vec3 room_min;
uniform vec3 room_max;
uniform float surface_roughness : hint_range(0.0,1.0) = 0.12;
varying vec3 world_position;
varying vec3 world_normal;
void vertex(){
	world_position=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
	world_normal=normalize(MODEL_NORMAL_MATRIX*NORMAL);
}
void fragment(){
	vec2 uv=UV*uv_scale+uv_offset;
	float rough=clamp(surface_roughness*(has_roughness?dot(texture(roughness_map,uv),roughness_channel):1.0),0.0,1.0);
	float metal=clamp(surface_metallic*(has_metallic?dot(texture(metallic_map,uv),metallic_channel):1.0),0.0,1.0);
	vec3 n=normalize(world_normal);
	if (has_normal) {
		vec3 tex_n=texture(normal_map,uv).xyz*2.0-1.0;
		tex_n.z=sqrt(max(0.0,1.0-dot(tex_n.xy,tex_n.xy)));
		vec3 mapped=normalize(mat3(normalize(TANGENT),normalize(BINORMAL),normalize(NORMAL))*tex_n);
		n=normalize(mat3(INV_VIEW_MATRIX)*normalize(mix(NORMAL,mapped,normal_strength)));
		NORMAL_MAP=texture(normal_map,uv).xyz;
		NORMAL_MAP_DEPTH=normal_strength;
	}
	vec3 v=normalize(mat3(INV_VIEW_MATRIX)*VIEW);
	vec3 r=reflect(-v,n);
	vec3 safe_r=sign(r+vec3(0.000001))*max(abs(r),vec3(0.000001));
	vec3 t=max((room_min-world_position)/safe_r,(room_max-world_position)/safe_r);
	float hit=max(0.0,min(t.x,min(t.y,t.z)));
	vec3 corrected=world_position+r*hit-room_center;
	vec3 radiance=textureLod(room_cube,normalize(corrected),rough*((ggx_prefiltered?7.0:5.0))).rgb;
	if (capture_blend<1.0) {
		radiance=mix(textureLod(previous_cube,normalize(corrected),rough*((ggx_prefiltered?7.0:5.0))).rgb,radiance,capture_blend);
	}
	ALBEDO=base_color.rgb*(has_albedo?texture(albedo_map,uv).rgb:vec3(1.0));
	SPECULAR=surface_specular;
	METALLIC=metal;
	ROUGHNESS=rough;
	ANISOTROPY=surface_anisotropy;
	AO=surface_ao*(has_ao?texture(ao_map,uv).r:1.0);
	vec3 edge=min(world_position-room_min,room_max-world_position);
	float weight=smoothstep(0.0,0.20,min(edge.x,min(edge.y,edge.z)));
	// Capture camera retains native PBR but never samples its own cached radiance.
	bool capture_pass=(CAMERA_VISIBLE_LAYERS & uint(131072))!=uint(0);
	RADIANCE=vec4(radiance,capture_pass?0.0:local_weight*weight);
}