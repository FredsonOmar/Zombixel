shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform vec4 base_color:source_color=vec4(1.0);
uniform sampler2D albedo_map:source_color,filter_linear_mipmap,repeat_enable;
uniform vec3 uv_scale=vec3(0.2);
uniform vec3 uv_offset=vec3(0.0);
uniform float sharpness=1.0;
uniform float roughness_value=0.96;
uniform float specular_value=0.5;
uniform float ao_value=0.6;
uniform bool structural_guard=false;
uniform bool refined_contact=true;
uniform int wall_count=0;
uniform vec3 wall_min[48];
uniform vec3 wall_max[48];
uniform vec3 building_origin;
uniform vec3 envelope_min;
uniform vec3 envelope_max;
varying vec3 wp;
varying vec3 wn;
void vertex(){
	wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
	wn=normalize(MODEL_NORMAL_MATRIX*NORMAL);
}
void fragment(){
	vec3 n=normalize(wn);
	vec3 weights=pow(abs(n),vec3(sharpness));
	weights/=max(dot(weights,vec3(1.0)),0.00001);
	vec3 p=wp*uv_scale+uv_offset;
	p.y=-p.y;
	vec3 tex=texture(albedo_map,p.xy).rgb*weights.z+
		texture(albedo_map,p.xz).rgb*weights.y+
		texture(albedo_map,p.zy*vec2(-1.0,1.0)).rgb*weights.x;
	ALBEDO=base_color.rgb*tex;
	ROUGHNESS=roughness_value;
	SPECULAR=specular_value;
	AO=ao_value;
}

// Conservative ray-box intersection in building-local coordinates.
// An inset rejects hits near edges, leaving native soft penumbra untouched.
float blocked(vec3 origin, vec3 direction){
	float result=0.0;
	vec3 dir=sign(direction+vec3(0.0000001))*max(abs(direction),vec3(0.000001));
	vec3 inverse=1.0/dir;
	for(int i=0;i<wall_count;i++){
		vec3 a=(wall_min[i]-origin)*inverse;
		vec3 b=(wall_max[i]-origin)*inverse;
		vec3 near_t=min(a,b);
		vec3 far_t=max(a,b);
		float enter=max(max(near_t.x,near_t.y),near_t.z);
		float leave=min(min(far_t.x,far_t.y),far_t.z);
		float start=max(enter,0.03);
		if(leave>start && enter<2.5){
			vec3 midpoint=origin+direction*((start+leave)*0.5);
			vec3 edge=min(midpoint-wall_min[i],wall_max[i]-midpoint);
			float clearance=min(edge.x,min(edge.y,edge.z));
			float coverage=smoothstep(0.002,0.045,clearance);
			float contact=1.0-smoothstep(1.5,2.5,start);
			float lower=1.0-(refined_contact?smoothstep(1.14,1.22,midpoint.y):smoothstep(0.80,1.20,midpoint.y));
			result=max(result,coverage*contact*lower);
		}
	}
	return result;
}
void light(){
	float visibility=ATTENUATION;
	vec3 local=wp-building_origin;
	if(structural_guard && LIGHT_IS_DIRECTIONAL && all(greaterThan(local,envelope_min)) && all(lessThan(local,envelope_max))){
		vec3 d=normalize((INV_VIEW_MATRIX*vec4(LIGHT,0.0)).xyz);
		if(d.y>0.08){visibility*=1.0-blocked(local+vec3(0.0,0.035,0.0),d);}
	}
	float nl=max(dot(NORMAL,LIGHT),0.0);
	vec3 h=normalize(LIGHT+VIEW);
	float nv=max(dot(NORMAL,VIEW),0.0);
	float lh=max(dot(LIGHT,h),0.0);
	float f90=0.5+2.0*ROUGHNESS*lh*lh;
	float fl=pow(1.0-nl,5.0);
	float fv=pow(1.0-nv,5.0);
	float diffuse=nl*mix(1.0,f90,fl)*mix(1.0,f90,fv)/PI;
	DIFFUSE_LIGHT+=LIGHT_COLOR*visibility*diffuse;
	// Specular lobe for the rough dielectric floor only.
	float nh=max(dot(NORMAL,h),0.0);
	float alpha=max(ROUGHNESS*ROUGHNESS,0.002);
	float a2=alpha*alpha;
	float denom=nh*nh*(a2-1.0)+1.0;
	float distribution=a2/(PI*denom*denom);
	float v=0.5/max(nl*sqrt(nv*nv*(1.0-a2)+a2)+nv*sqrt(nl*nl*(1.0-a2)+a2),0.001);
	float f0=0.16*specular_value*specular_value;
	float fresnel=mix(f0,1.0,pow(1.0-lh,5.0));
	SPECULAR_LIGHT+=LIGHT_COLOR*visibility*nl*distribution*v*fresnel*SPECULAR_AMOUNT;
}
