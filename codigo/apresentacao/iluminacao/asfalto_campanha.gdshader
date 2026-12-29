shader_type spatial;

// Escala em metros, independente da origem de cada trecho da rua.
uniform sampler2D pavimento : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 cor : source_color = vec4(1.0);
uniform float umidade : hint_range(0.0, 1.0) = 0.0;
varying vec2 solo;

void vertex() {
	solo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec3 base = texture(pavimento, solo * 0.2).rgb;
	// Segundo recorte girado e em escala diferente interrompe a repeticao de 5 m.
	vec2 eixo = vec2(dot(solo, vec2(0.8, 0.6)), dot(solo, vec2(-0.6, 0.8)));
	vec3 agregado = texture(pavimento, eixo * 0.137).rgb;
	vec3 mancha = texture(pavimento, eixo * 0.031).rgb;
	float desgaste = smoothstep(0.045, 0.26, dot(mancha, vec3(0.299, 0.587, 0.114)));
	vec3 grao = mix(base, agregado, 0.18 + 0.60 * desgaste);
	float chuva = clamp(umidade, 0.0, 1.0);
	// O desgaste modula a transicao sem mudar os extremos seco e saturado.
	float variacao = mix(-0.36, 0.36, desgaste) * chuva * (1.0 - chuva);
	float filme = (chuva + variacao) * mix(0.72, 1.0, desgaste);
	ALBEDO = cor.rgb * grao * mix(0.83, 1.17, desgaste) * (1.0 - 0.48 * filme * (1.7 - 0.7 * filme));
	ROUGHNESS = mix(mix(0.95, 0.60, desgaste), 0.24, filme);
	METALLIC = 0.0;
}
