shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
uniform sampler2D state_field : filter_linear, repeat_disable;
uniform vec2 field_origin;
uniform vec2 field_extent;
uniform float rain_mm_h=0.0;
uniform float clock=0.0;
uniform vec2 wind_m_s=vec2(0.0);
uniform int diagnostic=0;
uniform bool crown_splashes=true;
uniform bool optical_splashes=true;
uniform bool natural_fall=true;
uniform bool storm_visibility=true;
uniform bool low_light_rain=true;
uniform bool fast_inactive_rain=false;
uniform bool rain_shelter=true;
uniform sampler2D shelter_field : filter_nearest, repeat_disable;
varying flat float canopy_drip;
uniform vec3 splash_light_dir=vec3(0.4,0.8,0.4);
uniform vec3 splash_light_color=vec3(1.0);
uniform vec3 splash_ambient=vec3(0.45);
varying flat float splash_seed;
varying flat float wet_impact;
varying flat float sheet;
varying flat float kind;
varying flat float opacity;
varying flat float age;
varying flat float streak_variant;

vec4 shelter_at(vec2 p){
	vec2 uv=(p-field_origin)/field_extent;
	if(any(lessThan(uv,vec2(0.0)))||any(greaterThanEqual(uv,vec2(1.0)))){return vec4(0.0);}
	return textureLod(shelter_field,uv,0.0);
}
void vertex() {
	vec4 data=INSTANCE_CUSTOM;
	kind=data.b*2.0;
	splash_seed=data.r;
	sheet=UV2.x;
	vec3 anchor=MODEL_MATRIX[3].xyz;
	vec2 fuv=(anchor.xz-field_origin)/field_extent;
	float rate=sqrt(clamp(rain_mm_h/180.0,0.0,1.0));
	float edge=min(min(fuv.x,1.0-fuv.x)*field_extent.x,min(fuv.y,1.0-fuv.y)*field_extent.y);
	float active=step(data.g,rate)*smoothstep(0.0,1.5,edge);
	active*=step(0.001,rain_mm_h);
	// A zero-active instance cannot contribute in any diagnostic or optical mode.
	if(fast_inactive_rain&&active==0.0){opacity=0.0; VERTEX=vec3(0.0);}else{
	vec4 s=textureLod(state_field,fuv,0.0);
	wet_impact=smoothstep(0.002,0.025,s.r)*(1.0-step(0.5,s.a));
	// Both the falling drop and its paired impact use the same fixed seed.
	// Never change the period with rain intensity: that would reset phase.
	streak_variant=fract(data.r*13.713+data.g*7.191);
	float period=kind>1.5?1.1:1.65;
	if(natural_fall&&kind<1.5){period=mix(1.15,2.05,streak_variant);}
	age=fract(clock/period+data.r);
	float ground=max(anchor.y,s.b+s.r);
	vec4 cover=rain_shelter?shelter_at(anchor.xz):vec4(0.0);
	float shelter_seed=fract(data.r*37.23+data.g*19.17);
	bool intercepted=kind<1.5&&cover.b>0.0&&shelter_seed<cover.b;
	// Porous canopy: a deterministic subset of intercepted drops reappears
	// beneath the leaves as slower-looking drips, with the original impact phase.
	bool drip=intercepted&&cover.a<0.5&&fract(shelter_seed*13.71)<0.34&&cover.r>ground+0.1;
	canopy_drip=0.0;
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
		if(natural_fall&&kind<0.5){
			float size_seed=fract(data.r*29.17+data.g*3.67);
			float length_m=mix(0.13,0.39,size_seed);
			float width_m=mix(0.008,0.023,pow(size_seed,1.4));
			// Continuous spatial gusts, bounded relative to the mean wind.
			vec2 wind=wind_m_s;
			float gust=0.82+0.18*sin(dot(anchor.xz,vec2(0.37,0.21))-clock*0.91);
			vec2 crosswind=vec2(-wind.y,wind.x);
			vec2 velocity=wind*gust+crosswind*(0.12*sin(dot(anchor.xz,vec2(-0.19,0.33))+clock*0.67));
			float vertical_speed=height/period;
			float y=max(0.0,fall+q.y*length_m);
			offset=right*q.x*width_m+vec3(0.0,y,0.0);
			vec2 drift=velocity/max(vertical_speed,0.1)*0.65;
			drift*=min(1.0,2.8/max(length(drift),0.001));
			offset.xz-=drift*y;
			opacity=active*mix(0.14,0.34,size_seed)*smoothstep(0.0,0.055,age)*(1.0-smoothstep(0.94,1.0,age));
		}
	}else{
		float t=clamp(age/0.24,0.0,1.0);
		age=t;
		float radius=0.025+0.14*t;
		offset=vec3(q.x*radius*2.0,0.008,q.y*radius*2.0);
		opacity=active*0.36*(1.0-t)*smoothstep(0.0,0.14,t);
		if(sheet>0.5&&crown_splashes&&wet_impact>0.0){
			// Vertical camera-facing sheet, anchored to the same falling drop.
			vec3 right=normalize(vec3(INV_VIEW_MATRIX[0].x,0.0,INV_VIEW_MATRIX[0].z));
			offset=right*q.x*0.38+vec3(0.0,(q.y+0.5)*0.23+0.003,0.0);
			opacity=active*wet_impact*0.62*(1.0-smoothstep(0.72,1.0,t))*smoothstep(0.0,0.05,t);
		}
	}
	if(rain_shelter&&kind<0.5){
		// Classify the centre of the streak (not its individual corners).
		float fall=8.0*(1.0-age);
		vec2 drift=wind_m_s*0.16;
		if(natural_fall){
			float gust=0.82+0.18*sin(dot(anchor.xz,vec2(0.37,0.21))-clock*0.91);
			vec2 crosswind=vec2(-wind_m_s.y,wind_m_s.x);
			drift=(wind_m_s*gust+crosswind*(0.12*sin(dot(anchor.xz,vec2(-0.19,0.33))+clock*0.67)))*period/8.0*0.65;
			drift*=min(1.0,2.8/max(length(drift),0.001));
		}
		vec4 here=shelter_at(anchor.xz-drift*fall);
		float y=ground+fall;
		if(here.b>0.0&&y<here.g&&shelter_seed<here.b){
			opacity=0.0;
		}
		if(intercepted&&y<cover.g){
			opacity=0.0;
			if(drip&&y<cover.r){
				canopy_drip=1.0;
				float gap=cover.r-ground;
				float drip_fade=smoothstep(0.0,0.18,gap-fall);
				offset.xz+=drift*max(0.0,fall+q.y*(natural_fall?mix(0.13,0.39,fract(data.r*29.17+data.g*3.67)):mix(0.24,0.52,data.g)));
				offset.xz-=drift*0.12*fall;
				opacity=active*0.30*drip_fade*(1.0-smoothstep(0.94,1.0,age));
			}
		}
	}
	if(rain_shelter&&kind>0.5&&kind<1.5&&intercepted&&!drip){opacity=0.0;}
	if(sheet>0.5&&(!crown_splashes||kind<0.5||kind>1.5||wet_impact<=0.0)){
		offset=vec3(0.0);
		opacity=0.0;
	}
	VERTEX=vec3(0.0,ground-anchor.y,0.0)+offset;
	}
}
void fragment(){
	if(opacity<0.002){discard;}
	vec2 q=UV*2.0-1.0;
	float shape;
	float droplets=0.0;
	float optical_glint=0.0;
	bool crown=sheet>0.5&&crown_splashes&&kind>0.5&&kind<1.5&&wet_impact>0.0;
	vec3 tint=vec3(0.63,0.72,0.80);
	if(kind>0.5&&kind<1.5){
		float r=length(q);
		float band=(r-0.77)*13.0;
		float ring=exp(-band*band);
		float core=exp(-r*r*16.0)*(1.0-age);
		float directional=0.22+0.78*smoothstep(-0.35,0.7,dot(normalize(q+vec2(0.0001)),vec2(0.6,-0.8)));
		shape=max(ring*directional,core*0.8);
		if(crown){
			// Short expanding crown and five airborne droplet impostors.
			vec2 p=vec2(q.x*0.19,(1.0-q.y)*0.115);
			float time=age*(natural_fall?0.24*mix(1.15,2.05,streak_variant):0.396);
			float radius=0.015+age*0.105;
			float crown_height=0.038*sin(3.14159265*clamp(age*1.8,0.0,1.0));
			float profile=crown_height*sqrt(max(0.0,1.0-pow(p.x/max(radius,0.001),2.0)));
			float thickness=max(0.003,fwidth(p.y));
			float arc=(1.0-smoothstep(thickness,thickness*2.0,abs(p.y-profile)))*(1.0-smoothstep(radius*0.85,radius,abs(p.x)));
			arc*=1.0-smoothstep(0.42,0.72,age);
			vec3 highlight=vec3(0.0);
			float impact_energy=optical_splashes?mix(0.55,1.0,smoothstep(5.0,180.0,rain_mm_h)):1.0;
			for(int i=0;i<5;i++){
				float seed=fract(splash_seed*19.17+float(i)*0.618034);
				float angle=6.2831853*seed;
				float vy=mix(0.62,1.05,fract(seed*7.31))*impact_energy;
				float vx=cos(angle)*mix(0.25,0.62,seed)*impact_energy;
				vec2 center=vec2(vx*time,vy*time-4.905*time*time);
				if(center.y<=0.003){continue;}
				float size=mix(0.0045,0.009,seed)*(1.0-0.35*age)*mix(0.7,1.0,impact_energy);
				vec2 rel=p-center;
				float dist=length(rel);
				float aa=max(fwidth(dist),0.001);
				float dot_shape=1.0-smoothstep(max(0.0,size-aa),size+aa,dist);
				droplets=max(droplets,dot_shape);
				vec3 local_n=normalize(vec3(rel/max(size,0.001),sqrt(max(0.05,1.0-dot(rel,rel)/max(size*size,0.000001)))));
				vec3 n=normalize(INV_VIEW_MATRIX[0].xyz*local_n.x+vec3(0,1,0)*local_n.y+INV_VIEW_MATRIX[2].xyz*local_n.z);
				float lit=max(dot(n,splash_light_dir),0.0);
				vec3 half_dir=normalize(splash_light_dir+INV_VIEW_MATRIX[2].xyz);
				float glint=pow(max(dot(n,half_dir),0.0),24.0);
				if(optical_splashes){
					// Sphere normal in the actual vertical sheet basis. Approximate
					// dielectric reflection; transmitted background comes from blending.
					vec3 right=normalize(vec3(INV_VIEW_MATRIX[0].x,0.0,INV_VIEW_MATRIX[0].z));
					vec3 front=normalize(cross(right,vec3(0,1,0)));
					if(dot(front,INV_VIEW_MATRIX[2].xyz)<0.0){front=-front;}
					n=normalize(right*local_n.x+vec3(0,1,0)*local_n.y+front*local_n.z);
					float nv=clamp(dot(n,INV_VIEW_MATRIX[2].xyz),0.0,1.0);
					float fresnel=0.0204+0.9796*pow(1.0-nv,5.0);
					float ndh=max(dot(n,half_dir),0.0);
					float spec=pow(ndh,48.0)*max(dot(n,splash_light_dir),0.0);
					optical_glint=max(optical_glint,dot_shape*spec);
					highlight=max(highlight,dot_shape*(splash_ambient*(0.08+0.60*fresnel)+splash_light_color*(0.08*max(dot(n,splash_light_dir),0.0)+spec*1.4)));
				}else{
					highlight=max(highlight,dot_shape*(splash_ambient*0.62+splash_light_color*(lit*0.28+glint*0.7)));
				}
			}
			shape=max(arc*0.75,droplets);
			vec3 lighting=clamp(max(highlight,splash_ambient*arc*0.6)/max(shape,0.001),vec3(0.0),vec3(1.0));
			// A dark droplet is nearly transparent, not an opaque black mark.
			float brightness=max(max(lighting.r,lighting.g),lighting.b);
			tint=mix(vec3(0.58,0.68,0.77),vec3(1.0),brightness);
			shape*=0.08+0.92*brightness;
			if(optical_splashes){
				// Preserve the light's hue instead of forcing every highlight to white.
				tint=mix(vec3(0.58,0.68,0.77),lighting/max(brightness,0.001),clamp(brightness*1.6,0.0,1.0));
				shape=max(arc*0.75,droplets)*clamp(brightness*1.15,0.0,1.0);
			}
		}
	}else{
		shape=exp(-q.x*q.x*2.5)*smoothstep(0.0,0.28,1.0-abs(q.y));
		if(natural_fall&&kind<0.5){
			// Taper the trailing end and avoid a hard, uniform white line.
			float taper=mix(0.46,1.0,smoothstep(-1.0,0.7,q.y));
			shape=exp(-q.x*q.x*3.8/(taper*taper))*smoothstep(0.0,0.25,1.0-abs(q.y))*mix(0.52,1.0,smoothstep(-0.8,0.6,q.y));
		}
	}
	if(optical_splashes&&!crown&&diagnostic==0){
		// Streaks and surface rings must not glow at night.
		vec3 illumination=splash_ambient*0.70+splash_light_color*0.28;
		float energy=max(max(illumination.r,illumination.g),illumination.b);
		tint*=mix(vec3(1.0),illumination/max(energy,0.001),0.55);
		float response=clamp(0.18+energy,0.18,1.0);
		if(low_light_rain){
			// No self-lit streaks or surface rings in complete darkness.
			response*=smoothstep(0.0,0.08,energy);
			if(kind<0.5&&natural_fall){
				// Recover a little contrast in dim, lit air, especially in gusts.
				// Keep the original daytime response and the same drop geometry.
				float dim=smoothstep(0.03,0.22,energy)*(1.0-smoothstep(0.42,0.80,energy));
				float gust=smoothstep(2.0,12.0,length(wind_m_s));
				response=min(1.0,response*(1.0+0.45*dim*mix(0.65,1.0,gust)));
			}
		}
		shape*=response;
	}
	if(diagnostic==6){
		if(kind<0.5||kind>1.5||sheet>0.5||shape<0.35){discard;}
		ALBEDO=vec3(1,0,1); ALPHA=1.0;
	}else if(diagnostic==5){
		if(kind<0.5&&sheet<0.5&&canopy_drip>0.5&&shape>0.35){
			ALBEDO=vec3(1,0,1); ALPHA=1.0;
		}else{discard;}
	}else if(diagnostic==4){
		if(kind>=0.5||sheet>0.5||shape<0.35){discard;}
		ALBEDO=vec3(1,0,1);
		ALPHA=1.0;
	}else if(diagnostic==3){
		if(!crown||optical_glint<0.03){discard;}
		ALBEDO=vec3(1,0,1);
		ALPHA=1.0;
	}else if(diagnostic==2){
		if(!crown||droplets<0.25){discard;}
		ALBEDO=vec3(1,0,1);
		ALPHA=1.0;
	}else if(diagnostic>0){
		if(shape<0.35){discard;}
		ALBEDO=kind<0.5?vec3(1,0,1):(kind<1.5?vec3(0,1,1):vec3(1,1,0));
		ALPHA=1.0;
	}else{
		ALBEDO=tint;
		// The bounded instance pool is already fully active at 180 mm/h.
		// In stronger storms, increase optical coverage without reseeding
		// droplets, changing impact timing or expanding the shelter geometry.
		float storm=storm_visibility?smoothstep(180.0,500.0,rain_mm_h):0.0;
		float gain=kind<0.5?mix(1.0,1.65,storm):(kind<1.5?mix(1.0,1.28,storm):mix(1.0,1.20,storm));
		ALPHA=clamp(shape*opacity*gain,0.0,0.92);
	}
}
