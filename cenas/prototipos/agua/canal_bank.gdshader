shader_type spatial;
render_mode diffuse_burley;
uniform float water_level = -0.3475;
varying vec3 wp;
float hash21(vec2 p) { return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float noise2(vec2 p) {
	vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
	return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);
}
void vertex(){wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;}
void fragment(){
	vec2 p=vec2(wp.x+wp.z,wp.y);
	float patina=noise2(p*2.8)*0.6+noise2(p*9.0)*0.4;
	float wet=1.0-smoothstep(water_level+0.025,water_level+0.22+patina*0.12,wp.y);
	float moss=smoothstep(0.47,0.83,patina)*(1.0-smoothstep(water_level+0.16,water_level+0.34,wp.y));
	vec3 dry=mix(vec3(0.30,0.29,0.25),vec3(0.56,0.53,0.46),patina);
	ALBEDO=mix(dry,dry*vec3(0.46,0.52,0.51),wet);
	ALBEDO=mix(ALBEDO,vec3(0.15,0.21,0.095),moss*0.65);
	ROUGHNESS=mix(0.88,0.29,wet);
	SPECULAR=mix(0.25,0.48,wet);
}
