shader_type spatial;
render_mode unshaded,blend_mix,cull_disabled,depth_draw_never,shadows_disabled;
uniform float age=0.0;
uniform float strength=1.0;
uniform bool splash=false;
varying vec2 p;
void vertex(){p=UV*2.0-1.0;}
void fragment(){
	float a=0.0;
	if(splash){
		float r=length(p);
		float band=(r-(0.18+age*0.72))*23.0;
		float breakup=0.25+0.75*smoothstep(-0.3,0.8,dot(normalize(p+vec2(0.001)),vec2(0.6,-0.8)));
		a=exp(-band*band)*(1.0-age)*strength*breakup*0.48;
		ALBEDO=vec3(0.48,0.59,0.63);
	}else{
		float toe=length((p-vec2(0.0,-0.34))*vec2(1.25,1.65));
		float heel=length((p-vec2(0.0,0.45))*vec2(1.65,2.15));
		float sole=max(1.0-smoothstep(0.67,0.94,toe),1.0-smoothstep(0.62,0.90,heel));
		float grooves=smoothstep(-0.22,0.25,sin(p.y*31.0-abs(p.x)*7.0));
		float split=smoothstep(0.04,0.13,abs(p.x));
		a=sole*(0.32+0.68*grooves*split)*(1.0-age)*strength;
		ALBEDO=vec3(0.065,0.038,0.022);
	}
	ALPHA=a*0.65;
	if(ALPHA<0.008){discard;}
}
