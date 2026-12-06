shader_type spatial;
render_mode diffuse_burley;
uniform sampler2D grass_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
instance uniform float channel_center_x=0.0;
varying vec3 wp;
float hash21(vec2 p){vec3 q=fract(vec3(p.xyx)*0.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
void vertex(){wp=(MODEL_MATRIX*vec4(VERTEX,1)).xyz;}
void fragment(){
	vec2 p=wp.xz;
	float edge=max(0.0,abs(wp.x-channel_center_x)-4.0);
	float irregular=noise2(p*1.3);
	float splash=1.0-smoothstep(0.06,0.34+irregular*0.18,edge);
	float worn=(1.0-smoothstep(0.18,0.70+irregular*0.28,edge))*0.85;
	vec3 grass=texture(grass_albedo,p*0.85).rgb;
	vec3 mineral=texture(gravel_albedo,p*1.6).rgb*vec3(0.78,0.68,0.54);
	ALBEDO=mix(grass,mineral,worn)*mix(vec3(1),vec3(0.65,0.69,0.65),splash);
	ROUGHNESS=mix(0.94,0.66,splash);
	SPECULAR=mix(0.24,0.36,splash);
}
