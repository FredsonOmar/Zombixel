shader_type spatial;
render_mode blend_mix,cull_disabled,depth_draw_never,shadows_disabled,diffuse_burley;
uniform float age=0.0;
uniform float strength=1.0;
uniform vec2 heading=vec2(1.0,0.0);
uniform bool diagnostic=false;
uniform bool adaptive_splash=false;
uniform bool guard_splash=false;
uniform float stop_times[18];
uniform float impact_speed=2.0;
uniform float impact_depth=0.1;
uniform vec2 current_m_s=vec2(0.0);
varying float fade;
void vertex(){
	vec4 d=INSTANCE_CUSTOM;
	float t=age*1.35;
	float launch=0.05+d.a*0.10;
	float v=1.1+d.g*1.4;

	float phase=max(t-launch,0.0);
	float angle=d.r*6.2831853;
	vec2 dir=vec2(cos(angle),sin(angle));
	vec2 travel=(dir*(0.5+d.b*1.2)+heading*0.28)*phase;
	float horizontal=0.5+d.b*1.2;
	float size=mix(0.012,0.032,d.b)*(0.55+0.45*strength);
	if(adaptive_splash){
		float speed=smoothstep(0.2,5.0,impact_speed);
		float wet=smoothstep(0.008,0.20,impact_depth);
		// Shallow films make short sprays; deep/fast impacts eject higher droplets.
		v=mix(0.42,2.8,sqrt(speed*wet))*(0.72+0.56*d.g);
		horizontal=mix(0.28,1.65,speed)*(0.65+0.7*d.b)*mix(0.55,1.0,wet);
		float forward=mix(0.08,0.65,speed);
		travel=(dir*horizontal+heading*forward+current_m_s*0.18)*phase;
		size*=mix(0.62,1.22,wet)*mix(0.8,1.1,speed);
	}
	float h=v*phase-4.905*phase*phase;
	VERTEX*=vec3(size,size*(1.0+clamp(abs(v-9.81*phase)*0.25,0.0,1.0)),size);
	VERTEX+=vec3(travel.x,max(h,0.0),travel.y);
	fade=step(launch,t)*smoothstep(0.0,adaptive_splash?0.012:0.035,h)*(1.0-smoothstep(0.4,0.62,phase));
	if(guard_splash){
		float stop=stop_times[clamp(INSTANCE_ID,0,17)];
		fade*=1.0-smoothstep(max(0.0,stop-0.045),max(0.0001,stop),phase);
	}
}
void fragment(){
	if(fade<0.025){discard;}
	ALBEDO=diagnostic?vec3(1.0,0.0,1.0):vec3(0.58,0.70,0.74);
	EMISSION=diagnostic?vec3(1.0,0.0,1.0):vec3(0.015,0.025,0.03);
	ROUGHNESS=0.15;
	SPECULAR=0.5;
	ALPHA=diagnostic?1.0:fade*0.68;
}
