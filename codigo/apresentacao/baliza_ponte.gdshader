shader_type spatial;

// Distancia ao extremo real da ponte, nunca a borda de um trecho carregado.
uniform vec2 extremos_x;
uniform float alcance = 1.8;
uniform vec4 esmalte : source_color = vec4(0.96, 0.77, 0.29, 1.0);
uniform vec4 fundo : source_color = vec4(0.16, 0.18, 0.20, 1.0);
varying vec2 ponto;

void vertex() {
	ponto = vec2((MODEL_MATRIX * vec4(VERTEX, 1.0)).x, VERTEX.y);
}

void fragment() {
	float d = min(ponto.x - extremos_x.x, extremos_x.y - ponto.x);
	if (d > alcance) {
		discard;
	}
	// Testa clara e divisas espelhadas. O topo continua legivel em vista alta.
	float fase = (d + 0.52 * abs(ponto.y)) / max(alcance, 0.01);
	float faixa = abs(fract(fase * 2.0) - 0.5);
	float tinta = max(1.0 - smoothstep(0.16, 0.21, d), 1.0 - smoothstep(0.18, 0.26, faixa));
	ALBEDO = mix(fundo.rgb, esmalte.rgb, tinta);
	METALLIC = 0.0;
	ROUGHNESS = mix(0.84, 0.61, tinta);
}
