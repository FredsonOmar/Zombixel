shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// UV.x follows the longitudinal grain. All scan channels share the same UVs.
// Use the optional scan region to select a single board on individually modeled planks.
uniform sampler2D wood_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D wood_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D wood_roughness : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 wood_tint : source_color = vec4(1.0);
uniform vec2 uv_tiles = vec2(1.0);
uniform vec4 scan_region = vec4(0.0, 0.0, 1.0, 1.0);
uniform float normal_strength : hint_range(0.0, 1.0, 0.01) = 0.65;
group_uniforms Finish;
uniform float varnish : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float varnish_damage : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float paint_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float paint_damage : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform vec4 paint_color : source_color = vec4(0.30, 0.40, 0.35, 1.0);
group_uniforms Weathering;
uniform float dryness : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float splitting : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float rot_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float wetness : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float damp_history : hint_range(0.0, 1.0, 0.01) = 0.65;
group_uniforms Exposure;
uniform float fibre_detail : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float split_relief : hint_range(0.0, 0.006, 0.0005) = 0.0;
// Red vertex mask must be authored; leave disabled on unpainted meshes.
uniform float edge_damage : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float moss_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float runoff_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float exterior_exposure : hint_range(0.0, 1.0, 0.01) = 0.5;
group_uniforms FineWeathering;
uniform float split_irregularity : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float broken_fibres : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float fungus_amount : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float runoff_irregularity : hint_range(0.0, 1.0, 0.01) = 0.0;
uniform float solar_bleaching : hint_range(0.0, 1.0, 0.01) = 0.0;
group_uniforms;
varying vec3 local_at;

void vertex() {
	local_at = VERTEX;
}

float hash2(vec2 p) {
	return fract(sin(dot(p,vec2(127.1,311.7))) * 43758.5453);
}

float noise2(vec2 p, float footprint) {
	if (footprint >= 1.0) { return 0.5; }
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f*f*(3.0-2.0*f);
	float a = mix(hash2(i), hash2(i+vec2(1,0)), f.x);
	float b = mix(hash2(i+vec2(0,1)), hash2(i+vec2(1,1)), f.x);
	return mix(mix(a,b,f.y), 0.5, smoothstep(0.35,1.0,footprint));
}

