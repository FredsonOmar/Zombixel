shader_type spatial;
render_mode diffuse_burley;
uniform sampler2D field : repeat_disable, filter_linear;
uniform sampler2D gravel : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grass : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec2 extent=vec2(11.5,17.5);
varying vec2 field_uv;
varying vec2 position_xz;
vec2 uv_field(vec2 uv){return (uv*vec2(23,35)+0.5)/vec2(24,36);}
float hash21(vec2 p){vec3 q=fract(vec3(p.xyx)*0.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
void vertex(){
	field_uv=uv_field(UV);
	position_xz=VERTEX.xz;
	VERTEX.y=textureLod(field,field_uv,0.0).b;
	vec2 s=1.0/vec2(24,36);
	float dx=textureLod(field,field_uv+vec2(s.x,0),0.0).b-textureLod(field,field_uv-vec2(s.x,0),0.0).b;
	float dz=textureLod(field,field_uv+vec2(0,s.y),0.0).b-textureLod(field,field_uv-vec2(0,s.y),0.0).b;
	NORMAL=normalize(vec3(-dx,1.0,-dz));
}
void fragment(){
	vec4 state=texture(field,field_uv);
	float wet=state.g;
	vec2 p=position_xz;
	float center=1.1*sin((p.y+8.75)*0.38);
	float wear=1.0-smoothstep(1.0,4.0,abs(p.x-center)+noise2(p*0.7)*1.4);
	float patch=noise2(p*0.8);
	vec3 stone=texture(gravel,p*1.25).rgb*vec3(0.83,0.77,0.65);
	vec3 mud=mix(vec3(0.16,0.115,0.07),vec3(0.31,0.235,0.15),patch);
	vec3 base=mix(texture(grass,p*0.78).rgb,mix(mud,stone,0.45+patch*0.35),wear);
	ALBEDO=base*mix(vec3(1.0),vec3(0.48,0.54,0.54),wet);
	NORMAL_MAP=mix(vec3(0.5,0.5,1.0),texture(gravel_normal,p*1.25).rgb,wear*0.55);
	NORMAL_MAP_DEPTH=0.65;
	ROUGHNESS=mix(0.94,0.46,wet);
	SPECULAR=mix(0.24,0.36,wet);
}
