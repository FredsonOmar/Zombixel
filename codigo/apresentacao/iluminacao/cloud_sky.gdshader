shader_type sky;
uniform sampler2D cloud_density : repeat_enable, filter_linear_mipmap;
uniform vec4 sky_top : source_color;
uniform vec4 sky_horizon : source_color;
uniform vec4 ground_bottom : source_color;
uniform vec4 ground_horizon : source_color;
uniform float sky_curve = 0.18;
uniform float ground_curve = 0.25;
uniform float radiance_energy = 1.0;
uniform vec3 sun_dir = vec3(0,1,0);
uniform vec4 sun_color : source_color = vec4(1.0);
uniform float sun_energy = 1.0;
uniform float sun_angle = 0.087;
uniform vec2 cloud_offset;
uniform float cloud_scale = 0.032;
uniform float cloud_threshold = 0.67;
uniform float cloud_height = 36.0;
uniform vec3 observer;
uniform float cloud_visibility = 1.0;
uniform bool cloud_volume_enabled = false;
uniform bool cloud_volume_detail_enabled = false;
uniform bool cloud_dense_optimization = false;
uniform sampler3D cloud_noise_3d : repeat_enable, filter_linear;
uniform float cloud_volume_erosion = 0.11;
uniform float cloud_volume_thickness = 6.0;
uniform float cloud_volume_extinction = 0.45;
uniform float storm_strength = 0.0;
uniform float night_weight = 0.0;
uniform vec3 moon_dir = vec3(0,1,0);
uniform vec4 moon_color : source_color = vec4(0.57,0.69,0.83,1.0);
uniform float moon_sky_energy = 0.0;
uniform float moon_disc_energy = 0.9;
uniform float star_intensity = 0.65;
uniform bool celestial_enabled = false;
uniform float lunar_phase = 0.5;
uniform float lunar_rise = 0.0;
uniform float lunar_illumination = 1.0;
uniform float stellar_rotation = 0.0;
uniform float galactic_band_intensity = 0.12;

vec3 celestial_direction(vec3 d) {
	vec3 axis = normalize(vec3(0.0,0.42,0.91));
	float c = cos(stellar_rotation), s = sin(stellar_rotation);
	return d*c + cross(axis,d)*s + axis*dot(axis,d)*(1.0-c);
}
float lunar_terminator(vec3 d) {
	vec3 right = normalize(cross(vec3(0,1,0),moon_dir));
	vec3 up = cross(moon_dir,right);
	vec2 q = vec2(dot(d,right),dot(d,up))/0.0055;
	float z = sqrt(max(0.0,1.0-dot(q,q)));
	vec3 surface = vec3(q,z);
	vec3 phase_light = vec3(sin(TAU*lunar_phase),0.0,-cos(TAU*lunar_phase));
	return smoothstep(-0.045,0.045,dot(surface,phase_light));
}
vec3 galactic_band(vec3 d) {
	vec3 normal = normalize(vec3(0.35,0.82,-0.44));
	float latitude = abs(dot(d,normal));
	float band = exp(-latitude*latitude*48.0);
	vec2 uv = vec2(atan(d.z,d.x)/TAU+0.5,asin(clamp(d.y,-1.0,1.0))/PI+0.5);
	float structure = textureLod(cloud_density,uv*vec2(3.0,2.0),0.0).r;
	float dust = textureLod(cloud_density,uv*vec2(8.0,5.0)+0.37,0.0).r;
	float knots = smoothstep(0.28,0.8,structure);
	return vec3(0.27,0.34,0.43)*band*knots*mix(0.3,1.0,dust);
}

// A deterministic angular star field, no time-dependent flicker.
float star_hash(vec2 cell) {
	vec3 p = fract(vec3(cell.xyx) * 0.1031);
	p += dot(p,p.yzx+33.33);
	return fract((p.x+p.y)*p.z);
}
vec3 stars(vec3 d) {
	vec2 uv = vec2(atan(d.z,d.x)/TAU+0.5,asin(clamp(d.y,-1.0,1.0))/PI+0.5);
	vec2 grid = uv*vec2(480.0,240.0);
	vec2 cell = floor(grid);
	vec2 local = fract(grid);
	float seed = star_hash(cell);
	if (seed < 0.975) { return vec3(0.0); }
	vec2 center = vec2(0.25)+vec2(star_hash(cell+17.4),star_hash(cell+39.7))*0.5;
	float radius = mix(0.075,0.23,pow((seed-0.975)/0.025,3.0));
	float spot = 1.0-smoothstep(radius*0.25,radius,length(local-center));
	vec3 tint = mix(vec3(0.65,0.78,1.0),vec3(1.0,0.85,0.67),star_hash(cell+7.3));
	return tint*spot*mix(0.13,1.0,pow((seed-0.975)/0.025,4.0))*(celestial_enabled ? 1.0 : smoothstep(0.06,0.24,d.y));
}

