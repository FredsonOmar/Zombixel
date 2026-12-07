shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
uniform sampler2D state_field : filter_nearest, repeat_disable;
uniform sampler2D drip_field : filter_nearest, repeat_disable;
uniform vec2 field_origin;
uniform vec2 field_extent;
uniform float clock=0.0;
uniform vec3 splash_light_color=vec3(1.0);
uniform vec3 splash_ambient=vec3(0.45);
uniform int diagnostic=0;
varying flat float opacity;
varying flat float impact;
varying flat float phase;
void vertex(){
	vec4 data=INSTANCE_CUSTOM;
	vec3 anchor=MODEL_MATRIX[3].xyz;
	vec2 uv=(anchor.xz-field_origin)/field_extent;
	vec4 s=textureLod(state_field,uv,0.0);
	vec4 d=textureLod(drip_field,uv,0.0);
	float ground=max(anchor.y,s.b+s.r);
	float height=max(d.g-ground,0.0);
	float period=mix(1.7,3.1,data.r);
	float fall_time=sqrt(2.0*height/9.81);
	float t=fract(clock/period+data.r)*period;
	float strength=smoothstep(data.g,data.g+0.12,d.r);
	impact=data.b;
	opacity=0.0;
	vec2 q=VERTEX.xy;
	vec3 offset=vec3(0.0);
	if(impact<0.5){
		float elapsed=t-(period-fall_time);
		float y=height-4.905*elapsed*elapsed;
		float length_m=mix(0.09,0.19,data.r);
		if(elapsed>=0.0&&t<period&&height>0.10){
			vec3 right=normalize(INV_VIEW_MATRIX[0].xyz);
			offset=right*q.x*mix(0.012,0.026,data.r)+vec3(0.0,clamp(y+q.y*length_m,0.0,height),0.0);
			opacity=strength*0.55*smoothstep(0.0,0.07,elapsed);
		}
	}else{
		phase=clamp(t/0.48,0.0,1.0);
		float radius=mix(0.018,0.16,phase);
		offset=vec3(q.x*radius*2.0,0.01,q.y*radius*2.0);
		opacity=strength*0.58*smoothstep(0.0,0.08,phase)*(1.0-phase)*smoothstep(0.001,0.015,s.r);
	}
	if(s.a>0.5){opacity=0.0;}
	VERTEX=vec3(0.0,ground-anchor.y,0.0)+offset;
}
void fragment(){
	if(opacity<0.002){discard;}
	vec2 q=UV*2.0-1.0;
	float shape=impact<0.5?exp(-q.x*q.x*3.0)*smoothstep(0.0,0.25,1.0-abs(q.y)):exp(-pow((length(q)-0.78)*10.0,2.0));
	if(diagnostic>0){
		if((diagnostic==1&&impact>0.5)||(diagnostic==2&&impact<0.5)||shape<0.35){discard;}
		ALBEDO=vec3(1,0,1); ALPHA=1.0;
	}else{
		vec3 light=splash_ambient*0.70+splash_light_color*0.28;
		float energy=max(max(light.r,light.g),light.b);
		ALBEDO=vec3(0.65,0.76,0.85)*mix(vec3(1.0),light/max(energy,0.001),0.55);
		ALPHA=shape*opacity*clamp(0.18+energy,0.18,1.0);
	}
}
