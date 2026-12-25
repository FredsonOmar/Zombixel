shader_type spatial;
render_mode diffuse_burley;
uniform sampler2D stone_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float water_level=-0.3475;
instance uniform vec4 stone_tint : source_color = vec4(0.62,0.58,0.48,1.0);
instance uniform int reflection_proxy = 0;
varying vec3 wp;
varying vec3 wn;
void vertex(){wp=(MODEL_MATRIX*vec4(VERTEX,1)).xyz;wn=normalize(MODEL_NORMAL_MATRIX*NORMAL);}
void fragment(){
	if(reflection_proxy==1 && wp.y<water_level){discard;}
	vec3 n=normalize(wn);
	vec3 w=pow(abs(n),vec3(4.0));w/=max(dot(w,vec3(1)),0.001);
	vec2 tx=wp.zy*3.8,ty=wp.xz*3.8,tz=wp.xy*3.8;
	vec3 c=texture(stone_albedo,tx).rgb*w.x+texture(stone_albedo,ty).rgb*w.y+texture(stone_albedo,tz).rgb*w.z;
	float wet=1.0-smoothstep(0.03,0.19,wp.y-water_level);
	float grain=dot(c,vec3(0.2126,0.7152,0.0722));
	vec3 base=stone_tint.rgb*(0.90+clamp(grain*2.2,0.0,1.0)*0.75);
	ALBEDO=base*mix(vec3(1.0),vec3(0.65,0.72,0.69),wet);
	ROUGHNESS=mix(0.91,0.58,wet);
	SPECULAR=mix(0.22,0.36,wet);
	vec3 nx=texture(stone_normal,tx).xyz*2.0-1.0;
	vec3 ny=texture(stone_normal,ty).xyz*2.0-1.0;
	vec3 nz=texture(stone_normal,tz).xyz*2.0-1.0;
	vec3 bump=vec3(0,nx.y,nx.x)*w.x+vec3(ny.x,0,ny.y)*w.y+vec3(nz.x,nz.y,0)*w.z;
	bump-=n*dot(n,bump);
	NORMAL=normalize((VIEW_MATRIX*vec4(normalize(n+bump*0.38),0)).xyz);
}