// Shared weather map provides the horizontal footprint. The vertical envelope
// and displaced fine detail create a bounded density field within the layer.
float volume_density(vec3 p, float height_fraction) {
	vec2 uv = (p.xz + cloud_offset) * (cloud_scale / 16.0);
	float weather = textureLod(cloud_density, uv, 0.0).r;
	float detail = 0.5;
	if (!cloud_volume_detail_enabled) { detail = textureLod(cloud_density, uv * 3.1 + vec2(0.31,0.67) + height_fraction * vec2(0.09,-0.07), 0.0).r; }
	float envelope = smoothstep(0.0,0.23,height_fraction) * (1.0-smoothstep(0.62,1.0,height_fraction));
	float shape = smoothstep(cloud_threshold-0.055, min(cloud_threshold+0.13,1.0), weather + (detail-0.5)*0.055);
	if (cloud_volume_detail_enabled) {
		vec3 q = vec3((p.xz + cloud_offset) * 0.065, height_fraction * 0.65);
		float fine = textureLod(cloud_noise_3d,q,0.0).r;
		float coarse = textureLod(cloud_noise_3d,q*0.47+vec3(0.13,0.47,0.29),0.0).r;
		float erosion = (0.58-fine)*cloud_volume_erosion;
		shape = smoothstep(cloud_threshold-0.055, min(cloud_threshold+0.13,1.0), weather + (coarse-0.5)*0.085 - erosion);
		float summit = mix(0.65,1.0,clamp(coarse*1.6,0.0,1.0));
		envelope = smoothstep(0.0,0.19,height_fraction)*(1.0-smoothstep(summit-0.28,summit,height_fraction));
	}
	return shape * envelope;
}

