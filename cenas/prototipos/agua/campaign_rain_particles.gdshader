shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
uniform sampler2D state_field : filter_linear, repeat_disable;
uniform vec2 field_origin;
uniform vec2 field_extent;
uniform float rain_mm_h=0.0;
uniform float clock=0.0;
uniform vec2 wind_m_s=vec2(0.0);
uniform int diagnostic=0;
varying flat float kind;
varying flat float opacity;
varying flat float age;

void vertex() {
	vec4 data=INSTANCE_CUSTOM;
	kind=data.b*2.0;
	vec3 anchor=MODEL_MATRIX[3].xyz;
	vec2 fuv=(anchor.xz-field_origin)/field_extent;
	vec4 s=textureLod(state_field,fuv,0.0);
	float rate=sqrt(clamp(rain_mm_h/180.0,0.0,1.0));
	float edge=min(min(fuv.x,1.0-fuv.x)*field_extent.x,min(fuv.y,1.0-fuv.y)*field_extent.y);
	float active=step(data.g,rate)*smoothstep(0.0,1.5,edge);
	active*=step(0.001,rain_mm_h);
	float period=kind>1.5?1.1:1.65;
	age=fract(clock/period+data.r);
	float ground=max(anchor.y,s.b+s.r);
	vec2 q=VERTEX.xy;
	vec3 offset=vec3(0.0);
	if(kind<0.5 || kind>1.5){
		float height=kind>1.5?max(data.a*12.0,0.8):8.0;
		float fall=height*(1.0-age);
		float streak=kind>1.5?0.23:mix(0.24,0.52,data.g);
		vec3 right=normalize(INV_VIEW_MATRIX[0].xyz);
		offset=right*q.x*(kind>1.5?0.030:0.017)+vec3(0.0,fall+q.y*streak,0.0);
		if(kind<0.5){
			// Drift toward the sampled impact point; tilt the streak along velocity.
			vec2 drift=wind_m_s*0.16;
			offset.xz-=drift*(fall+q.y*streak);
		}
		opacity=active*mix(0.18,0.40,data.g)*smoothstep(0.0,0.06,age)*(1.0-smoothstep(0.94,1.0,age));
	}else{
		float t=clamp(age/0.24,0.0,1.0);
		age=t;
		float radius=0.025+0.14*t;
		offset=vec3(q.x*radius*2.0,0.008,q.y*radius*2.0);
		opacity=active*0.36*(1.0-t)*smoothstep(0.0,0.14,t);
	}
	VERTEX=vec3(0.0,ground-anchor.y,0.0)+offset;
}
void fragment(){
	if(opacity<0.002){discard;}
	vec2 q=UV*2.0-1.0;
	float shape;
	vec3 tint=vec3(0.63,0.72,0.80);
	if(kind>0.5&&kind<1.5){
		float r=length(q);
		float band=(r-0.77)*13.0;
		float ring=exp(-band*band);
		float core=exp(-r*r*16.0)*(1.0-age);
		float directional=0.22+0.78*smoothstep(-0.35,0.7,dot(normalize(q+vec2(0.0001)),vec2(0.6,-0.8)));
		shape=max(ring*directional,core*0.8);
	}else{
		shape=exp(-q.x*q.x*2.5)*smoothstep(0.0,0.28,1.0-abs(q.y));
	}
	if(diagnostic>0){
		if(shape<0.35){discard;}
		ALBEDO=kind<0.5?vec3(1,0,1):(kind<1.5?vec3(0,1,1):vec3(1,1,0));
		ALPHA=1.0;
	}else{
		ALBEDO=tint;
		ALPHA=shape*opacity;
	}
}
