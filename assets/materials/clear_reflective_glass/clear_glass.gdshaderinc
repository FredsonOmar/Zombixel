// Clear, neutral thin-sheet glass. No scene, model name, UV or texture dependency.
// Schlick Fresnel with a two-interface sheet approximation; not traced refraction.
group_uniforms Optics;
uniform float index_of_refraction : hint_range(1.0, 1.8, 0.01) = 1.5;
uniform bool two_interfaces = true;
uniform float roughness_value : hint_range(0.0, 1.0, 0.005) = 0.025;
// Artistic visibility control. 1.0 retains the IOR-derived approximation.
uniform float reflection_strength : hint_range(0.0, 3.0, 0.05) = 1.0;
group_uniforms Diagnostics;
uniform bool reflections_enabled = true;
group_uniforms;

void fragment() {
	// Forward-facing normals on either side of an explicitly two-sided sheet.
	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	if (dot(n, v) < 0.0) { n = -n; }
	NORMAL = n;
	float ior = clamp(index_of_refraction, 1.0, 1.8);
	float ratio = (ior - 1.0) / (ior + 1.0);
	float f0 = ratio * ratio;
	float ndv = clamp(dot(n, v), 0.0, 1.0);
	float f = f0 + (1.0 - f0) * pow(1.0 - ndv, 5.0);
	if (ior <= 1.00001) { f = 0.0; }
	// Sum the repeated internal reflections of a nonabsorbing parallel sheet.
	// This is an approximation of a whole pane on one rendered boundary.
	if (two_interfaces) {
		f = 2.0 * f / (1.0 + f);
	}
	f = clamp(f * reflection_strength, 0.0, 1.0);
	// Ask the native specular lobe for unweighted reflected radiance, without
	// any diffuse lighting. METALLIC is only an internal mirror-lobe carrier;
	// the pane's dielectric reflectance is f, applied ONCE by alpha blending.
	// This avoids adding separately tonemapped specular on top of the background
	// in the Compatibility premultiplied path (white/clipped grazing panes).
	ALBEDO = reflections_enabled ? vec3(1.0) : vec3(0.0);
	METALLIC = reflections_enabled ? 1.0 : 0.0;
	ROUGHNESS = clamp(roughness_value, 0.0, 1.0);
	SPECULAR = 0.0;
	// Final colour = f * native_reflection + (1-f) * visible_background.
	// Real-time approximation: no refraction, absorption or traced multibounce.
	ALPHA = f;
}
