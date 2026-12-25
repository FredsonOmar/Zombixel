shader_type sky;

uniform vec4 zenith : source_color = vec4(0.19,0.40,0.72,1.0);
uniform vec4 horizon : source_color = vec4(0.74,0.83,0.89,1.0);
uniform vec4 cloud_light : source_color = vec4(0.94,0.95,0.91,1.0);
uniform vec4 cloud_shadow : source_color = vec4(0.46,0.55,0.65,1.0);
uniform vec3 sun_direction = vec3(-0.435,0.788,-0.435);
uniform vec4 sunlight : source_color = vec4(1.0,0.94,0.82,1.0);
uniform float cloud_cover : hint_range(0.0,1.0) = 0.52;
uniform float sun_energy = 1.0;

float hash21(vec2 p) {
	vec3 q=fract(vec3(p.xyx)*0.1031);
	q+=dot(q,q.yzx+33.33);
	return fract((q.x+q.y)*q.z);
}
float noise2(vec2 p) {
	vec2 i=floor(p), f=fract(p);
	f=f*f*(3.0-2.0*f);
	return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);
}
float clouds(vec2 p) {
	float v=0.0, a=0.52;
	mat2 r=mat2(vec2(0.8,0.6),vec2(-0.6,0.8));
	for(int i=0;i<5;i++){
		v+=noise2(p)*a;
		p=r*p*2.03+vec2(13.7,7.2);
		a*=0.48;
	}
	return v;
}
void sky(){
	vec3 d=normalize(EYEDIR);
	float elevation=max(d.y,0.0);
	vec3 base=mix(horizon.rgb,zenith.rgb,pow(elevation,0.48));
	float sun_dot=max(dot(d,normalize(sun_direction)),0.0);
	base+=sunlight.rgb*pow(sun_dot,18.0)*0.12*sun_energy;
	base+=sunlight.rgb*pow(sun_dot,1300.0)*2.0*sun_energy;
	if(d.y>0.008){
		vec2 p=d.xz/(d.y+0.18)*2.9+vec2(17.1,9.2);
		float density=clouds(p);
		float threshold=mix(0.74,0.30,cloud_cover);
		float mask=smoothstep(threshold-0.035,threshold+0.12,density);
		float neighbor=clouds(p+normalize(sun_direction.xz+vec2(0.001))*0.22);
		float rim=clamp((density-neighbor)*4.5+0.48,0.0,1.0);
		vec3 cloud=mix(cloud_shadow.rgb,cloud_light.rgb,rim);
		cloud+=sunlight.rgb*pow(sun_dot,24.0)*0.16*sun_energy;
		base=mix(base,cloud,mask*smoothstep(0.008,0.18,d.y));
	}
	// Keep a coherent, hazy horizon in the reflected view as well.
	if(d.y<0.0){base=mix(horizon.rgb,vec3(0.09,0.11,0.10),smoothstep(0.0,0.45,-d.y));}
	COLOR=max(base,vec3(0.0));
}
