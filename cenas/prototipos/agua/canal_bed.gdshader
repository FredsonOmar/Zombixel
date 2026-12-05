shader_type spatial;
render_mode diffuse_burley;
uniform vec4 soil : source_color = vec4(0.38,0.35,0.27,1.0);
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
	float large=noise2(p*0.77)*0.6+noise2(p*2.3)*0.4;
	float grain=noise2(p*24.0);
	float gravel=smoothstep(0.64,0.86,noise2(p*7.6))*0.19;
	vec3 c=soil.rgb*(0.67+large*0.62+grain*0.10);
	ALBEDO=mix(c,vec3(0.27,0.25,0.20),gravel);
	ROUGHNESS=0.92;
}
