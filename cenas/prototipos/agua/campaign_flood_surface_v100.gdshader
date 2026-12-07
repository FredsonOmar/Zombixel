shader_type spatial;
render_mode blend_mix, cull_disabled, diffuse_burley;
uniform sampler2D state_field : filter_linear, repeat_disable;
uniform vec2 grid_size;
uniform sampler2D scene_color : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform bool screen_reflections = true;
uniform int optical_debug = 0; // 1 = validated reflection hits, 2 = refracted samples
uniform vec3 extinction = vec3(1.6, 0.83, 0.54); // m^-1, illustrative turbid freshwater
uniform vec3 scatter = vec3(0.075, 0.115, 0.085);
uniform float clock=0.0;
uniform float rain_mm_h=0.0;
uniform vec2 world_origin;
uniform bool rain_ripples=true;
uniform bool natural_weather=false;
uniform bool flow_enabled=false;
uniform int contact_count=0;
uniform vec4 contact_events[16]; // local x,z, age seconds, strength
uniform vec4 contact_motion[16]; // heading x,z, speed, local depth
uniform bool contact_waves=true;
uniform bool dynamic_step_wakes=true;
uniform bool step_foam=true;
uniform bool advected_step_foam=true;
uniform bool contact_flow_active=false;
uniform bool integrated_foam_transport=true;
uniform bool rounded_step_foam=true;
uniform bool contact_transport_active=false;
uniform vec4 contact_transport[16]; // integrated x,z, travelled distance, reserved
uniform vec4 contact_flow[16]; // captured horizontal current at impact
uniform bool reflected_waves=true;
uniform vec4 contact_walls[64];
uniform bool block_contact_waves=true;
uniform bool stabilized_optics=true;
uniform bool shore_detail=true;
uniform bool shallow_optics=true;
uniform bool refined_reflection=true;
uniform bool two_path_attenuation=true;
uniform bool shore_stabilization=true;
uniform bool rounded_shore=true;
uniform bool obstacle_wakes=true;
uniform bool directional_wakes=true;
uniform bool porous_foam=true;
uniform bool geometric_waves=true;
uniform bool irregular_waves=true;
uniform bool weather_driven_waves=true;
uniform bool gusty_waves=true;
uniform bool geometric_contacts=true;
uniform bool geometric_rain=true;
uniform bool organic_rain=true;
uniform bool adaptive_refraction=true;
uniform bool submerged_objects=true;
uniform bool coherent_object_refraction=true;
uniform bool soft_object_edges=true;
uniform bool natural_reflection=true;
uniform bool spectral_ripples=true;
uniform bool localized_wave_packets=true;
uniform bool stable_wave_packets=true;
uniform bool shadowed_glints=true;
uniform bool granular_glints=true;
uniform bool defined_glints=true;
uniform bool integrated_scattering=true;
varying float glint_resolved;
varying vec3 glint_normal;
varying vec3 glint_micro;
varying float glint_roughness;
varying float direct_glint_mask;
varying float direct_legacy_spec;
uniform bool geometric_reflections=true;
uniform vec2 wave_wind_filtered=vec2(0.0);
uniform vec2 wave_wind_m_s=vec2(0.0);
uniform bool reuse_optical_samples=false; // opt-in until representative benchmark
uniform float diffuse_incidence_cosine=0.82;
uniform bool sky_reflection_enabled=false;
uniform vec4 sky_top : source_color=vec4(0.26,0.43,0.62,1.0);
uniform vec4 sky_horizon : source_color=vec4(0.65,0.75,0.80,1.0);
uniform float sky_curve=0.18;
uniform float sky_energy=1.0;
uniform vec3 sky_sun_direction=vec3(0.0,1.0,0.0);
uniform vec4 sky_sun_color : source_color=vec4(1.0);
uniform float sky_sun_energy=0.0;
uniform vec3 sky_moon_direction=vec3(0.0,1.0,0.0);
uniform vec4 sky_moon_color : source_color=vec4(0.57,0.69,0.83,1.0);
uniform float sky_moon_energy=0.0;
uniform bool planar_enabled=false;
uniform float planar_strength=1.0;
uniform sampler2D planar_texture : filter_linear, repeat_disable;
uniform mat4 planar_vp;
uniform float planar_level=0.0;
uniform bool planar_enabled_secondary=false;
uniform float planar_strength_secondary=1.0;
uniform sampler2D planar_texture_secondary : filter_linear, repeat_disable;
uniform mat4 planar_vp_secondary;
uniform float planar_level_secondary=0.0;
uniform bool caustics_enabled=true;
uniform bool projected_caustics=true;
varying vec3 caustic_direct;
varying float caustic_debug_gain;
uniform float caustic_strength=0.16;
uniform int reflection_quality=0; // 0 adaptive, 1 high, 2 balanced, 3 low
uniform bool surface_detail=true;
uniform bool tracer_enabled=false;
uniform sampler2D tracer_field : filter_linear, repeat_disable;
uniform sampler2D soil_field : filter_linear, repeat_disable;
uniform bool soil_enabled=false;
uniform sampler2D flow_field : filter_linear, repeat_disable;
uniform sampler2D exposure_field : filter_nearest, repeat_disable;
varying vec2 field_uv;
varying vec2 pos;
varying float geometric_offset;
varying float contact_displacement;
varying float rain_displacement;
varying float reflected_displacement;
// Single scattering integral along a straight underwater viewing ray.
// A source at distance t from the surface is attenuated on both paths.
// The source color is the existing calibrated asymptotic scatter color.
vec3 volume_integral(vec3 extinction_rate,float path,float view_cos,float light_cos){
	vec3 total_rate=extinction_rate*(1.0+view_cos/max(light_cos,0.15));
	return extinction_rate/max(total_rate,vec3(0.00001))*(1.0-exp(-total_rate*path));
}
float hash21(vec2 p){vec3 q=fract(vec3(p.xyx)*0.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
// Small irregular cellular films with softened interiors. The high frequencies
// fade to their mean before becoming subpixel, avoiding sparkling at distance.
float foam_cells(vec2 p,float footprint){
	float a=noise2(p*18.0);
	float b=noise2(p*41.0+vec2(11.7,5.3));
	float rim=1.0-smoothstep(0.035,0.19,abs(a-0.5));
	float pores=smoothstep(0.28,0.72,b);
	float fine=mix(0.55,pores,1.0-smoothstep(0.008,0.025,footprint));
	return mix(0.50,rim*mix(0.40,1.0,fine),1.0-smoothstep(0.015,0.055,footprint));
}
// Resolved, mid-scale optical slopes. Fixed wave vectors avoid phase jumps
// when wind direction changes; only the component energy is redistributed.
vec2 spectral_slope(vec2 p,float footprint,float energy,vec2 wind){
	vec2 d1=vec2(0.94,0.341174);
	vec2 d2=vec2(-0.42,0.907524);
	vec2 d3=vec2(0.28,-0.96);
	vec2 wd=wind/max(length(wind),0.001);
	float w=smoothstep(0.3,7.0,length(wind));
	vec3 weights=mix(vec3(1.0),vec3(0.85)+vec3(max(dot(d1,wd),0.0),max(dot(d2,wd),0.0),max(dot(d3,wd),0.0))*0.75,w);
	weights/=weights.x+weights.y+weights.z;
	vec2 k1=d1*7.8539816;
	vec2 k2=d2*11.423973;
	vec2 k3=d3*16.534698;
	vec2 m1=vec2(-1.4,0.85),m2=vec2(2.8,1.7),m3=vec2(-2.1,2.4);
	float t1=dot(p,m1)+clock*0.43;
	float t2=dot(p,m2)-clock*0.71;
	float t3=dot(p,m3)+clock*0.31;
	float p1=dot(k1,p)-clock*8.78+1.6*sin(t1)+0.8*sin(t2);
	float p2=dot(k2,p)-clock*10.59+1.3*sin(t3)-0.9*sin(t1)+1.7;
	float p3=dot(k3,p)-clock*12.74+1.1*sin(t2)+0.7*sin(t3)+0.8;
	vec2 v1=(k1+1.6*cos(t1)*m1+0.8*cos(t2)*m2)/7.8539816*cos(p1);
	vec2 v2=(k2+1.3*cos(t3)*m3-0.9*cos(t1)*m1)/11.423973*cos(p2);
	vec2 v3=(k3+1.1*cos(t2)*m2+0.7*cos(t3)*m3)/16.534698*cos(p3);
	// Independent broad packets break long, uninterrupted crests.
	vec3 envelope=vec3(0.62)+0.38*sin(vec3(dot(p,vec2(1.1,0.73))-clock*0.57,dot(p,vec2(-0.8,1.6))+clock*0.39,dot(p,vec2(1.7,-0.6))-clock*0.31));
	float a1=1.0-smoothstep(0.065,0.17,footprint);
	float a2=1.0-smoothstep(0.045,0.115,footprint);
	float a3=1.0-smoothstep(0.030,0.078,footprint);
	return (v1*weights.x*a1*envelope.x+v2*weights.y*a2*envelope.y+v3*weights.z*a3*envelope.z)*mix(0.055,0.22,energy);
}
// Locally oriented packets blended with a C2 partition of unity. Each
// lattice node owns a fixed phase and direction in world coordinates.
vec2 packet_slope(vec2 p,float footprint,float energy,vec2 wind){
	float cell_size=1.65;
	vec2 lattice=p/cell_size;
	vec2 cell=floor(lattice);
	vec2 f=fract(lattice);
	vec2 u=f*f*f*(f*(f*6.0-15.0)+10.0);
	vec2 du=30.0*f*f*(f-1.0)*(f-1.0)/cell_size;
	vec2 wd=wind/max(length(wind),0.001);
	float wind_mix=smoothstep(0.3,7.0,length(wind));
	vec2 sum=vec2(0.0);
	float norm_sq=0.0;
	for(int j=0;j<2;j++){
		for(int i=0;i<2;i++){
			vec2 corner=vec2(float(i),float(j));
			vec2 id=cell+corner;
			float seed=hash21(id+vec2(17.3,41.9));
			float angle=6.2831853*seed;
			vec2 d=vec2(cos(angle),sin(angle));
			vec2 d2=vec2(-d.y,d.x);
			if(stable_wave_packets){
				float turn=mix(0.28,0.80,hash21(id+vec2(5.3,37.1)));
				turn*=hash21(id+vec2(23.4,7.9))<0.5?-1.0:1.0;
				d2=d*cos(turn)+d2*sin(turn);
			}
			float wavelength=mix(0.48,0.90,hash21(id+vec2(9.7,3.2)));
			if(stable_wave_packets){wavelength*=1.15;}
			float k=6.2831853/wavelength;
			float k2=k*(stable_wave_packets?1.38:1.67);
			vec2 q=p-id*cell_size;
			float ph=dot(q,d)*k-clock*sqrt(9.81*k)+6.2831853*hash21(id+vec2(2.5,13.6));
			float ph2=dot(q,d2)*k2-clock*sqrt(9.81*k2)+angle;
			vec2 phase_gradient=d;
			if(stable_wave_packets){
				// Gentle curvature of the principal front; analytic gradient.
				vec2 transverse=vec2(-d.y,d.x);
				float bend=dot(q,transverse);
				float curvature=0.65*(seed-0.5);
				ph+=curvature*k*bend*bend;
				phase_gradient+=2.0*curvature*bend*transverse;
			}
			float aa=1.0-smoothstep(wavelength*0.08,wavelength*0.22,footprint);
			float aa2=1.0-smoothstep(wavelength*0.048,wavelength*0.13,footprint);
			float secondary=0.52;
			if(stable_wave_packets){
				// Gaussian approximation to pixel and 1/30 s exposure integration.
				// A bounded continuous filter, not history-dependent temporal AA.
				float sigma=footprint*0.65;
				float shutter=1.0/30.0;
				aa*=exp(-0.5*k*k*sigma*sigma*dot(phase_gradient,phase_gradient)-9.81*k*shutter*shutter/24.0);
				aa2*=exp(-0.5*k2*k2*sigma*sigma-9.81*k2*shutter*shutter/24.0);
				secondary=0.27;
			}
			vec2 weights=mix(1.0-u,u,corner);
			float weight=weights.x*weights.y;
			vec2 dw=du*(corner*2.0-1.0)*weights.yx;
			float direction_weight=mix(1.0,0.65+0.55*max(dot(d,wd),0.0),wind_mix);
			float h=direction_weight*(aa*sin(ph)/k+secondary*aa2*sin(ph2)/k2);
			vec2 gradient=direction_weight*(aa*phase_gradient*cos(ph)+secondary*aa2*d2*cos(ph2));
			sum+=weight*gradient+dw*h;
			norm_sq+=weight*weight;
		}
	}
	// Bounded slope only; no additional displacement of the water mesh.
	return clamp(sum*mix(0.025,0.115,energy)/sqrt(max(norm_sq,0.25)),vec2(-0.19),vec2(0.19));
}
float waves(vec2 p){return noise2(p*3.2+vec2(0.24,-0.67)*clock)*0.6+noise2(p*6.9+vec2(-0.33,-0.18)*clock)*0.4;}
// Staggered random impacts in world space. Analytic radial slope, bounded lifespan.
vec2 impact_slope(vec2 p,float t,float rate,float footprint){
	vec2 scaled=p*3.0;
	vec2 cell=floor(scaled);
	vec2 sum=vec2(0.0);
	float intensity=smoothstep(0.0,100.0,rate);
	for(int y=-1;y<=1;y++){
		for(int x=-1;x<=1;x++){
			vec2 id=cell+vec2(float(x),float(y));
			float phase=hash21(id+vec2(29.7,15.1));
			float cycle=floor(t*1.7+phase);
			float age=fract(t*1.7+phase)/1.7;
			vec2 seed=id+vec2(cycle*17.31,cycle*9.71);
			if(hash21(seed+vec2(21.7,7.9))>intensity){continue;}
			vec2 center=(id+vec2(hash21(seed),hash21(seed+vec2(8.3,61.7))))/3.0;
			vec2 d=p-center;
			float r=length(d);
			float ring=r-age*0.48;
			float envelope=exp(-ring*ring/0.0012)*sin(3.14159*clamp(age/0.588,0.0,1.0));
			sum+=d/max(r,0.001)*cos(ring*95.0)*envelope*0.065;
		}
	}
	return clamp(sum,vec2(-0.13),vec2(0.13))*(1.0-smoothstep(0.014,0.065,footprint));
}
// Walk the hydraulic grid along the line of sight of the disturbance.
// Conservative corner handling: no diagonal leakage through touching solids.
bool wave_path_clear(vec2 from,vec2 to){
	vec2 a=from*2.0;
	vec2 b=to*2.0;
	ivec2 cell=ivec2(floor(a));
	ivec2 end_cell=ivec2(floor(b));
	vec2 d=b-a;
	ivec2 step_dir=ivec2(sign(d));
	vec2 inv=1.0/max(abs(d),vec2(0.000001));
	vec2 next=(vec2(cell)+step(vec2(0.0),d)-a)*vec2(step_dir)*inv;
	next=mix(vec2(1e8),next,greaterThan(abs(d),vec2(0.000001)));
	for(int k=0;k<12;k++){
		if(any(lessThan(cell,ivec2(0)))||any(greaterThanEqual(cell,ivec2(grid_size)))){return false;}
		vec4 state=texelFetch(state_field,cell,0);
		if(state.a>0.5||state.r<0.002){return false;}
		if(all(equal(cell,end_cell))){return true;}
		if(abs(next.x-next.y)<0.00001){
			ivec2 cx=cell+ivec2(step_dir.x,0);
			ivec2 cy=cell+ivec2(0,step_dir.y);
			if(any(lessThan(cx,ivec2(0)))||any(greaterThanEqual(cx,ivec2(grid_size)))||any(lessThan(cy,ivec2(0)))||any(greaterThanEqual(cy,ivec2(grid_size)))){return false;}
			vec4 sx=texelFetch(state_field,cx,0);
			vec4 sy=texelFetch(state_field,cy,0);
			if(sx.a>0.5||sy.a>0.5||sx.r<0.002||sy.r<0.002){return false;}
			cell+=step_dir;
			next+=inv;
		}else if(next.x<next.y){
			cell.x+=step_dir.x;
			next.x+=inv.x;
		}else{
			cell.y+=step_dir.y;
			next.y+=inv.y;
		}
	}
	return false;
}
// Single specular bounce using an image source and a finite wall segment.
// Both legs must remain in wet, unblocked cells; no leakage through walls.
vec2 reflected_slope(vec2 p,float depth,float footprint){
	vec2 result=vec2(0.0);
	for(int i=0;i<16;i++){
		if(i>=contact_count){break;}
		vec4 event=contact_events[i];
		vec4 motion=contact_motion[i];
		if(event.z>=1.35||length(p-event.xy)>1.8){continue;}
		float c=sqrt(9.81*clamp(motion.w,0.008,0.16));
		for(int j=0;j<4;j++){
			vec4 wall=contact_walls[i*4+j];
			vec2 segment=wall.zw-wall.xy;
			float span=length(segment);
			if(span<0.01){continue;}
			vec2 tangent=segment/span;
			vec2 n=vec2(tangent.y,-tangent.x);
			float a=dot(event.xy-wall.xy,n);
			float b=dot(p-wall.xy,n);
			if(a<=0.001||b<=0.001){continue;}
			vec2 mirror=event.xy-2.0*a*n;
			vec2 d=p-mirror;
			float r=length(d);
			float ring=r-c*event.z;
			if(r>1.8||abs(ring)>0.32){continue;}
			vec2 hit=mix(mirror,p,a/(a+b));
			float along=dot(hit-wall.xy,tangent);
			if(along<0.0||along>span){continue;}
			vec2 wet_hit=hit+n*0.003;
			// Ensure the candidate face is still solid, and the two wet paths are clear.
			ivec2 solid_cell=ivec2(floor((hit-n*0.003)*2.0));
			if(any(lessThan(solid_cell,ivec2(0)))||any(greaterThanEqual(solid_cell,ivec2(grid_size)))){continue;}
			if(texelFetch(state_field,solid_cell,0).a<0.5){continue;}
			if(!wave_path_clear(event.xy,wet_hit)||!wave_path_clear(wet_hit,p)){continue;}
			float decay=exp(-event.z*2.8)*smoothstep(0.0,0.065,event.z);
			result+=d/max(r,0.001)*sin(ring*33.0)*exp(-ring*ring/0.025)*decay*event.w*0.105;
			// Each surface point has at most one bounce per source.
			break;
		}
	}
	return clamp(result,vec2(-0.13),vec2(0.13))*smoothstep(0.003,0.02,depth)*(1.0-smoothstep(0.025,0.14,footprint));
}
vec3 step_trail(vec2 p,float depth,float footprint){
	vec2 slopes=vec2(0.0);
	float signal=0.0;
	for(int i=0;i<16;i++){
		if(i>=contact_count){break;}
		vec4 e=contact_events[i];
		vec4 m=contact_motion[i];
		if(e.z>=1.35||m.z<0.2||length(p-e.xy)>1.8){continue;}
		vec2 delta=p-e.xy;
		float speed=smoothstep(0.2,4.5,m.z);
		float wet=smoothstep(0.008,0.25,m.w);
		float back=-dot(delta,m.xy);
		vec2 transverse=vec2(-m.y,m.x);
		float side=dot(delta,transverse);
		float extent=mix(0.38,1.35,speed)*smoothstep(0.0,0.25,e.z);
		if(back<=0.0||back>=extent){continue;}
		if(block_contact_waves&&!wave_path_clear(e.xy,p)){continue;}
		float width=mix(0.09,0.22,wet)+back*mix(0.18,0.34,speed);
		float edge=abs(side)-width;
		float sigma=0.06+0.05*e.z;
		float life=smoothstep(0.0,0.10,e.z)*(1.0-smoothstep(0.65,1.35,e.z))*exp(-1.4*e.z);
		float mask=smoothstep(0.0,0.10,back)*(1.0-smoothstep(extent*0.65,extent,back));
		float amp=mask*life*e.w*mix(0.2,1.0,speed)*mix(0.25,1.0,wet);
		float band=exp(-edge*edge/(sigma*sigma));
		slopes+=transverse*sign(side)*sin(edge*24.0)*band*amp*0.14;
		signal+=band*amp;
	}
	float fade=smoothstep(0.008,0.06,depth)*(1.0-smoothstep(0.035,0.16,footprint));
	return vec3(clamp(slopes,vec2(-0.16),vec2(0.16))*fade,clamp(signal,0.0,1.0)*fade);
}
// Approximate transport by the current captured at each impact. Retain
// the mechanical wave origin. Guard both the initial footprint and its
// swept displacement, conservatively rejecting paths through solid/dry cells.
vec3 transported_step_foam(vec2 p,float depth,float footprint){
	float signal=0.0;
	vec2 weighted_drift=vec2(0.0);
	for(int i=0;i<16;i++){
		if(i>=contact_count){break;}
		vec4 e=contact_events[i];
		vec4 m=contact_motion[i];
		if(e.z>=1.35||m.z<0.2||length(p-e.xy)>2.55){continue;}
		vec2 v=contact_flow[i].xy;
		vec2 drift=v*e.z*0.80;
		drift*=min(1.0,0.75/max(length(drift),0.0001));
		float travelled=length(v)*e.z*0.8;
		if(integrated_foam_transport){drift=contact_transport[i].xy;travelled=contact_transport[i].z;}
		if(!advected_step_foam){drift=vec2(0.0);travelled=0.0;}
		vec2 base=p-drift;
		vec2 delta=base-e.xy;
		float speed=smoothstep(0.2,4.5,m.z);
		float wet=smoothstep(0.008,0.25,m.w);
		float back=-dot(delta,m.xy);
		vec2 transverse=vec2(-m.y,m.x);
		float extent=mix(0.38,1.35,speed)*smoothstep(0.0,0.25,e.z);
		if(back<=0.0||back>=extent||length(delta)>1.8){continue;}
		float width=mix(0.09,0.22,wet)+back*mix(0.18,0.34,speed);
		float edge=abs(dot(delta,transverse))-width;
		float sigma=0.06+0.05*e.z;
		float spread=1.0+0.65*min(length(v),1.5)*e.z;
		if(integrated_foam_transport){
			spread=1.0+0.8125*travelled;
			// Gentle irregular widening follows the local packet, not the camera.
			float warp=(noise2((base+world_origin)*4.2)-0.5)*min(0.09,travelled*0.12);
			edge+=warp;
		}
		if(!advected_step_foam){spread=1.0;}
		float band=exp(-edge*edge/(sigma*sigma*spread*spread))/spread;
		if(rounded_step_foam){
			// Aerated patches behind the foot instead of two continuous white rails.
			// Two soft lobes overlap near the centre; orientation is event-stable.
			float seed=hash21(e.xy+world_origin);
			float side=dot(delta,transverse);
			float t=back/max(extent,0.001);
			float centre=(seed-0.5)*width*0.65+sin(t*4.2+seed*6.283185)*width*0.22;
			float sx=max(0.07,width*0.56)*spread;
			vec2 core_q=vec2((side-centre)/sx,(t-0.40)/0.29);
			vec2 lobe_q=vec2((side+centre*0.7-width*0.35)/max(sx*0.75,0.04),(t-0.67)/0.21);
			float core=exp(-dot(core_q,core_q));
			float lobe=exp(-dot(lobe_q,lobe_q));
			float packet=(0.72*core+0.46*lobe)/spread;
			band=mix(band,packet,0.76);
		}
		if(band<0.001){continue;}
		if(block_contact_waves){
			if(!wave_path_clear(e.xy,p)){continue;}
			if(dot(drift,drift)>0.000001&&(!wave_path_clear(e.xy,base)||!wave_path_clear(base,p))){continue;}
		}
		float life=smoothstep(0.0,0.10,e.z)*(1.0-smoothstep(0.65,1.35,e.z))*exp(-1.4*e.z);
		float mask=smoothstep(0.0,0.10,back)*(1.0-smoothstep(extent*0.65,extent,back));
		float amount=band*mask*life*e.w*mix(0.2,1.0,speed)*mix(0.25,1.0,wet);
		signal+=amount;
		weighted_drift+=drift*amount;
	}
	float fade=smoothstep(0.008,0.06,depth)*(1.0-smoothstep(0.035,0.16,footprint));
	return vec3(weighted_drift/max(signal,0.000001),clamp(signal,0.0,1.0)*fade);
}
vec2 step_slope(vec2 p,float depth,float footprint){
	vec2 result=vec2(0.0);
	for(int i=0;i<16;i++){
		if(i>=contact_count){break;}
		vec4 event=contact_events[i];
		vec4 motion=contact_motion[i];
		float age=event.z;
		vec2 d=p-event.xy;
		float r=length(d);
		if(r>1.8||age>=1.35){continue;}
		if(block_contact_waves&&!wave_path_clear(event.xy,p)){continue;}
		float c=sqrt(9.81*clamp(motion.w,0.008,0.16));
		float ring=r-c*age;
		float decay=exp(-age*2.8)*smoothstep(0.0,0.065,age);
		float band=exp(-ring*ring/0.025);
		float skew=0.72+0.28*dot(d/max(r,0.001),motion.xy);
		result+=d/max(r,0.001)*sin(ring*33.0)*band*decay*event.w*skew*0.19;
		// A short V-shaped wake behind the moving contact, not a painted stripe.
		float behind=-dot(d,motion.xy);
		float side=dot(d,vec2(-motion.y,motion.x));
		float wake=abs(side)-behind*0.42;
		float wake_mask=smoothstep(0.02,0.15,behind)*(1.0-smoothstep(0.45,1.15,behind))*exp(-wake*wake/0.018);
		result+=vec2(-motion.y,motion.x)*sign(side)*sin(wake*35.0)*wake_mask*decay*event.w*min(motion.z/3.0,1.0)*0.075;
	}
	return clamp(result,vec2(-0.20),vec2(0.20))*smoothstep(0.003,0.02,depth)*(1.0-smoothstep(0.025,0.14,footprint));
}
float head(vec2 uv,float fallback){
	vec4 s=textureLod(state_field,uv,0.0);
	ivec2 c=clamp(ivec2(uv*grid_size),ivec2(0),ivec2(grid_size)-1);
	return texelFetch(state_field,c,0).a<0.5?s.b+s.r:fallback;
}
// Broad wave packet resolved by the 25 cm tessellation. Fine ripples remain
// in step_slope. A bounded direct pulse, with the same wet path guard.
vec3 contact_height(vec2 p){
	float h=0.0;
	vec2 g=vec2(0.0);
	for(int i=0;i<16;i++){
		if(i>=contact_count){break;}
		vec4 event=contact_events[i];
		vec4 motion=contact_motion[i];
		vec2 delta=p-event.xy;
		float r=length(delta);
		float age=event.z;
		if(r>1.8||age<=0.0||age>=1.35){continue;}
		float radius=sqrt(9.81*clamp(motion.w,0.008,0.16))*age;
		float q=r-radius;
		if(abs(q)>0.65){continue;}
		if(block_contact_waves&&!wave_path_clear(event.xy,p)){continue;}
		float fade=smoothstep(0.0,0.12,age)*(1.0-smoothstep(1.0,1.35,age))*exp(-age*1.8);
		float edge=1.0-smoothstep(0.45,0.65,abs(q));
		float envelope=exp(-q*q/0.12)*edge;
		float amp=0.026*clamp(event.w,0.0,1.0)*fade;
		float phase=q*7.8539816;
		h+=amp*cos(phase)*envelope;
		g+=delta/max(r,0.001)*amp*envelope*(-7.8539816*sin(phase)-q/0.06*cos(phase));
	}
	return vec3(clamp(h,-0.022,0.022),clamp(g,vec2(-0.18),vec2(0.18)));
}
// Single-bounce broad geometric wave, using finite exposed solid faces.
vec3 reflected_height(vec2 p){
	float h=0.0;
	vec2 g=vec2(0.0);
	for(int i=0;i<16;i++){
		if(i>=contact_count){break;}
		vec4 event=contact_events[i];
		float age=event.z;
		if(age<=0.0||age>=1.35||length(p-event.xy)>1.8){continue;}
		float radius=sqrt(9.81*clamp(contact_motion[i].w,0.008,0.16))*age;
		for(int j=0;j<4;j++){
			vec4 wall=contact_walls[i*4+j];
			vec2 segment=wall.zw-wall.xy;
			float span=length(segment);
			if(span<0.01){continue;}
			vec2 tangent=segment/span;
			vec2 n=vec2(tangent.y,-tangent.x);
			float a=dot(event.xy-wall.xy,n);
			float b=dot(p-wall.xy,n);
			if(a<=0.001||b<=0.001){continue;}
			vec2 mirror=event.xy-2.0*a*n;
			vec2 delta=p-mirror;
			float r=length(delta);
			float q=r-radius;
			if(r>1.8||abs(q)>0.65){continue;}
			vec2 hit=mix(mirror,p,a/(a+b));
			float along=dot(hit-wall.xy,tangent);
			if(along<0.0||along>span){continue;}
			ivec2 cell=ivec2(floor((hit-n*0.003)*2.0));
			if(any(lessThan(cell,ivec2(0)))||any(greaterThanEqual(cell,ivec2(grid_size)))){continue;}
			if(texelFetch(state_field,cell,0).a<0.5){continue;}
			vec2 wet_hit=hit+n*0.003;
			if(!wave_path_clear(event.xy,wet_hit)||!wave_path_clear(wet_hit,p)){continue;}
			// A rigid wall returns a crest with the same sign, but a reduced
			// amplitude. A single bounce per event avoids duplicate faces.
			float fade=smoothstep(0.0,0.12,age)*(1.0-smoothstep(1.0,1.35,age))*exp(-age*1.8);
			float edge=1.0-smoothstep(0.45,0.65,abs(q));
			float envelope=exp(-q*q/0.12)*edge;
			float amp=0.026*0.55*clamp(event.w,0.0,1.0)*fade;
			float phase=q*7.8539816;
			h+=amp*cos(phase)*envelope;
			g+=delta/max(r,0.001)*amp*envelope*(-7.8539816*sin(phase)-q/0.06*cos(phase));
			break;
		}
	}
	return vec3(clamp(h,-0.012,0.012),clamp(g,vec2(-0.10),vec2(0.10)));
}
// Broad collective impact packets, not individual millimetric raindrop waves.
// One jittered source per square metre, with overlapping, independently phased
// pulses. The shortest wavelength is 0.8 m (3.2 coarse mesh intervals).
vec3 rain_height(vec2 p){
	vec2 tile=floor(p);
	float h=0.0;
	vec2 g=vec2(0.0);
	float intensity=smoothstep(2.0,150.0,rain_mm_h);
	for(int z=-1;z<=1;z++){
		for(int x=-1;x<=1;x++){
			vec2 cell=tile+vec2(float(x),float(z));
			float seed=hash21(cell+world_origin+vec2(19.3,6.7));
			float t=clock*(0.85+seed*0.35)+seed*13.0;
			float cycle=floor(t);
			float age=fract(t);
			vec2 jitter=vec2(hash21(cell+vec2(cycle,17.3)),hash21(cell+vec2(31.7,cycle)));
			vec2 source=cell+mix(vec2(0.20),vec2(0.80),jitter);
			if(organic_rain){source=cell+mix(vec2(0.08),vec2(0.92),jitter);}
			vec2 delta=p-source;
			float r=length(delta);
			if(r>0.76){continue;}
			vec2 uv=source/(grid_size*0.5);
			if(any(lessThan(uv,vec2(0.0)))||any(greaterThanEqual(uv,vec2(1.0)))){continue;}
			if(textureLod(exposure_field,uv,0.0).r<0.5||!wave_path_clear(source,p)){continue;}
			float q=r-age*(organic_rain?mix(0.46,0.64,seed):0.58);
			float window=smoothstep(0.0,0.15,age)*(1.0-smoothstep(0.62,1.0,age));
			float edge=1.0-smoothstep(0.56,0.76,r);
			float env=exp(-q*q/0.045);
			float amp=0.005*intensity*window*edge*env;
			float k=organic_rain?mix(6.0,7.8539816,seed):7.8539816;
			float phase=q*k;
			// Remove the DC component of the Gaussian-windowed cosine on an
			// infinite line. Finite radial support and shore masks are approximate.
			float shape=cos(phase)-(organic_rain?exp(-k*k*0.045/4.0):0.0);
			h+=amp*shape;
			g+=delta/max(r,0.001)*amp*(-k*sin(phase)-q/0.0225*shape);
			if(organic_rain){
				float u=clamp((r-0.56)/0.20,0.0,1.0);
				float edge_derivative=-6.0*u*(1.0-u)/0.20;
				g+=delta/max(r,0.001)*0.005*intensity*window*env*shape*edge_derivative;
			}
		}
	}
	return vec3(clamp(h,-0.008,0.008),clamp(g,vec2(-0.10),vec2(0.10)));
}
void vertex(){
	field_uv=UV;
	pos=VERTEX.xz;
	vec4 s=textureLod(state_field,field_uv,0.0);
	float center=s.b+s.r;
	vec2 e=1.0/grid_size;
	// A subcell shoreline: displace only the thin optical edge, not deep water.
	if(shore_detail){
		float edge=1.0-smoothstep(0.005,0.075,s.r);
		float relief=(noise2((pos+world_origin)*3.8)-0.5)*0.020;
		center-=edge*max(relief,0.0)*(shallow_optics?0.45:1.0);
	}
	float dx=head(field_uv+vec2(e.x,0),center)-head(field_uv-vec2(e.x,0),center);
	float dz=head(field_uv+vec2(0,e.y),center)-head(field_uv-vec2(0,e.y),center);
	VERTEX.y=center+0.004+(waves(pos)-0.5)*0.003*smoothstep(0.008,0.06,s.r);
	geometric_offset=0.0;
	vec2 wave_gradient=vec2(0.0);
	if(geometric_waves&&s.r>0.08){
		// Wavelengths resolved by the existing 0.25 m mesh spacing.
		// Suppress displacements at banks, solids and thin films.
		vec4 a=textureLod(state_field,field_uv+vec2(e.x,0.0),0.0);
		vec4 b=textureLod(state_field,field_uv-vec2(e.x,0.0),0.0);
		vec4 c=textureLod(state_field,field_uv+vec2(0.0,e.y),0.0);
		vec4 d=textureLod(state_field,field_uv-vec2(0.0,e.y),0.0);
		float minimum_depth=min(min(a.r,b.r),min(c.r,d.r));
		float obstacle=max(s.a,max(max(a.a,b.a),max(c.a,d.a)));
		float envelope=smoothstep(0.08,0.22,s.r)*smoothstep(0.04,0.13,minimum_depth)*(1.0-smoothstep(0.0,0.35,obstacle));
		vec2 local_flow=flow_enabled?textureLod(flow_field,field_uv,0.0).rg:vec2(0.0);
		float speed=length(local_flow);
		float amplitude=envelope*mix(0.45,1.0,max(smoothstep(0.02,0.5,speed),smoothstep(0.0,80.0,rain_mm_h)));
		vec2 k1=vec2(0.8,0.6)*3.14159265;
		vec2 k2=vec2(-0.6,0.8)*4.1887902;
		float phase1=dot(k1,pos)-clock*2.8;
		float phase2=dot(k2,pos)-clock*3.7+1.7;
		geometric_offset=amplitude*(0.012*sin(phase1)+0.006*sin(phase2));
		wave_gradient=amplitude*(0.012*cos(phase1)*k1+0.006*cos(phase2)*k2);
		if(irregular_waves){
			// Bounded analytic wave packets in shared window coordinates. Incommensurate
			// directions and wavelengths avoid a single repeating crosshatch.
			vec2 k3=vec2(0.28,-0.96)*2.61799388;
			vec2 k4=vec2(-0.94,-0.341174)*4.83321947;
			vec2 modulation_k=vec2(0.29,0.41);
			float modulation_phase=dot(modulation_k,pos)-clock*0.37;
			float modulation=0.76+0.24*sin(modulation_phase);
			vec2 modulation_gradient=0.24*cos(modulation_phase)*modulation_k;
			vec2 phase_k=vec2(-0.43,0.31);
			float phase_shift=dot(phase_k,pos)+clock*0.21;
			float warp=0.8*sin(phase_shift);
			vec2 warp_gradient=0.8*cos(phase_shift)*phase_k;
			float p1=phase1+warp;
			float p2=phase2-warp*0.6;
			float p3=dot(k3,pos)-clock*2.34+2.1;
			float p4=dot(k4,pos)-clock*4.19+0.4;
			vec4 weights=vec4(0.008,0.004,0.004,0.002);
			if(weather_driven_waves){
				// Blend fixed travelling modes, never rotate their phase coordinates.
				// This avoids a phase reset on wind changes or chunk residency changes.
				vec2 wind=gusty_waves?wave_wind_filtered:wave_wind_m_s;
				float wind_speed=length(wind);
				// Slowly travelling gust envelopes, shared by all patches.
				// Only weights change, so no abrupt phase reset.
				float gust=1.0;
				if(gusty_waves){
					vec2 breeze=wind/max(wind_speed,0.0001);
					vec2 crosswind=vec2(-breeze.y,breeze.x);
					gust=0.78+0.14*sin(dot(pos,breeze)*0.38-clock*0.72)
						+0.08*sin(dot(pos,crosswind)*0.49-clock*0.31+1.3);
				}
				float wind_drive=smoothstep(0.0,10.0,wind_speed)*gust;
				float flow_drive=smoothstep(0.0,0.45,speed);
				vec2 forcing=wind/max(wind_speed,0.0001)*wind_drive
					+local_flow/max(speed,0.0001)*flow_drive*0.8;
				float strength=clamp(length(forcing),0.0,1.0);
				vec2 direction=forcing/max(length(forcing),0.0001);
				vec4 alignment=max(vec4(dot(normalize(k1),direction),dot(normalize(k2),direction),
					dot(normalize(k3),direction),dot(normalize(k4),direction)),vec4(0.0));
				vec4 target=vec4(0.08)+alignment*alignment*alignment;
				target*=0.018/dot(target,vec4(1.0));
				weights=mix(weights,target,strength*(gusty_waves?0.78:1.0));
				amplitude=max(amplitude,envelope*mix(0.45,1.0,wind_drive));
			}
			float h=weights.x*sin(p1)+weights.y*sin(p2)+weights.z*sin(p3)+weights.w*sin(p4);
			vec2 g=weights.x*cos(p1)*(k1+warp_gradient)+weights.y*cos(p2)*(k2-0.6*warp_gradient)+weights.z*cos(p3)*k3+weights.w*cos(p4)*k4;
			geometric_offset=amplitude*modulation*h;
			wave_gradient=amplitude*(modulation*g+h*modulation_gradient);
		}
		VERTEX.y+=geometric_offset;
	}
	contact_displacement=0.0;
	if(geometric_contacts&&contact_waves&&contact_count>0&&s.r>0.035&&s.a<0.01){
		float mask=smoothstep(0.035,0.12,s.r);
		vec3 pulse=contact_height(pos);
		contact_displacement=pulse.x*mask;
		VERTEX.y+=contact_displacement;
		geometric_offset+=contact_displacement;
		wave_gradient+=pulse.yz*mask;
	}
	reflected_displacement=0.0;
	if(geometric_reflections&&geometric_contacts&&contact_waves&&reflected_waves&&contact_count>0&&s.r>0.035&&s.a<0.01){
		float mask=smoothstep(0.035,0.12,s.r);
		vec3 bounced=reflected_height(pos);
		reflected_displacement=bounced.x*mask;
		VERTEX.y+=reflected_displacement;
		geometric_offset+=reflected_displacement;
		wave_gradient+=bounced.yz*mask;
	}
	rain_displacement=0.0;
	if(geometric_rain&&rain_ripples&&rain_mm_h>2.0&&s.r>0.035&&s.a<0.01&&textureLod(exposure_field,field_uv,0.0).r>0.5){
		float mask=smoothstep(0.035,0.10,s.r);
		vec3 packet=rain_height(pos);
		rain_displacement=packet.x*mask;
		VERTEX.y+=rain_displacement;
		geometric_offset+=rain_displacement;
		wave_gradient+=packet.yz*mask;
	}
	float slope_weight=shore_detail?mix(0.22,1.0,smoothstep(0.025,0.16,s.r)):1.0;
	NORMAL=normalize(vec3(-clamp(dx,-0.065,0.065)*slope_weight-wave_gradient.x,1.0,-clamp(dz,-0.065,0.065)*slope_weight-wave_gradient.y));
}

// Forward+ reversed-Z reconstruction. Do not sample hidden or foreground geometry.
vec3 reconstruct(vec2 uv, float depth, mat4 inv_projection) {
	vec4 v = inv_projection * vec4(uv * 2.0 - 1.0, depth, 1.0);
	return v.xyz / v.w;
}
vec2 project_uv(vec3 p, mat4 projection) {
	vec4 clip = projection * vec4(p, 1.0);
	return clip.xy / clip.w * 0.5 + 0.5;
}
bool on_screen(vec2 uv) {
	return all(greaterThan(uv,vec2(0.002))) && all(lessThan(uv,vec2(0.998)));
}
// Trace only the visible opaque scene. A missed/off-screen ray falls back to PBR.
vec3 trace_reflection(vec3 start, vec3 ray, float surface_y, mat4 proj, mat4 inv_proj, mat4 inv_view,int steps) {
	float previous_t = 0.06;
	float previous_gap = -1.0;
	for (int i = 0; i < 24; i++) {
		if(i>=steps){break;}
		float k=float(i)*23.0/float(max(steps-1,1));
		float t = 0.12 + k * 0.12 + k*k * 0.009;
		vec3 p = start + ray * t;
		if (p.z >= -0.02) { break; }
		vec2 uv = project_uv(p,proj);
		if (!on_screen(uv)) { break; }
		float d = textureLod(scene_depth,uv,0.0).r;
		if (d <= 0.000001) { previous_gap = -1.0; previous_t = t; continue; }
		vec3 opaque = reconstruct(uv,d,inv_proj);
		float gap = opaque.z - p.z;
		if (gap >= 0.0 && previous_gap < 0.0) {
			float lo = previous_t;
			float hi = t;
			for (int j = 0; j < 5; j++) {
				if(j>= (steps>=24?5:4)){break;}
				float m = (lo + hi) * 0.5;
				vec3 q = start + ray * m;
				vec2 u = project_uv(q,proj);
				vec3 hit = reconstruct(u,textureLod(scene_depth,u,0.0).r,inv_proj);
				if (hit.z > q.z) { hi = m; } else { lo = m; }
			}
			vec3 q = start + ray * hi;
			vec2 u = project_uv(q,proj);
			vec3 hit = reconstruct(u,textureLod(scene_depth,u,0.0).r,inv_proj);
			float height = (inv_view * vec4(hit,1.0)).y - surface_y;
			float error = length(hit-q);
			if (height > 0.035 && error < 0.10 && on_screen(u)) {
				float edge = min(min(u.x,u.y),min(1.0-u.x,1.0-u.y));
				float confidence = smoothstep(0.005,0.045,edge)*(1.0-smoothstep(5.0,7.8,hi))*(1.0-smoothstep(0.03,0.10,error));
				return vec3(u,confidence);
			}
		}
		previous_t = t;
		previous_gap = gap;
	}
	return vec3(0.0);
}
// Exact unpolarized dielectric Fresnel, air to freshwater.
float water_fresnel(float cosine){
	float c=clamp(cosine,0.0,1.0);
	float eta=1.333;
	float t=sqrt(max(0.0,1.0-(1.0-c*c)/(eta*eta)));
	float rs=(c-eta*t)/(c+eta*t);
	float rp=(eta*c-t)/(eta*c+t);
	return 0.5*(rs*rs+rp*rp);
}
// Four subpixel taps when rough: retain energy by filtering coverage and radiance together.
// Approximate a reflected ray at a nominal distance. This is not a depth
// trace into the planar buffer; limit the displacement to avoid large leaks.
vec2 reflection_warp(mat4 vp,vec3 p,vec3 ray,vec3 flat_ray,float agitation,float shore,float footprint,vec2 viewport_size){
	float distance=mix(0.85,1.35,agitation);
	vec4 a=vp*vec4(p+ray*distance,1.0);
	vec4 b=vp*vec4(p+flat_ray*distance,1.0);
	if(a.w<=0.0||b.w<=0.0){return vec2(0.0);}
	vec2 shift=(a.xy/a.w-b.xy/b.w)*vec2(0.5,-0.5);
	vec2 pixels=shift*viewport_size;
	float cap=min(mix(6.0,15.0,agitation),0.20/max(footprint,0.0001));
	return shift*min(1.0,cap/max(length(pixels),0.001))*(1.0-shore*0.85);
}
vec4 planar_sample(sampler2D buffer,vec2 uv,float rough){
	if(!refined_reflection){return texture(buffer,uv);}
	vec2 texel=1.0/vec2(textureSize(buffer,0));
	float spread=natural_reflection?rough*3.0:rough*2.0;
	vec4 center=texture(buffer,uv);
	if(spread<0.18){return center;}
	vec4 a=texture(buffer,uv+texel*vec2(-0.707,-0.707)*spread);
	vec4 b=texture(buffer,uv+texel*vec2(0.707,-0.707)*spread);
	vec4 c=texture(buffer,uv+texel*vec2(-0.707,0.707)*spread);
	vec4 d=texture(buffer,uv+texel*vec2(0.707,0.707)*spread);
	return center*0.4+(a+b+c+d)*0.15;
}
// Analytic approximation of the active ProceduralSkyMaterial's upper hemisphere.
// No cloud texture exists in the campaign sky, so no fictional clouds are reflected.
vec3 sky_radiance(vec3 direction,float agitation){
	float height=max(direction.y,0.0);
	float angular=asin(clamp(height,0.0,1.0))*0.63661977;
	float blend=pow(angular,max(sky_curve,0.01));
	vec3 sky=mix(sky_horizon.rgb,sky_top.rgb,blend)*sky_energy;
	// Bounded, roughness-dependent highlight, not a calibrated solar disk.
	float exponent=mix(220.0,24.0,agitation);
	float sun=pow(max(dot(direction,sky_sun_direction),0.0),exponent)*sky_sun_energy*0.55;
	float moon=pow(max(dot(direction,sky_moon_direction),0.0),exponent)*sky_moon_energy*0.22;
	if(spectral_ripples){
		// Broader bounded directional lobe when waves distribute facet normals.
		// Still part of the sky fallback, not an unoccluded additive highlight.
		float tight=mix(180.0,65.0,agitation);
		float broad=mix(48.0,13.0,agitation);
		float sd=max(dot(direction,sky_sun_direction),0.0);
		float md=max(dot(direction,sky_moon_direction),0.0);
		sun=(0.82*pow(sd,tight)+0.18*pow(sd,broad))*sky_sun_energy*0.95;
		moon=(0.85*pow(md,tight)+0.15*pow(md,broad))*sky_moon_energy*0.28;
	}
	if(shadowed_glints){sun=0.0;moon=0.0;}
	return (sky+sky_sun_color.rgb*sun+sky_moon_color.rgb*moon)*smoothstep(-0.06,0.015,direction.y);
}
void fragment(){
	vec4 s=texture(state_field,field_uv);
	ivec2 c=clamp(ivec2(field_uv*grid_size),ivec2(0),ivec2(grid_size)-1);
	if(s.r<0.0005||texelFetch(state_field,c,0).a>0.5){discard;}
	float raw=textureLod(scene_depth,SCREEN_UV,0.0).r;
	vec3 bottom=reconstruct(SCREEN_UV,raw,INV_PROJECTION_MATRIX);
	vec3 world=(INV_VIEW_MATRIX*vec4(VERTEX,1.0)).xyz;
	float real_depth=raw>0.000001?world.y-(INV_VIEW_MATRIX*vec4(bottom,1.0)).y:s.r;
	// A visible bank or raised road can sit higher than the sampled hydraulic bed.
	if(real_depth<0.0005){discard;}
	float depth=min(s.r,real_depth);
	float footprint=max(length(dFdx(pos)),length(dFdy(pos)));
	float width=max(fwidth(depth)*0.65,0.001);
	float cover=smoothstep(0.002,0.010,depth);
	if(stabilized_optics){
		// Depth-dependent optical transition; no hydraulic volume is removed.
		float irregular=(noise2((pos+world_origin)*7.0)-0.5)*0.003;
		if(surface_detail){
			float coarse=noise2((pos+world_origin)*2.7)-0.5;
			float fine=noise2((pos+world_origin)*12.0)-0.5;
			irregular+=coarse*0.014+fine*0.004;
		}
		cover=smoothstep(max(0.0005,0.002+irregular-width),0.018+irregular+width,depth);
	}
	float rain_coverage=smoothstep(0.0015,0.006,depth);
	vec2 exposure=texture(exposure_field,field_uv).rg;
	float exposed=exposure.r;
	if(rain_mm_h>0.0&&exposed>0.5){cover=max(cover,rain_coverage*0.8);}
	if(natural_weather){
		vec2 edge=min(field_uv,vec2(1.0)-field_uv)*grid_size*0.5;
		cover*=smoothstep(0.0,2.0,min(edge.x,edge.y));
	}
	if(shore_detail){
		float bank=noise2((pos+world_origin)*3.8)*0.7+noise2((pos+world_origin)*15.0)*0.3;
		cover*=smoothstep(0.0005,0.012+bank*0.016,depth);
		if(shallow_optics){
			float film=smoothstep(0.0025,0.022+bank*0.010,depth);
			cover=max(cover,film*0.78);
			if(natural_weather){
				vec2 edge=min(field_uv,vec2(1.0)-field_uv)*grid_size*0.5;
				cover=min(cover,smoothstep(0.0,2.0,min(edge.x,edge.y)));
			}
		}
	}
	// A narrow, filtered optical contour. Never extend the original wet support
	// or override the real scene depth / solid-cell guards above.
	if(rounded_shore&&shore_detail&&depth<0.085){
		vec2 e_shore=vec2(0.40)/grid_size;
		float filtered=(texture(state_field,field_uv+e_shore).r+
			texture(state_field,field_uv-e_shore).r+
			texture(state_field,field_uv+vec2(e_shore.x,-e_shore.y)).r+
			texture(state_field,field_uv+vec2(-e_shore.x,e_shore.y)).r)*0.25;
		float edge_depth=min(real_depth,mix(s.r,filtered,0.65));
		float fade_width=max(0.012,footprint*0.12);
		float contour=smoothstep(0.003,0.035+fade_width,edge_depth);
		// Keep thin rain films and preserve the established deep-water optics.
		float influence=(1.0-smoothstep(0.045,0.085,depth))*(1.0-smoothstep(0.0,20.0,rain_mm_h)*0.8);
		cover*=mix(1.0,contour,influence);
	}
	float amp=smoothstep(0.009,0.06,depth)*(1.0-smoothstep(0.06,0.25,max(length(dFdx(pos)),length(dFdy(pos)))));
	float e=0.04;
	vec2 slope=vec2(waves(pos+vec2(e,0))-waves(pos-vec2(e,0)),waves(pos+vec2(0,e))-waves(pos-vec2(0,e)))*amp*0.045;
	vec2 impact=vec2(0.0);
	if(rain_ripples&&rain_mm_h>0.0&&exposed>0.5){
		impact=impact_slope(pos+world_origin,clock,rain_mm_h,max(length(dFdx(pos)),length(dFdy(pos))))*smoothstep(0.002,0.012,depth);
	}
	vec2 shared_flow=vec2(0.0);
	float shared_speed=0.0;
	if(flow_enabled){
		shared_flow=texture(flow_field,field_uv).rg;
		shared_speed=length(shared_flow);
		vec2 flow=shared_flow;
		float speed=shared_speed;
		vec2 direction=flow/max(speed,0.0001);
		float phase=fract(clock/8.0);
		float phase2=fract(phase+0.5);
		vec2 p=pos-flow*phase*4.4;
		vec2 q=pos-flow*phase2*4.4;
		float blend=abs(phase*2.0-1.0);
		float n1=noise2(p*8.0)*0.65+noise2(p*15.0)*0.35;
		float n2=noise2(q*8.0)*0.65+noise2(q*15.0)*0.35;
		float ripple=(mix(n1,n2,blend)-0.5)*2.0;
		float aa=1.0-smoothstep(0.015,0.10,max(length(dFdx(pos)),length(dFdy(pos))));
		slope+=direction*ripple*0.022*smoothstep(0.005,0.22,speed)*aa;
	}
	// Local optical wake, driven by the hydraulic velocity and nearby solid cells.
	// Not a momentum solver: no new water or bubble mass is introduced.
	float wake=0.0;
	vec2 wake_slope=vec2(0.0);
	float wake_pattern=0.0;
	float filament=0.0;
	float sheltered=0.0;
	if(obstacle_wakes&&flow_enabled&&shared_speed>0.035&&depth>0.008){
		vec2 dir=shared_flow/shared_speed;
		vec2 side=vec2(-dir.y,dir.x);
		vec2 cell=1.0/grid_size;
		float upstream=texture(state_field,field_uv-dir*cell).a;
		float downstream_wake=texture(state_field,field_uv-dir*cell*2.0).a*0.65;
		float left=texture(state_field,field_uv+side*cell).a;
		float right=texture(state_field,field_uv-side*cell).a;
		float flank=max(left,right)*0.55;
		float shoulder=max(texture(state_field,field_uv+(-dir+side*0.65)*cell).a,texture(state_field,field_uv+(-dir-side*0.65)*cell).a)*0.8;
		float obstacle=clamp(max(max(upstream,downstream_wake),max(flank,shoulder)),0.0,1.0);
		wake=obstacle*smoothstep(0.035,0.35,shared_speed)*smoothstep(0.008,0.075,depth);
		float phase=fract(clock/4.0);
		float phase2=fract(phase+0.5);
		vec2 p1=pos-shared_flow*phase*4.0;
		vec2 p2=pos-shared_flow*phase2*4.0;
		float n=mix(noise2(p1*9.0),noise2(p2*9.0),abs(phase*2.0-1.0));
		float aa=1.0-smoothstep(0.025,0.11,footprint);
		wake_pattern=smoothstep(0.43,0.78,n);
		wake_slope=(side*(n-0.5)*0.11+dir*(wake_pattern-0.5)*0.035)*wake*aa;
		if(directional_wakes){
			// Stretch texture along the flow; bend it near the solid flank.
			// This is a streamline-shaped optical pattern, not a vortex solver.
			float bend=clamp(left-right,-1.0,1.0)*0.30;
			vec2 tangent=normalize(dir+side*bend);
			vec2 crossflow=vec2(-tangent.y,tangent.x);
			vec2 a=vec2(dot(p1,tangent)*4.0,dot(p1,crossflow)*19.0);
			vec2 b=vec2(dot(p2,tangent)*4.0,dot(p2,crossflow)*19.0);
			float f=mix(noise2(a),noise2(b),abs(phase*2.0-1.0));
			filament=smoothstep(0.48,0.82,f)*wake;
			float fine=mix(0.5,f,aa);
			wake_pattern=mix(wake_pattern,smoothstep(0.45,0.82,fine),0.65);
			wake_slope+=crossflow*(fine-0.5)*wake*aa*0.09;
		}
	}
	vec3 actor_trail=vec3(0.0);
	vec2 contact_normal=vec2(0.0);
	if(contact_waves&&contact_count>0){
		contact_normal=step_slope(pos,depth,max(length(dFdx(pos)),length(dFdy(pos))));
		if(dynamic_step_wakes){actor_trail=step_trail(pos,depth,footprint);contact_normal+=actor_trail.xy;}
	}
	vec2 reflected_normal=vec2(0.0);
	if(contact_waves&&reflected_waves&&block_contact_waves&&contact_count>0){
		reflected_normal=reflected_slope(pos,depth,footprint);
	}
	// The hydraulic window can end in a steep height ramp that is not a real
	// reflecting wall. Suppress false macro normals near wet/dry transitions.
	float shore_gradient=length(vec2(dFdx(depth),dFdy(depth)))/max(footprint,0.0001);
	vec2 cell_uv=1.0/grid_size;
	vec4 neighbor_a=vec4(0.0),neighbor_b=vec4(0.0),neighbor_c=vec4(0.0),neighbor_d=vec4(0.0);
	float shore_risk=0.0;
	bool need_neighbors=shore_stabilization||(surface_detail&&flow_enabled&&!tracer_enabled);
	if(need_neighbors||!reuse_optical_samples){
		neighbor_a=texture(state_field,field_uv+vec2(cell_uv.x,0.0));
		neighbor_b=texture(state_field,field_uv-vec2(cell_uv.x,0.0));
		neighbor_c=texture(state_field,field_uv+vec2(0.0,cell_uv.y));
		neighbor_d=texture(state_field,field_uv-vec2(0.0,cell_uv.y));
	}
	if(shore_stabilization||!reuse_optical_samples){
		float neighbor_depth=min(min(neighbor_a.r,neighbor_b.r),min(neighbor_c.r,neighbor_d.r));
		float inner=max(smoothstep(0.12,0.65,shore_gradient),1.0-smoothstep(0.005,0.055,neighbor_depth));
		// Outer-ring contribution is mathematically bounded by 0.8.
		float fringe_risk=0.0;
		if(inner<0.8||!reuse_optical_samples){
			float outer_depth=min(min(texture(state_field,field_uv+vec2(cell_uv.x*2.0,0.0)).r,texture(state_field,field_uv-vec2(cell_uv.x*2.0,0.0)).r),min(texture(state_field,field_uv+vec2(0.0,cell_uv.y*2.0)).r,texture(state_field,field_uv-vec2(0.0,cell_uv.y*2.0)).r));
			fringe_risk=0.8*(1.0-smoothstep(0.005,0.12,outer_depth));
		}
		shore_risk=shore_stabilization?max(inner,fringe_risk):0.0;
	}
	NORMAL=normalize(mix(NORMAL,mat3(VIEW_MATRIX)*vec3(0.0,1.0,0.0),shore_risk*0.90));
	vec3 coarse_normal=NORMAL;
	slope+=impact+contact_normal+reflected_normal+wake_slope;
	vec2 spectral=vec2(0.0);
	if(spectral_ripples){
		float energy=max(smoothstep(0.0,8.0,length(wave_wind_filtered)),smoothstep(0.0,100.0,rain_mm_h)*0.7);
		energy=max(energy,smoothstep(0.02,0.5,shared_speed));
		spectral=(localized_wave_packets?packet_slope(pos+world_origin,footprint,energy,wave_wind_filtered):spectral_slope(pos+world_origin,footprint,energy,wave_wind_filtered))*smoothstep(0.025,0.14,depth)*(1.0-shore_risk);
		slope+=spectral;
	}
	NORMAL=normalize(NORMAL+mat3(VIEW_MATRIX)*vec3(-slope.x,0,-slope.y));
	vec3 eye=PROJECTION_MATRIX[3][3]>0.5?vec3(0.0,0.0,1.0):normalize(VIEW);
	float incidence=max(dot(NORMAL,eye),0.0);
	float f=refined_reflection?water_fresnel(incidence):0.02037+0.97963*pow(1.0-incidence,5.0);
	// Reflective roughness follows surface motion, not water turbidity.
	float agitation=clamp(smoothstep(0.0,100.0,rain_mm_h)*0.65+length(impact+contact_normal+reflected_normal)*3.0,0.0,1.0);
	if(flow_enabled){agitation=max(agitation,smoothstep(0.03,0.6,(reuse_optical_samples?shared_speed:length(texture(flow_field,field_uv).rg)))*0.5);}
	agitation=max(agitation,wake*0.7);
	if(natural_reflection){
		agitation=max(agitation,0.6*smoothstep(0.3,8.0,length(wave_wind_filtered)));
	}
	float reflection_roughness=natural_reflection?mix(0.025,0.65,agitation):mix(0.06,0.55,agitation);
	if(spectral_ripples&&localized_wave_packets&&stable_wave_packets){
		// Carry part of the unresolved slope variance into reflection blur.
		float unresolved=smoothstep(0.025,0.14,footprint)*smoothstep(0.025,0.14,depth)*(1.0-shore_risk);
		reflection_roughness=sqrt(reflection_roughness*reflection_roughness+0.018*unresolved);
	}
	vec3 ray=refract(-eye,NORMAL,1.0/1.333);
	float down=-(INV_VIEW_MATRIX*vec4(ray,0.0)).y;
	float travel=depth/max(down,0.15);
	vec2 refracted=project_uv(VERTEX+ray*travel,PROJECTION_MATRIX);
	vec2 off=(refracted-SCREEN_UV)*VIEWPORT_SIZE;
	vec3 caustic_bottom=(INV_VIEW_MATRIX*vec4(bottom,1.0)).xyz;
	// Classify the unwarped opaque hit relative to its local hydraulic bed.
	// Raised submerged geometry is allowed only when the candidate stays on
	// the same height layer. This avoids pulling the bed through object edges.
	vec2 base_uv=field_uv+(caustic_bottom.xz-world.xz)/(grid_size*0.5);
	bool base_valid=raw>0.000001&&all(greaterThanEqual(base_uv,vec2(0.0)))&&all(lessThan(base_uv,vec2(1.0)));
	float base_raise=0.0;
	if(base_valid){
		vec4 bs=texture(state_field,base_uv);
		ivec2 bc=ivec2(base_uv*grid_size);
		base_valid=texelFetch(state_field,bc,0).a<0.5&&bs.r>0.002&&caustic_bottom.y<bs.b+bs.r-0.001;
		base_raise=caustic_bottom.y-bs.b;
	}
	bool raised_hit=submerged_objects&&base_valid&&base_raise>0.12;
	float optical_depth=depth;
	float object_confidence=1.0;
	float edge_confidence=1.0;
	vec3 object_normal=vec3(0.0,1.0,0.0);
	bool tangent_valid=false;
	// Reconstruct a local tangent from the nearer depth neighbour on each axis.
	// One-sided selection avoids deriving a plane across a silhouette.
	if(raised_hit&&coherent_object_refraction){
		vec2 px=vec2(1.0/VIEWPORT_SIZE.x,0.0);
		vec2 py=vec2(0.0,1.0/VIEWPORT_SIZE.y);
		vec3 dx1=reconstruct(SCREEN_UV+px,textureLod(scene_depth,SCREEN_UV+px,0.0).r,INV_PROJECTION_MATRIX)-bottom;
		vec3 dx2=bottom-reconstruct(SCREEN_UV-px,textureLod(scene_depth,SCREEN_UV-px,0.0).r,INV_PROJECTION_MATRIX);
		vec3 dy1=reconstruct(SCREEN_UV+py,textureLod(scene_depth,SCREEN_UV+py,0.0).r,INV_PROJECTION_MATRIX)-bottom;
		vec3 dy2=bottom-reconstruct(SCREEN_UV-py,textureLod(scene_depth,SCREEN_UV-py,0.0).r,INV_PROJECTION_MATRIX);
		vec3 dx=length(dx1)<length(dx2)?dx1:dx2;
		vec3 dy=length(dy1)<length(dy2)?dy1:dy2;
		vec3 n=cross(dx,dy);
		float limit=max(0.035,footprint*4.0);
		tangent_valid=length(dx)<limit&&length(dy)<limit&&length(n)>0.00000001;
		if(tangent_valid){
			object_normal=normalize(mat3(INV_VIEW_MATRIX)*n);
			if(soft_object_edges){
				// The opposite neighbour can lie across a silhouette even when
				// the one-sided tangent is valid. Reduce the warp there.
				vec3 vn=normalize(n);
				float jump=max(max(abs(dot(dx1,vn)),abs(dot(dx2,vn))),max(abs(dot(dy1,vn)),abs(dot(dy2,vn))));
				float threshold=max(0.018,footprint*1.5);
				float silhouette=1.0-smoothstep(threshold,threshold*3.0,jump);
				float waterline=smoothstep(0.004,max(0.035,footprint*2.0),real_depth);
				edge_confidence=mix(0.28,1.0,silhouette)*waterline;
			}
		}else if(soft_object_edges){edge_confidence=0.0;}
	}
	float refract_ok=0.0;
	float refract_distance=0.0;
	vec2 sample_uv=SCREEN_UV;
	if(adaptive_refraction){
		// Bound screen displacement by both pixels and a world-space footprint.
		// Backtrack toward the unwarped sample on disocclusions or shorelines.
		float cap=mix(4.0,24.0,smoothstep(0.025,0.38,depth));
		cap=min(cap,0.35/max(footprint,0.0001));
		cap=mix(cap,min(cap,4.0),shore_risk);
		vec2 shift=off*min(1.0,cap/max(length(off),0.001))/VIEWPORT_SIZE;
		if(raised_hit&&coherent_object_refraction&&soft_object_edges){shift*=edge_confidence;}
		for(int i=0;i<4;i++){
			vec2 uv=SCREEN_UV+shift*pow(0.5,float(i))*cover;
			if(!on_screen(uv)){continue;}
			float rd=textureLod(scene_depth,uv,0.0).r;
			if(rd<=0.000001){continue;}
			vec3 hit=reconstruct(uv,rd,INV_PROJECTION_MATRIX);
			vec3 wh=(INV_VIEW_MATRIX*vec4(hit,1.0)).xyz;
			vec2 hu=field_uv+(wh.xz-world.xz)/(grid_size*0.5);
			if(hit.z>=VERTEX.z-0.001||wh.y>=world.y-0.001||any(lessThan(hu,vec2(0.0)))||any(greaterThanEqual(hu,vec2(1.0)))){continue;}
			ivec2 hc=ivec2(hu*grid_size);
			vec4 hs=texture(state_field,hu);
			if(texelFetch(state_field,hc,0).a>0.5||hs.r<0.002||hs.a>0.25){continue;}
			if(abs(hs.b+hs.r-(world.y-geometric_offset))>0.16){continue;}
			if(raised_hit){
				// Keep a conservative layer tolerance; if no candidate survives,
				// the original unwarped object remains visible.
				if(wh.y>=hs.b+hs.r-0.003||wh.y-hs.b<=0.12){continue;}
				if(coherent_object_refraction){
					if(!tangent_valid){continue;}
					float residual=abs(dot(wh-caustic_bottom,object_normal));
					float tolerance=clamp(footprint*1.5,0.012,0.04);
					if(residual>tolerance){continue;}
					vec2 middle=mix(SCREEN_UV,uv,0.5);
					float md=textureLod(scene_depth,middle,0.0).r;
					vec3 mid=(INV_VIEW_MATRIX*vec4(reconstruct(middle,md,INV_PROJECTION_MATRIX),1.0)).xyz;
					float mid_error=abs(dot(mid-caustic_bottom,object_normal));
					if(md<=0.000001||mid.y>=world.y-0.001||mid_error>tolerance){continue;}
					object_confidence=1.0-smoothstep(tolerance*0.30,tolerance,max(residual,mid_error));
					if(soft_object_edges){object_confidence*=edge_confidence;}
				}else if(abs(wh.y-caustic_bottom.y)>0.065){continue;}
			}else if(abs(wh.y-hs.b)>0.12){continue;}
			// Check the segment in hydraulic coordinates so a valid destination
			// cannot be sampled through an intervening dry or solid cell.
			if(!wave_path_clear(pos,hu*grid_size*0.5)){continue;}
			sample_uv=uv;
			caustic_bottom=wh;
			refract_ok=1.0;
			refract_distance=length((uv-SCREEN_UV)*VIEWPORT_SIZE);
			break;
		}
	}else{
		refracted=SCREEN_UV+off*min(1.0,4.0/max(length(off),0.001))/VIEWPORT_SIZE;
		if(on_screen(refracted)){
			float rd=textureLod(scene_depth,refracted,0.0).r;
			vec3 hit=reconstruct(refracted,rd,INV_PROJECTION_MATRIX);
			vec3 wh=(INV_VIEW_MATRIX*vec4(hit,1.0)).xyz;
			vec2 hu=field_uv+(wh.xz-world.xz)/(grid_size*0.5);
			if(rd>0.000001&&hit.z<VERTEX.z-0.001&&wh.y<world.y&&abs(wh.y-(world.y-depth))<0.12&&all(greaterThanEqual(hu,vec2(0.0)))&&all(lessThanEqual(hu,vec2(1.0)))){
				vec4 state=texture(state_field,hu);
				if(state.r>0.002&&state.a<0.25){refract_ok=1.0;caustic_bottom=wh;}
			}
		}
		sample_uv=mix(SCREEN_UV,refracted,refract_ok*cover);
		refract_distance=length((sample_uv-SCREEN_UV)*VIEWPORT_SIZE);
	}
	if(raised_hit&&adaptive_refraction){
		optical_depth=mix(depth,clamp(world.y-caustic_bottom.y,0.001,s.r),object_confidence);
		travel=optical_depth/max(down,0.15);
	}
	float foam=0.0;
	float sediment=0.0;
	if(surface_detail&&flow_enabled&&!tracer_enabled){
		vec2 flow=reuse_optical_samples?shared_flow:texture(flow_field,field_uv).rg;
		float speed=reuse_optical_samples?shared_speed:length(flow);
		vec2 e=1.0/grid_size;
		vec2 fx=texture(flow_field,field_uv+vec2(e.x,0.0)).rg-texture(flow_field,field_uv-vec2(e.x,0.0)).rg;
		vec2 fy=texture(flow_field,field_uv+vec2(0.0,e.y)).rg-texture(flow_field,field_uv-vec2(0.0,e.y)).rg;
		float shear=length(fx)+length(fy);
		float obstacles=0.0;
		if(reuse_optical_samples){
			obstacles=neighbor_a.a+neighbor_b.a+neighbor_c.a+neighbor_d.a;
		}else{
			obstacles+=texture(state_field,field_uv+vec2(e.x,0.0)).a;
			obstacles+=texture(state_field,field_uv-vec2(e.x,0.0)).a;
			obstacles+=texture(state_field,field_uv+vec2(0.0,e.y)).a;
			obstacles+=texture(state_field,field_uv-vec2(0.0,e.y)).a;
		}
		float phase=fract(clock/8.0);
		float phase2=fract(phase+0.5);
		float pattern=mix(noise2((pos-flow*phase*4.4)*17.0),noise2((pos-flow*phase2*4.4)*17.0),abs(phase*2.0-1.0));
		float activity=smoothstep(0.06,0.55,speed)*smoothstep(0.05,0.65,shear+obstacles*0.12);
		float patch=noise2((pos+world_origin)*3.3);
		float stable=1.0-smoothstep(0.035,0.24,fwidth(depth));
		foam=activity*smoothstep(0.49,0.82,pattern)*smoothstep(0.28,0.68,patch)*smoothstep(0.035,0.14,depth)*stable*0.34;
		float soil=soil_enabled?texture(soil_field,field_uv).r:0.0;
		sediment=smoothstep(0.02,0.5,speed)*soil*(1.0-(reuse_optical_samples?exposure.g:texture(exposure_field,field_uv).g));
	}
	if(surface_detail&&tracer_enabled){
		vec2 tracer=texture(tracer_field,field_uv).rg;
		sediment=clamp(tracer.r/0.7,0.0,1.0);
		vec2 v=flow_enabled?(reuse_optical_samples?shared_flow:texture(flow_field,field_uv).rg):vec2(0.0);
		float phase=fract(clock/6.0);
		float phase2=fract(phase+0.5);
		vec2 p1=(pos+world_origin)-v*phase*3.3;
		vec2 p2=(pos+world_origin)-v*phase2*3.3;
		float macro=noise2((pos+world_origin)*2.5);
		float fine=mix(noise2(p1*24.0),noise2(p2*24.0),abs(phase*2.0-1.0));
		float pores=1.0-smoothstep(0.05,0.25,abs(fine-0.5));
		float aa=1.0-smoothstep(0.012,0.045,footprint);
		float texture_mask=mix(0.5,pores,aa);
		foam=tracer.g*smoothstep(0.24,0.73,macro)*texture_mask*smoothstep(0.025,0.10,depth)*0.25;
	}
	// Existing tracer constrains the extra optical foam when enabled.
	// Without tracer, this remains a local visual approximation.
	float wake_foam=0.0;
	if(surface_detail&&wake>0.0){
		float available=tracer_enabled?smoothstep(0.005,0.12,texture(tracer_field,field_uv).g):1.0;
		wake_foam=wake*wake_pattern*available*0.12;
		foam=max(foam,wake_foam);
	}
	// Only existing transported foam can remain visible at a sheltered bank.
	float bank_foam=0.0;
	if(directional_wakes&&obstacle_wakes&&surface_detail&&tracer_enabled&&flow_enabled&&depth>0.008){
		vec2 cell=1.0/grid_size;
		float bank=max(max(texture(state_field,field_uv+vec2(cell.x,0.0)).a,texture(state_field,field_uv-vec2(cell.x,0.0)).a),max(texture(state_field,field_uv+vec2(0.0,cell.y)).a,texture(state_field,field_uv-vec2(0.0,cell.y)).a));
		sheltered=bank*(1.0-smoothstep(0.06,0.35,shared_speed))*smoothstep(0.008,0.045,depth);
		float existing=texture(tracer_field,field_uv).g;
		float pores=smoothstep(0.35,0.72,noise2((pos+world_origin)*18.0));
		float aa=1.0-smoothstep(0.012,0.06,footprint);
		bank_foam=sheltered*smoothstep(0.005,0.14,existing)*mix(0.55,pores,aa)*0.20;
		foam=max(foam,bank_foam);
	}
	// Fragment the existing optical foam rather than add a second white layer.
	// The same advected coordinates are blended across the loop boundary.
	if(porous_foam&&foam>0.0001){
		float phase=fract(clock/5.0);
		float phase2=fract(phase+0.5);
		vec2 velocity=shared_flow;
		vec2 p=pos+world_origin;
		float a=foam_cells(p-velocity*phase*5.0,footprint);
		float b=foam_cells(p-velocity*phase2*5.0,footprint);
		float film=mix(a,b,abs(phase*2.0-1.0));
		foam*=mix(0.42,1.0,film);
	}
	// Optical entrained air from active footstep wakes, independent of stored
	// sediment/foam tracers. Reuse the guarded wake support and event lifetime.
	float actor_foam=0.0;
	vec3 foam_trail=vec3(0.0,0.0,actor_trail.z);
	if(step_foam&&surface_detail&&contact_waves&&dynamic_step_wakes&&contact_count>0&&(rounded_step_foam||(advected_step_foam&&(integrated_foam_transport?contact_transport_active:contact_flow_active)))){
		foam_trail=transported_step_foam(pos,depth,footprint);
	}
	if(step_foam&&surface_detail&&foam_trail.z>0.0001){
		vec2 fp=pos+world_origin-foam_trail.xy;
		float patch=noise2(fp*10.5+vec2(0.0,clock*0.21));
		float pores=foam_cells(fp,footprint);
		float breakup=mix(0.16,1.0,smoothstep(0.34,0.72,patch))*mix(0.52,1.0,pores);
		actor_foam=clamp(foam_trail.z*1.1,0.0,0.44)*breakup*smoothstep(0.025,0.10,depth);
		// Coverage union prevents adding unbounded white layers.
		foam=1.0-(1.0-foam)*(1.0-actor_foam);
	}
	// Bounded approximate light focusing from a warped interference pattern.
	// It modulates transmitted scene radiance, never paints over dry ground.
	float caustic=0.0;
	caustic_direct=vec3(0.0);
	caustic_debug_gain=0.0;
	if(caustics_enabled&&caustic_strength>0.0&&raw>0.000001&&refract_ok>0.5&&(!reuse_optical_samples||(depth>0.012&&depth<0.65&&footprint<0.055))){
		vec2 p=(INV_VIEW_MATRIX*vec4(bottom,1.0)).xz;
		vec2 warp=vec2(noise2(p*3.1+clock*0.14),noise2(p*3.1-vec2(clock*0.11,0.7)));
		vec2 q=p*15.0+warp*2.2;
		float a=sin(q.x+sin(q.y*0.73+clock*0.8)*1.9);
		float b=sin(q.y*1.17+sin(q.x*0.68-clock*0.61)*1.6);
		float focus=pow(max(0.0,1.0-abs(a+b)*0.72),5.0);
		float depth_mask=smoothstep(0.012,0.045,depth)*(1.0-smoothstep(0.18,0.65,depth));
		float aa=1.0-smoothstep(0.012,0.055,footprint);
		caustic=focus*depth_mask*aa*(1.0-sediment)*(1.0-foam)*caustic_strength;
		if(projected_caustics){
			// Approximate inverse ray map, using the same localized optical waves.
			// A finite-difference Jacobian estimates convergence on the bed.
			vec3 sun_dir=sky_reflection_enabled?sky_sun_direction:vec3(0.0,1.0,0.0);
			vec3 incident=refract(-sun_dir,vec3(0.0,1.0,0.0),1.0/1.333);
			float column=clamp(world.y-caustic_bottom.y,0.0,depth+0.12);
			vec2 origin=caustic_bottom.xz-incident.xz*column/max(-incident.y,0.2);
			vec2 local_origin=pos+(origin-world.xz);
			float energy=max(smoothstep(0.0,8.0,length(wave_wind_filtered)),smoothstep(0.0,100.0,rain_mm_h)*0.7);
			float spacing=max(0.035,footprint);
			float lens=column*(1.0-1.0/1.333)/max(-incident.y,0.4);
			float focused=0.0;
			if(wave_path_clear(pos,local_origin)&&column>0.015&&column<0.85&&footprint<0.08){
				vec2 a0=packet_slope(origin,footprint,energy,wave_wind_filtered);
				vec2 ax=packet_slope(origin+vec2(spacing,0.0),footprint,energy,wave_wind_filtered);
				vec2 ay=packet_slope(origin+vec2(0.0,spacing),footprint,energy,wave_wind_filtered);
				vec2 jx=vec2(1.0,0.0)-lens*(ax-a0)/spacing;
				vec2 jy=vec2(0.0,1.0)-lens*(ay-a0)/spacing;
				float area=abs(jx.x*jy.y-jx.y*jy.x);
				focused=clamp((1.0/max(area,0.25)-1.0)*0.8,0.0,1.0);
			}
			caustic=focused*smoothstep(0.015,0.07,column)*(1.0-smoothstep(0.28,0.85,column))*
				(1.0-smoothstep(0.025,0.08,footprint))*exp(-sediment*5.0)*(1.0-foam)*caustic_strength;
		}
	}
	vec3 attenuation=max(extinction+sediment*vec3(2.0,3.0,4.0),vec3(0.0));
	// The opaque screen sample was lit in air. Account for the additional
	// incoming underwater path before light is reflected by the submerged bed.
	vec3 view_transmission=exp(-attenuation*travel);
	vec3 incoming_transmission=vec3(1.0);
	if(two_path_attenuation){
		float diffuse_path=optical_depth/clamp(diffuse_incidence_cosine,0.5,1.0);
		incoming_transmission=exp(-attenuation*diffuse_path);
		if(sky_reflection_enabled){
			float sun_cos=clamp(sky_sun_direction.y,0.0,1.0);
			float sun_underwater_cos=sqrt(max(0.0,1.0-(1.0-sun_cos*sun_cos)/(1.333*1.333)));
			float direct=sky_sun_energy*sun_cos;
			float diffuse=max(0.05,dot((sky_top.rgb+sky_horizon.rgb)*0.5,vec3(0.2126,0.7152,0.0722))*sky_energy);
			float direct_fraction=clamp(direct/(direct+diffuse),0.0,1.0);
			incoming_transmission=mix(incoming_transmission,exp(-attenuation*optical_depth/max(sun_underwater_cos,0.5)),direct_fraction);
		}
	}
	vec3 transmission=view_transmission*incoming_transmission;
	vec3 background=textureLod(scene_color,sample_uv,0.0).rgb;
	if(raised_hit&&coherent_object_refraction&&object_confidence<1.0){background=mix(textureLod(scene_color,SCREEN_UV,0.0).rgb,background,object_confidence);}
	// Scattering is lit, not self-emissive: use a bounded hemispheric irradiance estimate.
	vec3 scatter_light=vec3(1.0);
	if(sky_reflection_enabled){
		scatter_light=clamp((sky_top.rgb*0.6+sky_horizon.rgb*0.4)*sky_energy*2.0
			+sky_sun_color.rgb*sky_sun_energy*max(sky_sun_direction.y,0.0)*0.30
			+sky_moon_color.rgb*sky_moon_energy*0.12,vec3(0.0),vec3(1.2));
		if(!projected_caustics){caustic*=clamp(sky_sun_energy*max(sky_sun_direction.y,0.0)*0.6,0.0,1.0);}
	}
	// In-scattering integrates along the outgoing path only. It is not a
	// replacement for all light absorbed on the way to the bottom.
	vec3 scatter_color=mix(scatter,vec3(0.19,0.12,0.065),sediment);
	vec3 volume_scatter=scatter_color*scatter_light*(1.0-view_transmission);
	if(integrated_scattering){
		// Diffuse sky and directional sources have distinct incident path lengths.
		// This remains a homogeneous local water column, not a volume renderer.
		float view_cos=clamp(down,0.15,1.0);
		vec3 diffuse_integral=volume_integral(attenuation,travel,view_cos,clamp(diffuse_incidence_cosine,0.5,1.0));
		vec3 irradiance=vec3(1.0);
		vec3 source_integral=diffuse_integral;
		if(sky_reflection_enabled){
			vec3 ambient=(sky_top.rgb*0.6+sky_horizon.rgb*0.4)*sky_energy*2.0;
			float sy=clamp(sky_sun_direction.y,0.0,1.0);
			float my=clamp(sky_moon_direction.y,0.0,1.0);
			float sc=sqrt(1.0-(1.0-sy*sy)/(1.333*1.333));
			float mc=sqrt(1.0-(1.0-my*my)/(1.333*1.333));
			vec3 sunlight=sky_sun_color.rgb*sky_sun_energy*sy*0.30;
			vec3 moonlight=sky_moon_color.rgb*sky_moon_energy*my*0.12;
			// Bound combined illumination exactly as in the legacy sky estimate.
			vec3 total=ambient+sunlight+moonlight;
			vec3 scale=min(vec3(1.0),vec3(1.2)/max(total,vec3(0.00001)));
			source_integral=(ambient*diffuse_integral+
				sunlight*volume_integral(attenuation,travel,view_cos,sc)+
				moonlight*volume_integral(attenuation,travel,view_cos,mc))*scale;
		}
		volume_scatter=scatter_color*source_integral*irradiance;
	}
	vec3 transmitted=background*transmission*(1.0+(projected_caustics?0.0:caustic))+volume_scatter;
	vec3 hit=vec3(0.0);
	int steps=24;
	if(reflection_quality==2||(reflection_quality==0&&footprint>0.035)){steps=12;}
	if(reflection_quality==3||(reflection_quality==0&&footprint>0.09)){steps=8;}
	if(screen_reflections&&depth>0.007&&cover>0.1){
		vec3 trace_normal=stabilized_optics?normalize(mix(coarse_normal,NORMAL,0.55)):NORMAL;
		hit=trace_reflection(VERTEX,reflect(-eye,trace_normal),world.y,PROJECTION_MATRIX,INV_PROJECTION_MATRIX,INV_VIEW_MATRIX,steps);
	}
	float lod=stabilized_optics?mix(1.2,2.3,smoothstep(0.01,0.10,footprint)):0.8;
	if(natural_reflection){
		lod=mix(0.15,2.8,agitation)+0.7*smoothstep(0.015,0.10,footprint);
	}
	lod+=steps==24?0.0:(steps==12?0.35:0.7);
	vec3 reflected=vec3(0.0);
	if(hit.z>0.0||!reuse_optical_samples){reflected=textureLod(scene_color,hit.xy,lod).rgb;}
	vec3 reflection_direction=normalize(mat3(INV_VIEW_MATRIX)*reflect(-eye,NORMAL));
	vec3 sky_color=sky_reflection_enabled?sky_radiance(reflection_direction,agitation):vec3(0.0);
	vec3 reflected_radiance=mix(sky_color,reflected,hit.z);
	float planar_weight=0.0;
	float warp_pixels=0.0;
	vec3 flat_ray=normalize(mat3(INV_VIEW_MATRIX)*reflect(-eye,mat3(VIEW_MATRIX)*vec3(0.0,1.0,0.0)));
	if(planar_enabled&&depth>0.007){
		float match_plane=1.0-smoothstep(0.008,0.035,abs(world.y-geometric_offset-planar_level));
		vec4 clip=planar_vp*vec4(world.x,planar_level,world.z,1.0);
		if(clip.w>0.0&&match_plane>0.0){
			vec2 puv=clip.xy/clip.w*vec2(0.5,-0.5)+0.5;
			vec2 shift=clamp(slope*(refined_reflection?mix(0.012,0.035,agitation):0.02),vec2(-0.003),vec2(0.003));
			if(natural_reflection){
				shift=reflection_warp(planar_vp,vec3(world.x,planar_level,world.z),reflection_direction,flat_ray,agitation,shore_risk,footprint,VIEWPORT_SIZE);
			}
			puv+=shift;
			warp_pixels=max(warp_pixels,length(shift*VIEWPORT_SIZE));
			if(on_screen(puv)){
				vec4 pr=planar_sample(planar_texture,puv,reflection_roughness);
				float edge=min(min(puv.x,puv.y),min(1.0-puv.x,1.0-puv.y));
				planar_weight=planar_strength*match_plane*smoothstep(0.1,0.95,pr.a)*smoothstep(0.005,0.035,edge);
				reflected_radiance=mix(reflected_radiance,pr.rgb,planar_weight);
			}
		}
	}
	if(planar_enabled_secondary&&depth>0.007&&(natural_reflection?planar_weight<0.999:planar_weight<=0.0)){
		float match_plane=1.0-smoothstep(0.008,0.035,abs(world.y-geometric_offset-planar_level_secondary));
		vec4 clip=planar_vp_secondary*vec4(world.x,planar_level_secondary,world.z,1.0);
		if(clip.w>0.0&&match_plane>0.0){
			vec2 puv=clip.xy/clip.w*vec2(0.5,-0.5)+0.5;
			vec2 shift=clamp(slope*(refined_reflection?mix(0.012,0.035,agitation):0.02),vec2(-0.003),vec2(0.003));
			if(natural_reflection){
				shift=reflection_warp(planar_vp_secondary,vec3(world.x,planar_level_secondary,world.z),reflection_direction,flat_ray,agitation,shore_risk,footprint,VIEWPORT_SIZE);
			}
			puv+=shift;
			warp_pixels=max(warp_pixels,length(shift*VIEWPORT_SIZE));
			if(on_screen(puv)){
				vec4 pr=planar_sample(planar_texture_secondary,puv,reflection_roughness);
				float edge=min(min(puv.x,puv.y),min(1.0-puv.x,1.0-puv.y));
				float secondary_weight=planar_strength_secondary*match_plane*smoothstep(0.1,0.95,pr.a)*smoothstep(0.005,0.035,edge);
				if(natural_reflection){
					// Preserve primary coverage while allowing secondary to fill its remainder.
					float add=(1.0-planar_weight)*secondary_weight;
					float total=planar_weight+add;
					if(total>0.0001){
						// Primary radiance already includes the SSR/sky remainder.
						reflected_radiance+=add*(pr.rgb-mix(sky_color,reflected,hit.z));
					}
					planar_weight=total;
				}else{
					planar_weight=secondary_weight;
					reflected_radiance=mix(reflected_radiance,pr.rgb,planar_weight);
				}
			}
		}
	}
	float reflection_confidence=hit.z+(1.0-hit.z)*planar_weight;
	// Emission transports already-lit scene radiance; retain environmental specular
	// for rays without validated screen-space hits.
	ALBEDO=vec3(0.67,0.72,0.69)*foam;
	EMISSION=(transmitted*(1.0-f)+reflected_radiance*f)*(1.0-foam);
	ROUGHNESS=(stabilized_optics?mix(0.24,0.33,amp):mix(0.12,0.22,amp))+0.07*smoothstep(0.0,150.0,rain_mm_h);
	// Godot's dielectric F0 is proportional to specular squared; water ~0.02.
	if(refined_reflection){ROUGHNESS=mix(0.13,0.42,agitation);}
	ROUGHNESS=mix(ROUGHNESS,0.8,foam);
	// Explicit sky radiance replaces the engine's fallback specular for this mode.
	// The bounded sun/moon lobes above supply the direct water highlights.
	SPECULAR=sky_reflection_enabled?0.0:(stabilized_optics?0.35:0.5)*(1.0-reflection_confidence)*(1.0-foam);
	if(shore_detail){
		float shallow=1.0-smoothstep(0.008,0.09,depth);
		ROUGHNESS=mix(ROUGHNESS,0.52,shallow*0.75);
		SPECULAR*=mix(1.0,shallow_optics?0.65:0.48,shallow);
		if(shallow_optics){
			// Thin film contrast without an extra unlit white highlight.
			EMISSION*=1.0-0.11*smoothstep(0.003,0.035,depth)*(1.0-smoothstep(0.08,0.20,depth));
		}
	}
	// Broaden direct highlights only where depth changes rapidly or water ends.
	// Keep Fresnel/SSR/planar radiance and all hydraulic geometry intact.
	if(shore_stabilization){
		ROUGHNESS=max(ROUGHNESS,0.65*shore_risk);
		SPECULAR*=mix(1.0,0.15,shore_risk);
	}
	// Direct-light normals are prefiltered separately from the optical rays.
	// Smooth world-anchored microfacets advect without frame-random noise.
	vec2 gp=pos+world_origin;
	vec2 drift=wave_wind_filtered*clock*0.018;
	float aa=1.0-smoothstep(0.016,0.065,footprint);
	vec2 micro=vec2(noise2((gp-drift)*8.3),noise2((gp+drift*0.7)*9.7+vec2(13.2,4.8)))-0.5;
	float local_wet=smoothstep(0.025,0.14,depth)*(1.0-shore_risk);
	glint_normal=normalize(mix(coarse_normal,NORMAL,0.62));
	glint_micro=mat3(VIEW_MATRIX)*vec3(micro.x,0.0,micro.y)*0.13*aa*local_wet;
	glint_roughness=sqrt(0.36*0.36+0.055*(1.0-aa));
	glint_resolved=(1.0-smoothstep(0.025,0.095,footprint))*local_wet*(1.0-0.65*agitation);
	if(projected_caustics){
		caustic_direct=background*transmission*caustic*(1.0-f)*(1.0-foam);
		caustic_debug_gain=caustic;
	}
	direct_glint_mask=smoothstep(0.008,0.055,depth)*(1.0-0.8*shore_risk)*(1.0-foam);
	direct_legacy_spec=SPECULAR;
	ALPHA=cover;
	if(optical_debug>0){
		ALBEDO=vec3(0.0);
		SPECULAR=0.0;
		EMISSION=optical_debug==42?vec3(actor_foam*2.0,actor_foam*2.0,0.0):optical_debug==41?vec3(0.0,actor_trail.z*3.0,0.0):optical_debug==40?(raised_hit?vec3(edge_confidence,0.0,1.0):vec3(0.0)):optical_debug==39?(raised_hit?vec3(refract_ok*object_confidence,tangent_valid?0.0:1.0,1.0):vec3(0.0)):optical_debug==38?(raised_hit?(refract_ok>0.5?vec3(1.0,0.0,0.0):vec3(0.0,0.0,1.0)):(refract_ok>0.5?vec3(0.0,1.0,0.0):vec3(0.0))):optical_debug==36?vec3(0.0):optical_debug==37?vec3(caustic*5.0):optical_debug==34?volume_scatter:optical_debug==35?transmitted:optical_debug==32?vec3(clamp(vec2(0.5)+spectral*2.0,vec2(0.0),vec2(1.0)),depth>0.14&&shore_risk<0.15?1.0:0.0):optical_debug==31?vec3(abs(spectral.x)*5.0,abs(spectral.y)*5.0,0.0):optical_debug==30?reflected_radiance:optical_debug==28?vec3(clamp(warp_pixels/15.0,0.0,1.0),planar_weight,hit.z):optical_debug==29?vec3(clamp(lod/4.0,0.0,1.0),reflection_roughness,agitation):optical_debug==27?vec3(refract_distance/24.0,refract_ok,0.0):optical_debug==26?vec3(max(reflected_displacement,0.0)*100.0,0.0,max(-reflected_displacement,0.0)*100.0):optical_debug==25?vec3(max(rain_displacement,0.0)*125.0,0.0,max(-rain_displacement,0.0)*125.0):optical_debug==24?vec3(max(contact_displacement,0.0)*65.0,0.0,max(-contact_displacement,0.0)*65.0):optical_debug==23?vec3(clamp(0.5+(world.y-s.b-s.r)*20.0,0.0,1.0)):optical_debug==22?vec3(max(geometric_offset,0.0)*50.0,0.0,max(-geometric_offset,0.0)*50.0):optical_debug==21?vec3(foam*5.0,0.0,0.0):optical_debug==19?vec3(bank_foam*6.0,0.0,bank_foam*6.0):optical_debug==20?vec3(0.0,filament,filament):optical_debug==17?vec3(0.0,wake,0.0):optical_debug==18?vec3(wake_foam*8.0,wake_foam*8.0,0.0):optical_debug==16?vec3(cover,0.0,cover):optical_debug==15?vec3(shore_risk):optical_debug==14?transmission:optical_debug==13?sky_color:optical_debug==11?vec3(f):optical_debug==12?vec3(agitation):optical_debug==10?(planar_weight>0.08?vec3(1.0,0.0,1.0):vec3(0.0)):optical_debug==9?(steps==24?vec3(1.0,0.0,0.0):(steps==12?vec3(0.0,1.0,0.0):vec3(0.0,0.0,1.0))):optical_debug==8?(caustic>0.009?vec3(0.0,1.0,1.0):vec3(0.0)):optical_debug==7?(length(reflected_normal)>0.002?vec3(0.0,1.0,0.0):vec3(0.0)):optical_debug==5?(foam>0.015?vec3(1.0,0.5,0.0):vec3(0.0)):optical_debug==6?(sediment>0.03?vec3(0.0,0.0,1.0):vec3(0.0)):optical_debug==4?(length(contact_normal)>0.004?vec3(0.0,1.0,0.0):vec3(0.0)):optical_debug==3?(length(impact)>0.006?vec3(1.0,1.0,0.0):vec3(0.0)):optical_debug==1?(hit.z>0.08?vec3(1.0,0.0,1.0):vec3(0.0)):(refract_ok>0.5?vec3(0.0,1.0,1.0):vec3(0.0));
		ALPHA=1.0;
		direct_legacy_spec=0.0;
		if(optical_debug==33){EMISSION=vec3(0.0);}
		else{direct_glint_mask=0.0;}
	}
}

// Direct light is evaluated with Godot's actual per-light shadow attenuation.
// The sky fallback no longer contains a second, unshadowed solar/lunar lobe.
float water_direct_brdf(vec3 n,vec3 l,vec3 v,vec3 h,float r,float f0){
	float nl=max(dot(n,l),0.0);
	float nv=max(dot(n,v),0.001);
	float nh=max(dot(n,h),0.0);
	float vh=max(dot(v,h),0.0);
	float a2=pow(r,4.0);
	float denom=nh*nh*(a2-1.0)+1.0;
	float D=a2/max(3.14159265*denom*denom,0.000001);
	float gv=nl*sqrt(nv*nv*(1.0-a2)+a2);
	float gl=nv*sqrt(nl*nl*(1.0-a2)+a2);
	float visibility=0.5/max(gv+gl,0.0001);
	float F=f0+(1.0-f0)*pow(1.0-vh,5.0);
	return D*visibility*F*nl;
}
void light(){
	// Shadow attenuation is evaluated at the water surface, not at the bed.
	// This is a bounded positive focusing term, not an energy-conserving caustic solver.
	if(projected_caustics&&LIGHT_IS_DIRECTIONAL&&(optical_debug==0||optical_debug==36)){
		vec3 lw=normalize(mat3(INV_VIEW_MATRIX)*LIGHT);
		float match_sun=sky_reflection_enabled?smoothstep(0.97,0.999,dot(lw,sky_sun_direction)):1.0;
		float strength=match_sun*max(lw.y,0.0)*ATTENUATION;
		vec3 irradiance=clamp(LIGHT_COLOR/3.14159265,vec3(0.0),vec3(1.0));
		vec3 contribution=optical_debug==36?vec3(caustic_debug_gain*5.0):caustic_direct;
		SPECULAR_LIGHT+=contribution*strength*irradiance;
	}
	float nl=max(dot(NORMAL,LIGHT),0.0);
	float nv=max(dot(NORMAL,VIEW),0.001);
	vec3 half_vector=normalize(LIGHT+VIEW);
	float nh=max(dot(NORMAL,half_vector),0.0);
	float vh=max(dot(VIEW,half_vector),0.0);
	// Foam remains the only diffuse albedo. Burley diffuse factor.
	float fd90=0.5+2.0*ROUGHNESS*vh*vh;
	float fd=(1.0+(fd90-1.0)*pow(1.0-nl,5.0))*(1.0+(fd90-1.0)*pow(1.0-nv,5.0));
	DIFFUSE_LIGHT+=LIGHT_COLOR*(ATTENUATION*nl*fd/3.14159265);
	float f0=0.16*direct_legacy_spec*direct_legacy_spec;
	float r=max(ROUGHNESS,0.04);
	float mask=1.0;
	if(sky_reflection_enabled&&shadowed_glints){
		f0=0.02037;
		r=max(ROUGHNESS,0.36);
		mask=LIGHT_IS_DIRECTIONAL?direct_glint_mask:0.0;
	}else if(direct_legacy_spec<=0.0){
		mask=0.0;
	}
	if(optical_debug>0&&optical_debug!=33){mask=0.0;}
	if(mask>0.0&&nl>0.0){
		float a2=pow(r,4.0);
		float denom=nh*nh*(a2-1.0)+1.0;
		float D=a2/max(3.14159265*denom*denom,0.000001);
		float gv=nl*sqrt(nv*nv*(1.0-a2)+a2);
		float gl=nv*sqrt(nl*nl*(1.0-a2)+a2);
		float visibility=0.5/max(gv+gl,0.0001);
		float F=f0+(1.0-f0)*pow(1.0-vh,5.0);
		float brdf=D*visibility*F*nl;
		// Soft bound on unresolved peaks to avoid singular-looking sparks.
		float response=(sky_reflection_enabled&&shadowed_glints)?brdf/(1.0+brdf/0.065):brdf;
		if(sky_reflection_enabled&&shadowed_glints&&granular_glints){
			// Two symmetric facets preserve the mean normal instead of adding
			// a single noisy, high-frequency glint. Unresolved facets broaden.
			float gr=max(r,glint_roughness);
			float a=water_direct_brdf(normalize(glint_normal+glint_micro),LIGHT,VIEW,half_vector,gr,f0);
			float b=water_direct_brdf(normalize(glint_normal-glint_micro),LIGHT,VIEW,half_vector,gr,f0);
			float filtered=0.5*(a+b);
			response=filtered/(1.0+filtered/0.018);
			if(defined_glints){
				// Mix a narrower resolved crest lobe with the stable broad response.
				// The core is attenuated as the footprint grows and at wet margins.
				float core_r=max(0.24,ROUGHNESS);
				float core=water_direct_brdf(normalize(mix(glint_normal,NORMAL,0.72)),LIGHT,VIEW,half_vector,core_r,f0);
				float bounded=core/(1.0+core/0.029);
				response=mix(response,bounded,0.30*glint_resolved);
			}
		}
		SPECULAR_LIGHT+=LIGHT_COLOR*ATTENUATION*response*mask;
	}
}
