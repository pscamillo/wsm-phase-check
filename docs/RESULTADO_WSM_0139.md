# RESULTADO — PREREG_WSM_0139 (sha ec5aa1e0…) + ERRATA 1 (sha cea427af…)

Data: 19/12/2026. Veredito: **INCONCLUSIVO** (§5, validade: a régua não mede).

## O que foi feito

- Malha manual O (`w043_PROD_9362`), recortada na região rotulada
  (98 × 248 vértices, ~8,5 cm²), renderizada a 9,362 µm (24 camadas), v8-in
  nos dois sentidos (`/mnt/dados/wsm/c0139`).
- Alinhamento do rótulo `labels_hf` (5940 × 7900) à grade da malha
  (6120 × 8120):
  - por correlação (v1 e v2, 16 combinações de escala, sentido e espelho):
    picos fracos (~0,09), nitidez ≤ 1,26, deslocamentos sem coerência e o
    "melhor" caso com o rótulo de cabeça para baixo → espúrio;
  - pelo deslocamento medido em set/2026 (escala 1, sem espelho,
    ~(82, 120) px), refinado ±48 px: AUC de O = **0,64** (rev, (130, 124)) e
    0,50 (fwd). No olho (`calib_set.png`), as letras do rótulo (Κ Ρ, ωCN, Υ)
    caem na posição plausível e na orientação certa, mas a predição de O não
    mostra letras nesses lugares, só textura.

## Por que não mede

AUC(O) = 0,64 < 0,70 (critério de validade). Sem leitura da malha manual não
há o que comparar com a folha da fase. Por isso o WSM no cubo, a folha F e a
comparação **não foram rodados**.

Isso concorda com o REGISTRO_TETO_FINO_W043 (set/2026): na w043 a 9,362 µm,
mesmo o modelo oficial `ink_9um` (treinado no 0139) mostra só textura. As
letras aparecem apenas no scan de 2,4 µm. O v8-in também teve o 0139 no
treino. O limite está no substrato de 9 µm desse rolo, não no modelo.

## O que isto NÃO diz

Nada sobre a qualidade da fase do WSM no 0139, nem sobre a validade do
termômetro Q como preditor de leitura. A previsão não foi testada.

## Trabalho futuro

Repetir no scan de 2,4 µm do 0139 (fonte do rótulo), com o WSM rodado no
volume fino em escala 2 e a folha renderizada no fino; ou num rolo com
rótulo na grade da malha e leitura a 9 µm (como o 1447).

## Arquivos

`O_calib/`, `render/O.zarr`, `layers_O/`, `pred_O_{fwd,rev}.npy`,
`alinhamento.json` (v2, espúrio), `alinhamento_set.json`, `calib.png`,
`calib_set.png`, `rotulo_w043.png`, `log_calib.txt`, SELO.txt.
