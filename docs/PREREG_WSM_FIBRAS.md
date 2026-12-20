# PREREG_WSM_FIBRAS — o termômetro prevê onde a fase do WSM tira uma fibra da sua volta?

Data: 19/12/2026, antes de rodar. Autor: Paulo Sergio Camillo (com Claude).
Encadeamento: PREREG_WSM_BENCH_V2 (P2 passou: Q×CT ρ = 0,89; P1 falhou: a
confiabilidade varia dentro do rolo). Substitui o rascunho do teste do 0332
com 51 linhas (pacote não público).

## 1. Pergunta

Uma fibra fica numa folha só. Então a fase de um bom campo de voltas deve ser
constante ao longo de uma fibra traçada à mão. O termômetro (alinhamento da
superfície da fase com o Q e com o CT, sem rótulo) prevê onde a fase do WSM v3
**não** mantém a fibra numa volta só?

## 2. Dados

- Fibras traçadas à mão: dl.ash2txt.org/other/annotators/fibers_db/ (VC3D
  object store, lido como em fibre-fit/kfit/score.py), objetos vivos.
  PHerc0139 (888), PHerc1451 (768), PHerc0332 (307), PHercParis4 (912,
  versão v22-2026-12-18-v2). PHercMANB fica fora: volume de referência não confirmado.
- Volumes de 2,4 µm, WSM na escala 2 (~9,6 µm): 0139 20260102150214,
  1451 20260319101107, 0332 20251211183505, Paris4 20260411134726.
- WSM v3 step 29000, villa 4aedfb2, comando do bench.

## 3. Cubos e unidades (regra fixa, fibras.py)

- Fibras reamostradas a cada 8 voxels de nível 2. Por rolo, 4 cubos de 1024³
  (cantos em grade de 128) escolhidos gulosamente pelo maior número de
  amostras de fibra, sem sobreposição.
- Unidade: pedaço de fibra dentro de um cubo com ≥ 20 amostras válidas.
- Medidas por pedaço: LEN (fração das amostras com |fase − mediana| < 0,25,
  fase crua por interpolação trilinear), q09 e ct09 (fração das amostras com
  |cos(∇fase, direção principal)| > 0,9, Q do WSM e tensor de estrutura do CT),
  band mediana.
- Por cubo: mc_teste2 (termômetro do cubo) e LEN médio ponderado.

## 4. Checagem de referencial (antes das previsões)

Rolo entra na análise só se a mediana da band do WSM nas amostras de fibra for
≥ 0,30 (fibras sobre o papiro = mesmo referencial do volume). Senão é excluído
e listado.

## 5. Previsões (analisa_fibras.py)

- **F1:** Spearman(q09, LEN) entre pedaços ≥ 0,30.
- **F2:** Spearman(ct09, LEN) entre pedaços ≥ 0,30.
- **F3:** Spearman(termômetro do cubo, LEN médio do cubo) ≥ 0,40.
- **F4 (uso prático):** LEN médio dos pedaços com q09 < 0,8 é no máximo 0,70×
  o LEN médio dos pedaços com q09 ≥ 0,9.

Descritivo, sem critério: LEN por rolo; Spearman por rolo.

## 6. Interpretação fixada antes

- F1 ou F2 passando, e F4 passando: o mapa de confiança aponta onde a fase tira
  fibras da sua volta. A ferramenta fica validada contra verdade humana.
- Tudo falhando: o termômetro mede paralelismo mas não prevê a consistência de
  volta ao longo das fibras. Isso vira limitação declarada.

## 7. Limitações

- LEN dentro de um cubo de ~1 cm não testa a contagem global de voltas.
- Fibras são poucas por cubo em alguns rolos. As fibras traçadas podem
  privilegiar regiões fáceis.
- O WSM roda na escala 2 do scan fino, diferente do bench (escala 0 nativa em 6 rolos).