vec3 integrate_cloud(vec3 background, vec3 d) {
	float bottom = cloud_height - cloud_volume_thickness * 0.5;
	float top = cloud_height + cloud_volume_thickness * 0.5;
	float begin = max(0.0,(bottom-observer.y)/d.y);
	float end = (top-observer.y)/d.y;
	if (end <= begin) {
		return background;
	}
	// Bound the optical path at grazing angles and fade into horizon haze.
	float distance_in_layer = min(end-begin,cloud_volume_thickness*9.0);
	int steps = cloud_volume_detail_enabled ? 12 : 8;
	if (cloud_volume_detail_enabled && cloud_dense_optimization) { steps = 10; }
	float step_size = distance_in_layer / float(steps);
	float transmittance = 1.0;
	vec3 scattered = vec3(0.0);
	vec3 light_dir = night_weight > 0.0 ? moon_dir : sun_dir;
	vec3 light_color = night_weight > 0.0 ? moon_color.rgb : sun_color.rgb;
	float light_energy = night_weight > 0.0 ? moon_sky_energy : sun_energy;
	float mu = clamp(dot(d,light_dir),-1.0,1.0);
	// Broad forward scattering lobe, not a full multiple-scattering model.
	float forward_lobe = pow(max(0.0,mu),12.0);
	for (int i=0;i<12;i++) {
		if (i >= steps) { break; }
		vec3 p = observer + d * (begin + (float(i)+0.5)*step_size);
		float h = clamp((p.y-bottom)/cloud_volume_thickness,0.0,1.0);
		float rho = volume_density(p,h);
		if (rho > 0.002) {
			float light_t = 1.0;
			if (cloud_volume_detail_enabled) {
				float light_path = min(max(0.0,(top-p.y)/max(light_dir.y,0.08)),cloud_volume_thickness*4.0);
				int light_steps = (cloud_dense_optimization) ? 2 : 3;
				float light_step = light_path / float(light_steps);
				float optical_depth = 0.0;
				for (int j=0;j<3;j++) {
					if (j >= light_steps) { break; }
					vec3 lp = p + light_dir * ((float(j)+0.5)*light_step);
					optical_depth += volume_density(lp,clamp((lp.y-bottom)/cloud_volume_thickness,0.0,1.0))*light_step;
				}
				light_t = exp(-optical_depth*cloud_volume_extinction);
			} else {
				vec3 toward_sun = p + light_dir * cloud_volume_thickness * 0.55;
				float sh = clamp((toward_sun.y-bottom)/cloud_volume_thickness,0.0,1.0);
				float blocker = volume_density(toward_sun,sh);
				light_t = exp(-blocker*cloud_volume_extinction*cloud_volume_thickness*1.8);
			}
			vec3 ambient = mix(vec3(0.28,0.32,0.37),vec3(0.61,0.64,0.68),h);
			ambient *= mix(vec3(1.0),vec3(0.42,0.48,0.57),storm_strength*(1.0-0.55*h));
			ambient = mix(ambient, mix(vec3(0.012,0.017,0.026),vec3(0.035,0.046,0.060),h),night_weight);
			vec3 illumination = ambient + light_color * min(light_energy,2.5) * light_t * (0.15+0.25*forward_lobe);
			if (cloud_volume_detail_enabled) {
				float rim = pow(max(mu,0.0),32.0) * (1.0-rho) * light_t;
				illumination += light_color * min(light_energy,2.5) * rim * 0.22;
			}
			float segment_t = exp(-rho*cloud_volume_extinction*step_size);
			scattered += transmittance * (1.0-segment_t) * illumination;
			transmittance *= segment_t;
		}
		if (transmittance < 0.015) { break; }
	}
	float fade = smoothstep(0.015,0.12,d.y)*cloud_visibility;
	return mix(background,background*transmittance+scattered,fade);
}
void sky() {
	vec3 d = normalize(EYEDIR);
	float elevation = asin(clamp(abs(d.y),0.0,1.0)) / (PI * 0.5);
	float curve = d.y >= 0.0 ? sky_curve : ground_curve;
	float blend = 1.0 - pow(max(0.0,1.0-elevation),1.0/max(curve,0.001));
	vec3 col = d.y >= 0.0 ? mix(sky_horizon.rgb,sky_top.rgb,blend) : mix(ground_horizon.rgb,ground_bottom.rgb,blend);
	float angle = acos(clamp(dot(d,sun_dir),-1.0,1.0));
	float glow = (1.0 - smoothstep(0.00465,sun_angle,angle)) * (1.0-0.8*storm_strength);
	col += sun_color.rgb * sun_energy * glow;
	if (night_weight > 0.0 && d.y > 0.0) {
		float lunar_angle = acos(clamp(dot(d,moon_dir),-1.0,1.0));
		float disc = 1.0-smoothstep(0.0045,0.0065,lunar_angle);
		float halo = exp(-lunar_angle*32.0)*0.06;
		if (celestial_enabled) {
			float terminator = lunar_terminator(d)*smoothstep(0.0,0.004,lunar_illumination);
			// Surface brightness stays approximately constant; illuminated area changes.
			float rise = lunar_rise;
			col += moon_color.rgb * (disc*moon_disc_energy*terminator+halo*lunar_illumination) * night_weight * rise;
		} else {
			col += moon_color.rgb * (disc*moon_disc_energy+halo) * night_weight * clamp(moon_sky_energy/0.09,0.0,1.0);
		}
		// Tiny stars do not inject unstable high-frequency energy into the radiance map.
		if (!AT_CUBEMAP_PASS) {
			vec3 sd = celestial_enabled ? celestial_direction(d) : d;
			float glare = celestial_enabled ? lunar_illumination : 1.0;
			col += stars(sd)*star_intensity*night_weight*(1.0-0.7*glare*exp(-lunar_angle*6.0))*(1.0-disc)*smoothstep(0.01,0.10,d.y);
			if (celestial_enabled) {
				col += galactic_band(sd)*galactic_band_intensity*night_weight*smoothstep(0.02,0.25,d.y)*(1.0-0.65*lunar_illumination);
			}
		}
	}
	if (d.y > 0.015 && cloud_volume_enabled) {
		col = integrate_cloud(col,d);
	} else if (d.y > 0.015) {
		vec2 xz = observer.xz + d.xz * (max(0.1,cloud_height-observer.y)/max(d.y,0.015));
		float density = texture(cloud_density,(xz+cloud_offset)*(cloud_scale/16.0)).r;
		float coverage = smoothstep(cloud_threshold-0.065,cloud_threshold+0.065,density);
		coverage *= smoothstep(0.015,0.12,d.y)*cloud_visibility;
		float thickness = smoothstep(cloud_threshold-0.01, min(1.0,cloud_threshold+0.19),density);
		vec2 uv = (xz+cloud_offset)*(cloud_scale/16.0);
		float detail = texture(cloud_density,uv*3.0+vec2(0.29,0.57)).r;
		float toward_sun = texture(cloud_density,uv+sun_dir.xz*0.006).r;
		float relief = clamp((density-toward_sun)*1.8,-0.12,0.12);
		vec3 cloud_col = mix(vec3(0.66,0.69,0.73),vec3(0.48,0.51,0.55),thickness) * (0.92+detail*0.16+relief);
		cloud_col *= mix(vec3(1.0),sun_color.rgb,0.45);
		cloud_col = mix(cloud_col,vec3(0.015,0.022,0.034),night_weight);
		col = mix(col,cloud_col,coverage*0.94);
	}
	COLOR = col * radiance_energy;
}
