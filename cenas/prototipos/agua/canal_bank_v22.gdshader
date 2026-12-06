shader_type spatial;
render_mode diffuse_burley;
uniform float water_level = -0.3475;
uniform sampler2D concrete_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D concrete_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D concrete_roughness : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D wetness_field : repeat_disable, filter_linear;
uniform vec2 channel_origin=vec2(0.0);
uniform bool wetness_debug=false;
varying vec3 wp;
vec2 moisture_at(vec3 p){
	float side=step(channel_origin.x,p.x);
	float h=clamp((p.y-water_level+0.12)/0.72,0.5/24.0,23.5/24.0);
	float z=clamp((p.z-channel_origin.y+8.0)/16.0,0.5/80.0,79.5/80.0);
	return texture(wetness_field,vec2(z,(side+h)*0.5)).rg;
}
varying vec3 wn;
float hash21(vec2 p){vec3 q=fract(vec3(p.xyx)*0.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
void vertex(){wp=(MODEL_MATRIX*vec4(VERTEX,1)).xyz;wn=normalize(MODEL_NORMAL_MATRIX*NORMAL);}
void fragment(){
	vec3 n=normalize(wn);
	vec3 w=pow(abs(n),vec3(5.0));w/=max(dot(w,vec3(1)),0.001);
	vec2 tx=wp.zy*1.35,ty=wp.xz*1.35,tz=wp.xy*1.35;
	vec3 c=texture(concrete_albedo,tx).rgb*w.x+texture(concrete_albedo,ty).rgb*w.y+texture(concrete_albedo,tz).rgb*w.z;
	float r=texture(concrete_roughness,tx).r*w.x+texture(concrete_roughness,ty).r*w.y+texture(concrete_roughness,tz).r*w.z;
	float along=wp.x+wp.z*1.13;
	float patch=noise2(vec2(along*1.4,wp.y*3.1));
	float pores=noise2(vec2(along*8.0,wp.y*12.0));
	float height=wp.y-water_level;
	float wet_top=0.12+0.16*patch+0.045*pores;
	float damp=1.0-smoothstep(wet_top-0.06,wet_top+0.055,height);
	float film=1.0-smoothstep(0.015,0.08+0.035*patch,height);
	vec2 memory=moisture_at(wp);
	damp=max(memory.r*(0.87+0.13*patch),1.0-smoothstep(-0.01,0.02,height));
	film=max(memory.g,1.0-smoothstep(-0.01,0.02,height));
	float mineral=exp(-((height-wet_top)*21.0)*((height-wet_top)*21.0))*smoothstep(0.40,0.8,patch)*0.38;
	float moss=smoothstep(0.54,0.82,patch*0.72+pores*0.28)*(1.0-smoothstep(0.06,0.34,height))*smoothstep(-0.10,0.02,height);
	vec3 dry=c*vec3(0.92,0.94,0.90);
	ALBEDO=mix(dry,dry*vec3(0.50,0.57,0.55),damp);
	ALBEDO=mix(ALBEDO,vec3(0.19,0.23,0.10),moss*0.58);
	ALBEDO=mix(ALBEDO,vec3(0.40,0.37,0.29),mineral);
	ROUGHNESS=mix(clamp(r*0.6+0.4,0.65,0.98),0.31,film);
	SPECULAR=mix(0.26,0.48,film);
	if(wetness_debug){ALBEDO=vec3(memory.r,memory.g,0.0);EMISSION=ALBEDO*0.5;}
	// World-space triplanar bump detail without stretched box UVs.
	vec3 nx=texture(concrete_normal,tx).xyz*2.0-1.0;
	vec3 ny=texture(concrete_normal,ty).xyz*2.0-1.0;
	vec3 nz=texture(concrete_normal,tz).xyz*2.0-1.0;
	vec3 bump=vec3(0,nx.y,nx.x)*w.x+vec3(ny.x,0,ny.y)*w.y+vec3(nz.x,nz.y,0)*w.z;
	bump-=n*dot(n,bump);
	NORMAL=normalize((VIEW_MATRIX*vec4(normalize(n+bump*mix(0.32,0.18,film)),0)).xyz);
}
