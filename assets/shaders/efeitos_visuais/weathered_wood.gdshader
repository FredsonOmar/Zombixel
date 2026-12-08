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
group_uniforms;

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
	vec3 base = textureGrad(wood_color,sample_uv,dx*region,dy*region).rgb * wood_tint.rgb;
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
	base *= 1.0-water*mix(0.08,0.40,unsealed);
	rough = mix(rough,mix(0.13,0.38,rot),water*0.78);
	NORMAL_MAP_DEPTH *= 1.0-water*0.32;
	ALBEDO = base;
	ROUGHNESS = clamp(rough,0.08,1.0);
	METALLIC = 0.0;
	SPECULAR = 0.5;
	// Small virtual relief from raised coating edges and split fibres.
	float h = (paint*0.0007-split*0.0018+rot*(fleck-0.5)*0.0015)*(1.0-water*0.35);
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