void fragment() {
	vec2 p = UV * max(uv_tiles,vec2(0.001));
	vec2 region = max(scan_region.zw,vec2(0.001));
	vec2 dx = dFdx(p);
	vec2 dy = dFdy(p);
	vec2 sample_uv = scan_region.xy + fract(p) * region;
	vec3 raw = textureGrad(wood_color,sample_uv,dx*region,dy*region).rgb * wood_tint.rgb;
	vec3 base = raw;
	NORMAL_MAP = textureGrad(wood_normal,sample_uv,dx*region,dy*region).rgb;
	NORMAL_MAP_DEPTH = clamp(normal_strength,0.0,1.0);
	float rough = clamp(textureGrad(wood_roughness,sample_uv,dx*region,dy*region).r,0.30,1.0);
	float fp = max(length(dx),length(dy));
	float broad = noise2(p*3.4+vec2(23.0,5.0),fp*3.4);
	float fleck = noise2(p*23.0+vec2(71.0,4.0),fp*23.0);
	vec2 grain_scale = vec2(3.5,96.0);
	float gfp = max(length(dx*grain_scale),length(dy*grain_scale));
	float grain = noise2(p*grain_scale+vec2(13.0,42.0),gfp);
	float age = clamp(dryness,0.0,1.0);
	float exposed = clamp(rot_amount,0.0,1.0)*clamp(damp_history,0.0,1.0);
	float rot = exposed*smoothstep(0.35,0.77,broad*0.65+fleck*0.35);
	// UV-aligned, finite longitudinal splits. They do not duplicate scan joints.
	float line = abs(grain-0.5);
	float width = mix(0.013,0.035,age);
	float aa = clamp(gfp*0.08,0.002,0.08);
	float split = (1.0-smoothstep(width,width+aa,line))
		*smoothstep(0.48,0.76,broad)*clamp(splitting,0.0,1.0)
		*(1.0-smoothstep(0.32,0.95,gfp));
	if (split_irregularity > 0.0 && splitting > 0.0) {
		// Bend along grain and interrupt the contours with independent length gates.
		vec2 q = p*grain_scale;
		float bend = noise2(p*vec2(8.0,18.0)+vec2(17.0,92.0),fp*18.0);
		q.y += (bend-0.5)*1.65;
		float warped = noise2(q+vec2(13.0,42.0),gfp);
		float taper = noise2(p*vec2(13.0,36.0)+vec2(52.0,4.0),fp*36.0);
		float gap = noise2(p*vec2(17.0,48.0)+vec2(4.0,62.0),fp*48.0);
		float w = width*mix(0.35,0.95,taper);
		float irregular = (1.0-smoothstep(w,w+aa,abs(warped-0.5)))
			*smoothstep(0.43,0.72,broad)*smoothstep(0.28,0.63,gap)
			*clamp(splitting,0.0,1.0)*(1.0-smoothstep(0.32,0.95,gfp));
		split = mix(split,irregular,clamp(split_irregularity,0.0,1.0));
	}
	float gray = dot(base,vec3(0.2126,0.7152,0.0722));
	base = mix(base,vec3(gray)*1.12,age*0.66);
	base *= (1.0+age*(grain-0.5)*0.12)*(1.0-split*0.68);
	base *= mix(vec3(1.0),vec3(0.42,0.48,0.37),rot*0.80);
	rough = mix(rough,0.95,clamp(age*0.55+rot*0.4+split*0.45,0.0,1.0));
	float defect = broad*0.65+fleck*0.35;
	float coat = clamp(varnish,0.0,1.0)*(1.0-clamp(varnish_damage,0.0,1.0)*smoothstep(0.34,0.72,defect));
	float damage = clamp(paint_damage,0.0,1.0);
	float threshold = mix(0.84,0.38,damage);
	float edge = clamp(fwidth(defect)*0.8,0.015,0.13);
	float chips = smoothstep(threshold-edge,threshold+edge,defect)*smoothstep(0.0,0.24,damage);
	float paint = clamp(paint_amount,0.0,1.0)*(1.0-chips);
	base *= 1.0-coat*0.17;
	rough = mix(rough,0.19,coat*0.85);
	base = mix(base,paint_color.rgb*(1.0+(grain-0.5)*0.13),paint);
	rough = mix(rough,0.52,paint);
	NORMAL_MAP_DEPTH *= mix(1.0,0.54,max(coat,paint));
	// Moisture darkens exposed fibres more than intact coatings.
	float water = clamp(wetness,0.0,1.0)*mix(0.65,1.0,broad);
	float unsealed = (1.0-paint)*(1.0-coat);
	float extra_height = 0.0;
	float fibre = clamp(fibre_detail,0.0,1.0);
	float exposure = clamp(exterior_exposure,0.0,1.0);
	float history = clamp(damp_history,0.0,1.0);
	if (fibre > 0.0) {
		vec2 fibre_scale = vec2(7.0,180.0);
		float ffp = max(length(dx*fibre_scale),length(dy*fibre_scale));
		float resolved = 1.0-smoothstep(0.30,0.95,ffp);
		float strands = noise2(p*fibre_scale+vec2(82.0,16.0),ffp)-0.5;
		float weight = fibre*unsealed*resolved*mix(0.45,1.0,age);
		base *= 1.0+strands*weight*0.32;
		rough = clamp(rough+strands*weight*0.14,0.08,1.0);
		extra_height += strands*weight*0.0012;
	}
	if (edge_damage > 0.0) {
		float mask = clamp(COLOR.r,0.0,1.0)*clamp(edge_damage,0.0,1.0);
		float splinter = mask*smoothstep(0.25,0.75,fleck*0.55+grain*0.45);
		// Reveal the uncoated scan under worn paint; keep the original grain.
		base = mix(base,raw*mix(1.06,0.72,splinter),splinter);
		unsealed = mix(unsealed,1.0,splinter);
		rough = mix(rough,0.96,splinter);
		extra_height -= splinter*0.0022;
	}
	if (broken_fibres > 0.0) {
		vec2 fibre_uv = p*vec2(22.0,125.0);
		float ffp = max(length(dx*vec2(22.0,125.0)),length(dy*vec2(22.0,125.0)));
		float filament = noise2(fibre_uv+vec2(42.0,19.0),ffp);
		float damage_zone = max(split*0.9,clamp(edge_damage,0.0,1.0)*clamp(COLOR.r,0.0,1.0));
		float broken = smoothstep(0.53,0.81,filament)*damage_zone
			*clamp(broken_fibres,0.0,1.0)*(1.0-smoothstep(0.35,1.0,ffp));
		base = mix(base,raw*1.18,broken*0.85);
		rough = mix(rough,0.97,broken);
		extra_height += broken*0.002;
	}
	if (solar_bleaching > 0.0) {
		float sun = clamp(solar_bleaching,0.0,1.0)*exposure*mix(0.65,1.0,broad);
		float luma = dot(base,vec3(0.2126,0.7152,0.0722));
		base = mix(base,vec3(luma)*1.18+vec3(0.018),sun*0.68);
		rough = mix(rough,0.86,sun*0.45);
	}
	if (fungus_amount > 0.0) {
		// Dark speckles and diffuse colonies, separate from green moss.
		float spores = noise2(p*63.0+vec2(71.0,37.0),fp*63.0);
		float colony = noise2(p*9.0+vec2(84.0,22.0),fp*9.0);
		float habitat = smoothstep(0.39,0.70,broad*0.65+colony*0.35+rot*0.12);
		float fungus = clamp(fungus_amount,0.0,1.0)*history*habitat
			*mix(0.30,1.0,smoothstep(0.42,0.74,spores))*mix(0.55,1.0,unsealed);
		base = mix(base,base*vec3(0.27,0.29,0.31),fungus*0.9);
		rough = mix(rough,0.92,fungus);
		extra_height += fungus*(spores-0.5)*0.0007;
	}
	if (moss_amount > 0.0) {
		float habitat = smoothstep(0.43,0.76,broad*0.72+fleck*0.28+rot*0.12);
		float moss = clamp(moss_amount,0.0,1.0)*history*habitat
			*mix(0.45,1.0,exposure)*mix(0.4,1.0,unsealed);
		vec3 moss_color = mix(vec3(0.105,0.14,0.055),vec3(0.23,0.28,0.105),fleck);
		base = mix(base,moss_color,moss*0.83);
		rough = mix(rough,0.97,moss);
		extra_height += moss*(0.25+fleck*0.75)*0.002;
	}
	if (runoff_amount > 0.0) {
		// Local Y points up: elongated stains are static, not flowing water.
		vec2 flow_uv = vec2(local_at.x+local_at.z*0.71,local_at.y)*vec2(27.0,2.4);
		float flow_fp = max(length(dFdx(flow_uv)),length(dFdy(flow_uv)));
		if (runoff_irregularity > 0.0) {
			float twist = noise2(flow_uv*vec2(0.19,1.4)+vec2(9.0,63.0),flow_fp*1.4);
			flow_uv.x += (twist-0.5)*2.2*clamp(runoff_irregularity,0.0,1.0);
		}
		float streak = noise2(flow_uv+vec2(45.0,21.0),flow_fp);
		float source = noise2(flow_uv+vec2(45.0,21.8),flow_fp);
		float stain = clamp(runoff_amount,0.0,1.0)*history*exposure
			*smoothstep(0.46,0.78,streak)*smoothstep(0.28,0.68,source);
		if (runoff_irregularity > 0.0) {
			float interruption = noise2(flow_uv*vec2(0.32,2.1)+vec2(62.0,7.0),flow_fp*2.1);
			stain *= mix(1.0,smoothstep(0.19,0.69,interruption),clamp(runoff_irregularity,0.0,1.0));
		}
		base *= mix(vec3(1.0),vec3(0.47,0.49,0.40),stain*0.75);
		rough = mix(rough,0.89,stain);
	}
	extra_height -= split*clamp(split_relief,0.0,0.006);
	extra_height *= 1.0-smoothstep(0.015,0.06,fp);
	base *= 1.0-water*mix(0.08,0.40,unsealed);
	rough = mix(rough,mix(0.13,0.38,rot),water*0.78);
	NORMAL_MAP_DEPTH *= 1.0-water*0.32;
	ALBEDO = base;
	ROUGHNESS = clamp(rough,0.08,1.0);
	METALLIC = 0.0;
	SPECULAR = 0.5;
	// Small virtual relief from raised coating edges and split fibres.
	float h = (paint*0.0007-split*0.0018+rot*(fleck-0.5)*0.0015+extra_height)*(1.0-water*0.35);
	vec3 dpdx = dFdx(VERTEX);
	vec3 dpdy = dFdy(VERTEX);
	vec3 n = normalize(NORMAL);
	vec3 r1 = cross(dpdy,n);
	vec3 r2 = cross(n,dpdx);
	float det = dot(dpdx,r1);
	float safe_det = (det<0.0?-1.0:1.0)*max(abs(det),0.00000001);
	vec3 grad = (r1*dFdx(h)+r2*dFdy(h))/safe_det;
	grad /= max(1.0,length(grad)/0.5);
	NORMAL = normalize(n-grad);
}
