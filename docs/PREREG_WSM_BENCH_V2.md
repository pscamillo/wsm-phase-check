# PREREG_WSM_BENCH_V2 — a confiabilidade da fase do WSM v3 é uma propriedade do rolo?

Data: 19/12/2026, antes de rodar qualquer cubo novo. Autor: Paulo Sergio Camillo (com Claude).
Encadeamento: PREREG_WSM_BENCH.md (sha 5cdac6d4…), termômetro Q exploratório
(selado em SELO.txt, 19/12 12:20:52), RESULTADO_WSM_0139.md (inconclusivo).

## 1. Pergunta

No bench v1 (um cubo por rolo), o termômetro Q (fração da área das superfícies
de nível da fase com cos > 0,9 contra a direção principal do campo Q) ordenou os
8 rolos de forma parecida com a integridade das folhas. Duas fraquezas:
(a) um cubo por rolo; (b) fase e Q vêm da mesma rede.

Esta rodada testa: (1) se a ordem dos rolos se mantém em outras alturas do
rolo; (2) se uma orientação **sem aprendizado**, tirada do próprio CT (tensor
de estrutura), concorda com o termômetro Q.

## 2. Cubos (regra fixa)

- Rolos, volumes e escalas: os mesmos do bench v1 (`bench_wsm.py`, lista ROLOS).
- Faixa de papiro em z: fatias do nível mais grosso disponível (até esc+5) com
  fração de papiro ≥ 10% do máximo; z0..z1 no nível esc.
- 4 cubos novos por rolo, centrados em z = z0 + f·(z1 − z0), f ∈ {0,15; 0,30;
  0,70; 0,85}. A janela (y, x) segue a mesma regra do v1, na fatia do centro.
- O cubo do v1 entra como "z50" (já visto, só no secundário).
- WSM v3 com o mesmo comando do v1 (villa 4aedfb2, checkpoint step 29000).

## 3. Medidas por cubo (código selado: bench_v2.py, mc_teste2.py)

1. Integridade: `mede()` do bench v1, inalterada (frac_area_ge006).
2. Termômetro Q: `mc_teste2.py --q` (igual ao `mc_teste.py` selado).
3. Termômetro CT: tensor de estrutura do CT no nível esc+1 (mesma grade da
   fase em meia resolução), gradiente gaussiano σ = 1, suavização ρ = 3.
   Normal da folha = autovetor do maior autovalor. Mesmas faces sorteadas do Q;
   cosCT_frac09 = fração da área com cos > 0,9.

## 4. Previsões (análise selada: analisa_v2.py)

**Primário:** só os 32 cubos novos (cegos). Secundário: os 40.

- **P1** (estabilidade da ordem): W de Kendall da ordem dos rolos por Q entre as
  fatias ≥ 0,60.
- **P2** (independência do modelo): Spearman(Q, CT) entre cubos ≥ 0,50.
- **P3** (concorda com integridade): Spearman(Q, integridade) entre cubos ≥ 0,40.
- **P4** (490B): mediana de Q do 490B é a menor dos 8 rolos **e** o 490B fica
  abaixo da mediana geral em todos os cubos menos um, no máximo.

Também reportado, sem critério: IC 90% bootstrap da mediana por rolo, W da
integridade, termômetro CT sobre e fora do papiro, concordância Q×CT por face.

## 5. Interpretação fixada antes

- P1 e P2 passam: a confiabilidade da fase é propriedade do rolo e não é
  artefato da rede concordar consigo mesma. É a afirmação central do trabalho.
- P1 passa e P2 falha: a ordem é estável, mas pode ser autoconcordância do
  modelo. Fica declarado como limitação.
- P1 falha: a confiabilidade varia mais dentro do rolo do que entre rolos. A
  ferramenta passa a ser um mapa local, não um número por rolo.
- Cubo cujo WSM falhar fica fora e é listado. Rolo com menos de 3 cubos fica
  fora de P1.

## 6. Limitações conhecidas

- O tensor de estrutura também responde a fibras e rachaduras, não só a folhas.
  Por isso a previsão é de correlação (P2), não de concordância absoluta.
- As fatias 15% e 85% podem cair no terço de cima do rolo, que ficou fora do
  treino do WSM. Isso é medido e reportado, não excluído.
- Integridade e Q usam a mesma fase. Só o CT é independente.
