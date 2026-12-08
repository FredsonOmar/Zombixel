shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Base and coating maps remain aligned within each scanned material.
uniform sampler2D base_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D base_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D base_rough : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_rough : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec2 uv_tiles = vec2(1.0);
uniform float normal_strength : hint_range(0.0,1.0,0.01) = 0.7;
group_uniforms Coating;
uniform float plaster_amount : hint_range(0.0,1.0,0.01) = 0.0;
uniform float plaster_damage : hint_range(0.0,1.0,0.01) = 0.0;
uniform float coating_relief : hint_range(0.0,0.01,0.0005) = 0.003;
group_uniforms Weathering;
uniform float ageing : hint_range(0.0,1.0,0.01) = 0.0;
uniform float mortar_wear : hint_range(0.0,1.0,0.01) = 0.0;
uniform float porosity : hint_range(0.0,1.0,0.01) = 0.0;
uniform float damp_history : hint_range(0.0,1.0,0.01) = 0.65;
uniform float seepage : hint_range(0.0,1.0,0.01) = 0.0;
uniform float mineral_amount : hint_range(0.0,1.0,0.01) = 0.0;
uniform float wetness : hint_range(0.0,1.0,0.01) = 0.0;
group_uniforms;
varying vec3 local_at;

float hash2(vec2 p) {
	p = fract(p*vec2(123.34,456.21));
	p += dot(p,p+45.32);
	return fract(p.x*p.y);
}
float noise2(vec2 p,float fp) {
	if(fp>=1.0){return 0.5;}
	vec2 i=floor(p);
	vec2 f=fract(p);
	f=f*f*(3.0-2.0*f);
	float a=mix(hash2(i),hash2(i+vec2(1,0)),f.x);
	float b=mix(hash2(i+vec2(0,1)),hash2(i+vec2(1,1)),f.x);
	return mix(mix(a,b,f.y),0.5,smoothstep(0.35,1.0,fp));
}
void vertex(){
	local_at=VERTEX;
}
void fragment(){
	vec2 p=UV*max(uv_tiles,vec2(0.001));
	vec2 dx=dFdx(p);
	vec2 dy=dFdy(p);
	float fp=max(length(dx),length(dy));
	vec3 raw=textureGrad(base_color,p,dx,dy).rgb;
	vec3 normal_sample=textureGrad(base_normal,p,dx,dy).rgb;
	float rough=textureGrad(base_rough,p,dx,dy).r;
	float broad=noise2(p*3.1+vec2(19.0,42.0),fp*3.1);
	float mid=noise2(p*13.0+vec2(51.0,8.0),fp*13.0);
	float grain=noise2(p*93.0+vec2(71.0,23.0),fp*93.0);
	float age=clamp(ageing,0.0,1.0);
	vec3 color=raw*mix(1.0,0.72+0.38*broad,age);
	float height_offset=0.0;
	// Dark, rough scan regions are only a proxy for mortar recesses.
	float luma=dot(raw,vec3(0.2126,0.7152,0.0722));
	float joint=(1.0-smoothstep(0.08,0.24,luma))*smoothstep(0.52,0.91,rough);
	float erosion=clamp(mortar_wear,0.0,1.0)*joint*smoothstep(0.28,0.72,mid);
	color*=1.0-erosion*0.55;
	rough=mix(rough,0.99,erosion);
	height_offset-=erosion*0.002;
	float coating=0.0;
	if(plaster_amount>0.0){
		float damage=clamp(plaster_damage,0.0,1.0);
		float field=broad*0.65+mid*0.25+grain*0.10;
		float threshold=mix(0.88,0.34,damage);
		float aa=clamp(fwidth(field)*0.8,0.014,0.16);
		float missing=smoothstep(threshold-aa,threshold+aa,field)*smoothstep(0.0,0.25,damage);
		coating=clamp(plaster_amount,0.0,1.0)*(1.0-missing);
		vec3 plaster=textureGrad(plaster_color,p,dx,dy).rgb;
		vec3 pn=textureGrad(plaster_normal,p,dx,dy).rgb;
		float pr=textureGrad(plaster_rough,p,dx,dy).r;
		color=mix(color,plaster*mix(1.0,0.68+0.42*broad,age),coating);
		normal_sample=mix(normal_sample,pn,coating);
		rough=mix(rough,pr,coating);
		height_offset=mix(height_offset,clamp(coating_relief,0.0,0.01),coating);
	}
	float pores=clamp(porosity,0.0,1.0)*smoothstep(0.67,0.85,grain)*(1.0-smoothstep(0.35,1.0,fp*93.0));
	color*=1.0-pores*0.35;
	rough=mix(rough,0.98,pores);
	height_offset-=pores*0.001;
	float history=clamp(damp_history,0.0,1.0);
	float stain=0.0;
	if(seepage>0.0){
		// Local Y up; artistic static runoff and rising damp proxy.
		vec2 q=vec2(local_at.x+local_at.z*0.71,local_at.y)*vec2(11.0,2.0);
		float qfp=max(length(dFdx(q)),length(dFdy(q)));
		float streak=noise2(q+vec2(31.0,8.0),qfp);
		stain=clamp(seepage,0.0,1.0)*history*smoothstep(0.37,0.77,streak*0.65+broad*0.35);
		color*=mix(vec3(1.0),vec3(0.48,0.53,0.44),stain*0.85);
		rough=mix(rough,0.93,stain);
	}
	float wet=clamp(wetness,0.0,1.0);
	if(mineral_amount>0.0){
		float crust=smoothstep(0.36,0.71,broad*0.65+mid*0.35)*smoothstep(0.25,0.73,mid);
		float salt=clamp(mineral_amount,0.0,1.0)*history*max(crust,stain*0.25)*(1.0-wet*0.8);
		color=mix(color,vec3(0.72,0.70,0.65)*mix(0.75,1.1,grain),salt*0.75);
		rough=mix(rough,0.99,salt);
		height_offset+=salt*grain*0.001;
	}
	float water=wet*mix(0.62,1.0,broad);
	color*=1.0-water*mix(0.30,0.40,1.0-coating);
	rough=mix(rough,0.23,water*0.7);
	ALBEDO=color;
	NORMAL_MAP=normal_sample;
	NORMAL_MAP_DEPTH=clamp(normal_strength,0.0,1.0)*(1.0-water*0.35);
	ROUGHNESS=clamp(rough,0.08,1.0);
	METALLIC=0.0;
	SPECULAR=0.5;
	// Apparent relief only. Derivatives stay outside the optional branches.
	float h=height_offset*(1.0-smoothstep(0.015,0.06,fp));
	vec3 px=dFdx(VERTEX);
	vec3 py=dFdy(VERTEX);
	vec3 n=normalize(NORMAL);
	vec3 a=cross(py,n);
	vec3 b=cross(n,px);
	float det=dot(px,a);
	float safe_det=(det<0.0?-1.0:1.0)*max(abs(det),0.00000001);
	vec3 grad=(a*dFdx(h)+b*dFdy(h))/safe_det;
	grad/=max(1.0,length(grad)/0.55);
	NORMAL=normalize(n-grad);
}
