shader_type spatial;
render_mode diffuse_burley;
uniform sampler2D gravel_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel_rough : repeat_enable, filter_linear_mipmap_anisotropic;
uniform float water_level = -0.3475;
instance uniform vec2 bed_origin = vec2(0.0);
varying vec3 wp;
float hash21(vec2 p){vec3 q=fract(vec3(p.xyx)*0.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
void vertex(){wp=(MODEL_MATRIX*vec4(VERTEX,1)).xyz;}
void fragment(){
	vec2 p=wp.xz-bed_origin;
	float depth=max(0.0,water_level-wp.y);
	float shelf=1.0-smoothstep(0.12,0.65,depth);
	float broad=noise2(p*0.44)*0.68+noise2(p*1.32+7.0)*0.32;
	vec2 warped=p+vec2(noise2(p*0.47),noise2(p*0.58+9.0))*0.58;
	vec2 uv=warped*0.95;
	vec2 uv2=vec2(-warped.y,warped.x)*2.6;
	vec3 coarse=texture(gravel_albedo,uv).rgb;
	vec3 fine=texture(gravel_albedo,uv2).rgb;
	float gravel_cover=smoothstep(0.23,0.76,broad+shelf*0.20);
	vec3 mud=mix(vec3(0.18,0.135,0.092),vec3(0.34,0.28,0.18),broad);
	float streak=noise2(vec2(p.x*4.0,p.y*0.72)+vec2(noise2(p*0.7)*1.4,0));
	float silt=smoothstep(0.50,0.86,streak)*(1.0-shelf*0.45);
	vec3 gravel=mix(coarse,fine,0.28)*vec3(0.94,0.88,0.76);
	ALBEDO=mix(mud,gravel,gravel_cover*0.92)*(1.0-silt*0.17);
	vec3 nm=texture(gravel_normal,uv).rgb;
	NORMAL_MAP=mix(vec3(0.5,0.5,1.0),nm,gravel_cover*0.86);
	NORMAL_MAP_DEPTH=0.85;
	ROUGHNESS=clamp(mix(0.88,texture(gravel_rough,uv).r,gravel_cover*0.72),0.65,0.99);
	SPECULAR=0.23;
}
