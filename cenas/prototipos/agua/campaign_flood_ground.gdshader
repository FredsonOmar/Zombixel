shader_type spatial;
render_mode diffuse_burley;
uniform sampler2D state_field : filter_linear, repeat_disable;
uniform sampler2D gravel : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec2 field_uv;
varying vec2 pos;
varying vec3 base_color;
void vertex(){
	field_uv=UV;
	pos=VERTEX.xz;
	base_color=COLOR.rgb;
}
void fragment(){
	float moisture=texture(state_field,field_uv).g;
	vec3 coarse=texture(gravel,pos*1.2).rgb;
	vec3 vegetation=texture(grass,pos*0.85).rgb;
	float blend=clamp(base_color.g-base_color.r+0.45,0.0,1.0);
	ALBEDO=mix(coarse,vegetation,blend)*mix(vec3(0.8),base_color,0.28)*mix(vec3(1.0),vec3(0.50,0.55,0.53),moisture);
	ROUGHNESS=mix(0.92,0.48,moisture);
	SPECULAR=mix(0.22,0.37,moisture);
}
