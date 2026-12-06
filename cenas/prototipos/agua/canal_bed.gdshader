shader_type spatial;
render_mode diffuse_burley;
uniform vec4 soil : source_color = vec4(0.38,0.35,0.27,1.0);
uniform sampler2D gravel_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 wp;
float hash21(vec2 p) { return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float noise2(vec2 p) {
	vec2 i=floor(p), f=fract(p);
	f=f*f*(3.0-2.0*f);
	return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);
}
void vertex(){wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;}
void fragment(){
	vec2 p=wp.xz;
	float broad=noise2(p*0.57)*0.65+noise2(p*1.7)*0.35;
	vec2 warped=p+vec2(noise2(p*0.41),noise2(p*0.51+9.0))*0.35;
	vec3 gravel=texture(gravel_albedo,warped*1.55).rgb;
	vec3 finer=texture(gravel_albedo,vec2(-warped.y,warped.x)*3.2).rgb;
	float cover=smoothstep(0.27,0.73,broad);
	vec3 earth=soil.rgb*(0.68+broad*0.60);
	vec3 bed=mix(earth,mix(gravel,finer,0.38)*vec3(0.75,0.72,0.61),cover*0.83);
	float silt=1.0-smoothstep(0.02,0.075,abs(sin(p.y*4.6+noise2(p*0.9)*3.1)));
	ALBEDO=bed*(1.0-silt*0.08);
	vec3 nm=texture(gravel_normal,warped*1.55).rgb;
	NORMAL_MAP=mix(vec3(0.5,0.5,1.0),nm,cover*0.65);
	NORMAL_MAP_DEPTH=0.55;
	ROUGHNESS=0.93;
}
