shader_type spatial;
render_mode blend_mix,cull_disabled,depth_draw_never,shadows_disabled,diffuse_burley;
uniform float age=0.0;
uniform float strength=1.0;
uniform vec2 heading=vec2(1.0,0.0);
uniform bool diagnostic=false;
varying float fade;
void vertex(){
	vec4 d=INSTANCE_CUSTOM;
	float t=age*1.35;
	float launch=0.05+d.a*0.10;
	float v=1.1+d.g*1.4;
	float h=v*(t-launch)-4.905*(t-launch)*(t-launch);
	float phase=max(t-launch,0.0);
	float angle=d.r*6.2831853;
	vec2 dir=vec2(cos(angle),sin(angle));
	vec2 travel=(dir*(0.5+d.b*1.2)+heading*0.28)*phase;
	float size=mix(0.012,0.032,d.b)*(0.55+0.45*strength);
	VERTEX*=vec3(size,size*(1.0+clamp(abs(v-9.81*phase)*0.25,0.0,1.0)),size);
	VERTEX+=vec3(travel.x,max(h,0.0),travel.y);
	fade=step(launch,t)*smoothstep(0.0,0.035,h)*(1.0-smoothstep(0.4,0.62,phase));
}
void fragment(){
	if(fade<0.025){discard;}
	ALBEDO=diagnostic?vec3(1.0,0.0,1.0):vec3(0.58,0.70,0.74);
	EMISSION=diagnostic?vec3(1.0,0.0,1.0):vec3(0.015,0.025,0.03);
	ROUGHNESS=0.15;
	SPECULAR=0.5;
	ALPHA=diagnostic?1.0:fade*0.68;
}
