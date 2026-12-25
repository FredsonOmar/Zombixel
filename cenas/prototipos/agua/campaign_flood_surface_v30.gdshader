shader_type spatial;
render_mode blend_mix, cull_disabled, diffuse_burley;
uniform sampler2D state_field : filter_linear, repeat_disable;
uniform vec2 grid_size;
uniform float clock=0.0;
varying vec2 field_uv;
varying vec2 pos;
float hash21(vec2 p){vec3 q=fract(vec3(p.xyx)*0.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
float waves(vec2 p){return noise2(p*3.2+vec2(0.24,-0.67)*clock)*0.6+noise2(p*6.9+vec2(-0.33,-0.18)*clock)*0.4;}
float head(vec2 uv,float fallback){
	vec4 s=textureLod(state_field,uv,0.0);
	ivec2 c=clamp(ivec2(uv*grid_size),ivec2(0),ivec2(grid_size)-1);
	return texelFetch(state_field,c,0).a<0.5?s.b+s.r:fallback;
}
void vertex(){
	field_uv=UV;
	pos=VERTEX.xz;
	vec4 s=textureLod(state_field,field_uv,0.0);
	float center=s.b+s.r;
	vec2 e=1.0/grid_size;
	float dx=head(field_uv+vec2(e.x,0),center)-head(field_uv-vec2(e.x,0),center);
	float dz=head(field_uv+vec2(0,e.y),center)-head(field_uv-vec2(0,e.y),center);
	VERTEX.y=center+0.004+(waves(pos)-0.5)*0.003*smoothstep(0.008,0.06,s.r);
	NORMAL=normalize(vec3(-clamp(dx,-0.065,0.065),1.0,-clamp(dz,-0.065,0.065)));
}
void fragment(){
	vec4 s=texture(state_field,field_uv);
	ivec2 c=clamp(ivec2(field_uv*grid_size),ivec2(0),ivec2(grid_size)-1);
	if(s.r<0.002||texelFetch(state_field,c,0).a>0.5){discard;}
	float cover=smoothstep(0.002,0.015,s.r);
	float view_cos=max(abs(dot(normalize(NORMAL),normalize(VIEW))),0.25);
	float optical=1.0-exp(-s.r*1.25/view_cos);
	float amp=smoothstep(0.009,0.06,s.r)*(1.0-smoothstep(0.06,0.25,max(length(dFdx(pos)),length(dFdy(pos)))));
	float e=0.04;
	vec2 slope=vec2(waves(pos+vec2(e,0))-waves(pos-vec2(e,0)),waves(pos+vec2(0,e))-waves(pos-vec2(0,e)))*amp*0.045;
	NORMAL=normalize(NORMAL+mat3(VIEW_MATRIX)*vec3(-slope.x,0,-slope.y));
	float f=0.02037+0.97963*pow(1.0-max(dot(normalize(NORMAL),normalize(VIEW)),0.0),5.0);
	ALBEDO=mix(vec3(0.16,0.16,0.11),vec3(0.065,0.115,0.09),optical);
	ROUGHNESS=mix(0.12,0.22,amp);
	SPECULAR=0.5;
	ALPHA=cover*clamp(optical+f*(1.0-optical),0.0,0.94);
}
