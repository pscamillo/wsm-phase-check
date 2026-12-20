# ERRATA 1 — PREREG_WSM_FRUSTRADAS e PREREG_WSM_REMEDIO

Data: 20/12/2026, ANTES de abrir resultados_v3.csv e resultados_remedio.csv (as duas rodadas
ainda em andamento). Autor: Paulo Sergio Camillo (com Claude). Origem: revisão crítica no mesmo dia.
Não muda nenhuma previsão, critério ou script selado. Acrescenta análises e um piso de ruído.

**Declaração de exposição:** ao selar esta errata, um cubo do v3 já tinha aparecido no terminal
(PHerc0172_z40: frac_frustradas 0,103, Q sem corte 0,779, CT sem corte 0,800). Os demais 15
não foram vistos. Por isso a regra E4 é avaliada também sem esse cubo, e as duas versões são
reportadas.

## FRUSTRADAS (analisa_errata.py, primário: mesmos cubos com sobreposição < 50%)

- **E1** H1 repetido sem o 490B (o rolo extremo não pode carregar a correlação sozinho).
- **E2** H1 contra o Q só nas faces sobre o papiro (`cosQ_frac09_na_folha`).
- **E3** Preditor rival trivial: fração de voxels com band > 0,5 ("pouco papiro"). Reportado
  Spearman(band, Q sem corte) ao lado do H1. Leitura fixada: se |ρ(band)| ≥ |ρ(frustradas)|,
  a afirmação passa a ser "frustradas acompanham a quantidade de papiro limpo", não um
  diagnóstico independente.
- **E4** Regra de decisão (previsão): todo cubo primário com frac_frustradas ≥ 5% tem Q sem
  corte < 0,85. Sem cubo ≥ 5%, a regra fica sem teste.
- **E5** Denominador alternativo: frustradas / (edges + frustradas + cortadas), porque `edges`
  já exclui as descartadas. Reportado ao lado; a métrica selada continua sendo a do H1.

## REMEDIO (remedio_piso.py + analisa_errata.py)

- **E6** Piso de ruído: o braço base é rodado de novo (mesmo comando do v2) em PHerc0814_z70
  (ruim) e PHerc1447_z15 (bom), como braço `base2`. Leitura fixada: se |ΔQ base2 − base| ≥ 0,015
  em algum dos dois, o limiar de 0,03 do R1 é declarado próximo do ruído.
- **E7** Ganho relativo: ganho médio de Q dos ruins menos ganho médio dos bons, por braço
  (separa conserto de suavização geral).
- **E8** `--overlap 76` muda a grade de tiles, então R3 é reportado também em contagem
  frustradas / total de pares.
- **Leitura fixada do mecanismo**: o `--sheet-graph-phase` só muda o estágio 3 (costura). Se ele
  conserta, o problema está na costura; se nenhum braço conserta, está na fase de cada tile
  (modelo ou o próprio papiro).
