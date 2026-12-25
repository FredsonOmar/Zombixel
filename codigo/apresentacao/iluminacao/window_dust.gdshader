shader_type fog;
// Localized participating medium. No emission or painted sun shafts.
uniform float dust_density : hint_range(0.0,0.1) = 0.025;
uniform vec4 scatter_color : source_color = vec4(0.93,0.91,0.87,1.0);
void fog() {
	vec3 p = clamp(UVW,vec3(0.0),vec3(1.0));
	vec3 edge = min(p,vec3(1.0)-p);
	float feather = smoothstep(0.0,0.16,edge.x)*smoothstep(0.0,0.12,edge.y);
	// +Z is the window side; soften the transition and fade deeper into the room.
	feather *= smoothstep(0.0,0.18,edge.z);
	float depth = mix(0.35,1.0,p.z);
	DENSITY = dust_density*feather*depth;
	ALBEDO = scatter_color.rgb;
}
