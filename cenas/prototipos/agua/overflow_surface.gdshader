shader_type spatial;
render_mode blend_mix, cull_disabled, diffuse_burley;
uniform sampler2D field : repeat_disable, filter_linear;
uniform float wave_time=0.0;
uniform bool contact_optics=true;
varying vec2 field_uv;
varying vec2 position_xz;
float hash21(vec2 p){vec3 q=fract(vec3(p.xyx)*0.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
float wave_field(vec2 p,float t){
	vec2 q=p*2.6+vec2(0.23,-0.78)*t;
	return noise2(q)*0.65+noise2(vec2(-q.y,q.x)*2.13+vec2(t*0.18,-t*0.11))*0.35;
}
vec2 uv_field(vec2 uv){return (uv*vec2(23,35)+0.5)/vec2(24,36);}
float head(vec2 uv,float fallback){
	vec4 s=textureLod(field,uv,0.0);
	ivec2 c=clamp(ivec2(uv*vec2(24,36)),ivec2(0),ivec2(23,35));
	if(texelFetch(field,c,0).a< -0.5){return fallback;}
	return s.b+s.r;
}
void vertex(){
	field_uv=uv_field(UV);
	position_xz=VERTEX.xz;
	vec4 state=textureLod(field,field_uv,0.0);

	vec2 s=1.0/vec2(24,36);
	float center=state.b+state.r;
	float dx=head(field_uv+vec2(s.x,0),center)-head(field_uv-vec2(s.x,0),center);
	float dz=head(field_uv+vec2(0,s.y),center)-head(field_uv-vec2(0,s.y),center);
	float wet=smoothstep(0.008,0.065,state.r);
	VERTEX.y=state.b+state.r+0.003;
	VERTEX.y+=(wave_field(position_xz,wave_time)-0.5)*0.003*wet;
	NORMAL=normalize(vec3(-clamp(dx,-0.14,0.14),1.0,-clamp(dz,-0.14,0.14)));
}
void fragment(){
	vec4 state=texture(field,field_uv);
	float d=state.r;
	ivec2 cell=clamp(ivec2(field_uv*vec2(24,36)),ivec2(0),ivec2(23,35));
	if(d<0.002 || texelFetch(field,cell,0).a < -0.5){discard;}
	float cover=smoothstep(0.002,0.018,d);
	float optical=1.0-exp(-d*3.8);
	vec2 p=position_xz;
	float amp=smoothstep(0.009,0.07,d);
	float footprint=max(length(dFdx(p)),length(dFdy(p)));
	float filter_wave=1.0-smoothstep(0.08,0.30,footprint);
	float e=0.045;
	vec2 slope=vec2(wave_field(p+vec2(e,0),wave_time)-wave_field(p-vec2(e,0),wave_time),wave_field(p+vec2(0,e),wave_time)-wave_field(p-vec2(0,e),wave_time))*0.08*amp*filter_wave;
	NORMAL=normalize(NORMAL+mat3(VIEW_MATRIX)*vec3(-slope.x,0,-slope.y));
	float fresnel=0.02037+0.97963*pow(1.0-max(dot(normalize(NORMAL),normalize(VIEW)),0.0),5.0);
	vec3 reflected=normalize(mat3(INV_VIEW_MATRIX)*reflect(-normalize(VIEW),NORMAL));
	vec3 sky=mix(vec3(0.55,0.62,0.65),vec3(0.13,0.26,0.38),pow(max(reflected.y,0.0),0.55));
	float cloud=smoothstep(0.40,0.73,noise2(reflected.xz*3.5+vec2(11.2,7.4)));
	sky=mix(sky,vec3(0.66,0.70,0.71),cloud*0.32);
	float contact=contact_optics?max(state.a,0.0)*smoothstep(0.015,0.09,d):0.0;
	float froth=contact*smoothstep(0.56,0.81,noise2(p*13.0+vec2(0.0,-wave_time*0.35)))*0.20;
	ALBEDO=mix(mix(vec3(0.24,0.20,0.115),vec3(0.12,0.145,0.105),optical),vec3(0.66,0.69,0.62),froth);
	EMISSION=sky*fresnel*0.42*cover;
	METALLIC=0.0;
	SPECULAR=0.5;
	ROUGHNESS=mix(0.20,0.29,amp)+contact*0.13+froth*0.25;
	ALPHA=cover*clamp(0.12+optical*0.67+fresnel*0.65,0.0,0.96);
}
