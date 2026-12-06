# TASK-002 — Rodada 1: superfície do canal

Protótipo visual independente, com dois canais de 8 m, superfície a -0,36 m e câmera ortográfica no ângulo da campanha. O material atual está à esquerda e o novo à direita. O shader usa coordenadas de mundo e atenua cristas subpixel. Não altera colisão, terreno, travessias ou regras de jogo.

Abra `res://cenas/prototipos/agua_canal_preview.tscn` e execute a cena (F6). Para capturas, passe `-- --capture <arquivo.png> [segundo.png]` ao executar a cena em modo gráfico.

Evidência local: `output/agua_preview_project/comparativo_hd.png`, `comparativo_hd_frame2.png`, `comparativo_640.png`. Godot 4.7.2 Forward+ executou a cena isolada sem erros; comparação de dois recortes de 200 × 180 px em quadros sucessivos: material antigo 0 pixels alterados, novo 31.227 pixels alterados. Captura visual não é regressão de gameplay. A regressão completa não foi executada nesta rodada.

Integração pendente: o material de campanha ainda é criado em `codigo/mundo/streamed_materials.gd`. A alteração desse arquivo, fora do escopo reservado da TASK-002, depende de coordenação com a integração. Validar na campanha real antes de aprovar a aparência ou aplicar alterações às margens.

## Rodada 2

Comparativo agora usa V1 à esquerda e V2 à direita. V2 acrescenta gradiente de cor junto às margens, escurecimento de contato, cristas fragmentadas e normais animadas para resposta especular à luz. Profundidade é simulada pela cor, não por refração ou leitura do fundo. O parâmetro de instância `bank_bounds` deve receber os limites XZ do corpo d'água completo em todos os chunks; não os limites recortados. Sem limites válidos o efeito de margem fica desativado.

Capturas: `output/agua_preview_project/v2_comparativo_hd.png`, `v2_frame2.png`, `v2_comparativo_640.png`. Renderização isolada Godot 4.7.2 Forward+ concluída sem erros. Integração na campanha e regressão completa continuam pendentes.

## Rodada 3 — água refrativa

V2 preservada em `canal_v2.gdshader`; V3 usa leitura de cor/profundidade da cena Forward+ (reverse Z), refração com rejeição de amostras acima da água, absorção exponencial por canal RGB, espalhamento aproximado, cinco componentes de onda, Fresnel (F0 0,0204), cáusticas procedurais, espuma advectada e reflexão screen-space limitada a 24 passos com céu aproximado como fallback. A direção e intensidade solar são sincronizadas na cena de comparação; na integração precisam acompanhar a iluminação da campanha. As amostras de ambos os canais têm fundo e pedras iguais. Superfície geométrica ainda plana; sem simulação hidrodinâmica, sem reflexão de objetos fora da tela e sem interação física. Forward+ é o alvo; Compatibility não validado.

Evidência: `output/agua_preview_project/v3_final_hd.png` (1600 × 900), `v3_final_frame2.png`, `v3_final_640.png` (640 × 360). Godot 4.7.2 Forward+ em RX 6600, sem erros nas duas execuções. Recorte V3 de 270 × 150 px: 37.084/40.500 pixels alterados entre dois quadros. Não mede FPS ou comprova integração de gameplay. A regressão completa e a integração no streaming ainda estão pendentes, fora desta rodada visual.

## Rodada 4 — geometria e ótica

V3 preservada em `canal_v3.gdshader`. V4 utiliza malhas de 8 × 8 m subdivididas em 96 × 96 células, deslocamento vertical de até aproximadamente 4,5 cm com amortecimento junto às margens, normais derivadas da altura com detalhe óptico adicional, refração aproximada pela lei de Snell (IOR 1,333), cáusticas com deformação de domínio e brilho solar reduzido. O protótipo usa o mesmo fundo sedimentar e as mesmas pedras nas duas versões. Clique na água V4 para criar uma onda radial amortecida; apenas um impacto simultâneo por corpo de água neste protótipo. A captura automática usa `-- --closeup --impact --capture <png>`.

Godot 4.7.2 Forward+ / RX 6600: três execuções gráficas concluídas sem erros, incluindo comparação em 1600 × 900, escala 640 × 360 e close-up de impacto com anéis visíveis. Arquivos em `output/agua_preview_project/v4_final_hd.png`, `v4_final_frame2.png`, `v4_final_640.png`, `v4_impacto_hd.png`. As ondas atravessam a junção de duas malhas na demonstração; não foi feito teste automatizado de costura ou benchmark. Ainda não há simulação de fluido, colisão dinâmica, sombras volumétricas, reflexos fora da tela, integração na campanha ou regressão completa. A integração precisa fornecer malhas subdivididas, limites globais, direção solar e eventos de impacto; não aplicar diretamente a caixas de água do streaming sem validar.

## Rodada 5 — reflexo planar, correnteza e margens

V4 preservada em `canal_v4.gdshader`. V5 usa uma câmera espelhada em SubViewport compartilhando o mundo, a 75% da resolução, excluindo água e fundo submerso da renderização pela camada 2 de reflexão. A textura do reflexo é deformada pelas ondas; Fresnel dielétrico exato, turbidez dependente da espessura, corrente orientável, onda de proa e esteira em V com espuma para um obstáculo parametrizado. O protótipo acrescenta material de margem úmida e céu procedural a ambos os lados do comparativo; o modo `--bridge` instancia a passarela GLB já existente no jogo, sem modificar o asset. Corrigido uso de pow com base negativa na esteira, que produzia regiões sem água.

Capturas Godot 4.7.2 Forward+ / RX 6600: `output/agua_preview_project/v5_final_hd.png` (1600 × 900), `v5_frame2.png`, `v5_final_640.png`, `v5_lowangle_hd.png`, `v5_lowangle_hd_mirror.png` (buffer de reflexo 1200 × 675) e `v5_passarela_hd.png`. O reflexo de poste, corrimão e passarela é visível no modo perspectiva. A câmera espelhada requer classificação adequada de camadas na integração; não possui recorte arbitrário de malhas que atravessam o plano. O reflexo planar usa um plano médio e distorção aproximada, a esteira é procedural e não um solver de fluidos. Não foi demonstrada equivalência visual com RDR2, nem medido custo GPU/FPS ou executada regressão completa. A campanha segue inalterada; integração e verificação de chunks, iluminação e desempenho permanecem pendentes.
