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
		float sole=length(vec2(p.x*1.25,p.y*0.88));
		float tread=0.48+0.52*smoothstep(-0.2,0.2,sin(p.y*30.0+p.x*3.0));
		a=(1.0-smoothstep(0.70,0.95,sole))*tread*(1.0-age)*strength;
		ALBEDO=vec3(0.065,0.038,0.022);
	}
	ALPHA=a*0.65;
	if(ALPHA<0.008){discard;}
}
