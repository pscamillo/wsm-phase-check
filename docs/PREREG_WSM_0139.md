# PREREG_WSM_0139 — a folha da fase do WSM v3 lê tinta no PHerc0139?

Data: 19/12/2026. Autor: Paulo Sergio Camillo (com Claude).
Encadeamento: PREREG_WSM_BENCH.md (sha 5cdac6d4…), bench dos 8 rolos e
termômetro Q (exploratório, selado em SELO.txt às 12:20:52 de 19/12/2026).

## 1. Pergunta

O termômetro Q (fração da área das superfícies de nível da fase com
cos > 0,9 em relação à direção principal do campo Q) separou os rolos:
1447 = 0,96, 0139 = 0,92, 490B = 0,65. No 1447, uma folha tirada só da
fase leu tinta com 93% da AUC da malha manual (0,821 / 0,884, mesmos
pixels, v8-in).

Pergunta: num rolo com termômetro 0,92 e com rótulo humano, a folha da
fase lê tinta quase tão bem quanto a malha manual?

## 2. Dados (fixos)

- Volume: o mesmo do bench do 0139 (escala 0, 9,362 µm; URL lida de
  `fields.zarr.attrs["source_volume"]` do bench).
- Malha manual O: `ink-dataset/pherc0139/w043_PROD_9362` (tifxyz, frame nativo).
- Rótulo: `labels_hf/pherc0139-w043/` (inklabels + supervision_mask,
  versão corrigida após 15/08).
- Modelo: v8-in (o mesmo do 1447), sem retreino.
- WSM v3, checkpoint step 29000, mesmos parâmetros do bench.

## 3. Regra do cubo (antes de ver o resultado)

Cubo de 1024³ com cantos numa grade de 64 vx, totalmente dentro do volume,
que **maximiza o número de pixels de tinta rotulados e supervisionados da
w043** cuja posição 3D cai dentro dele. Empate: o mais próximo do
centróide ponderado desses pixels. Calculado por `escolhe_cubo_0139.py`.

## 4. Pipeline (igual ao 1447)

1. `infer_volume` do WSM no cubo.
2. Fase em meia resolução; k = round(mediana da fase nos pontos da w043
   dentro do cubo); `extract_cube_sheet_surfaces`; entre as folhas com
   esse k, a de mais pontos válidos (folha F).
3. Suavização gaussiana σ = 4 da grade (a adotada no 1447).
4. Render 24 camadas (`vc_render_tifxyz`), O e F, cortando O na região
   do cubo ± 10 vx.
5. v8-in nos dois sentidos para O e F.
6. Sentido oficial pela regra calibrada no 1447: normal da grade
   (cross(d/dlinha, d/dcoluna)) apontando para o umbílico → `--reverse`;
   para fora → sentido direto. Umbílico de `phase_sync.json` do próprio
   cubo. Os dois sentidos são reportados.
7. AUC nos pixels da folha F que têm ponto da malha manual a ≤ 4 vx e
   supervision_mask > 0,5 (rótulo e predição de O transferidos por
   vizinho mais próximo, como em `compara_folha.py`).

## 5. Previsão e critérios

R = AUC(F) / AUC(O), cada um no sentido oficial, nos mesmos pixels.

- Validade: AUC(O) ≥ 0,70 e ≥ 2 000 pixels de tinta medidos. Se falhar,
  o teste é **inconclusivo** (a régua não mede).
- **PASSA** (a previsão do termômetro se confirma): R ≥ 0,90.
- **PARCIAL**: 0,80 ≤ R < 0,90.
- **FALHA**: R < 0,80.

Também medido e registrado, sem critério: o termômetro Q no próprio cubo.

## 6. Limitações conhecidas antes da medida

- O v8-in pode ter visto a w043 no treino; isso favorece O. Um FALHA
  pode ser, em parte, memória do modelo.
- O termômetro Q é exploratório e vem do mesmo modelo que a fase.
- Uma volta, um cubo: resultado de um ponto, não de uma curva.
- Desvios do pipeline serão registrados em errata separada.
