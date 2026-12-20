# ERRATA 1 — PREREG_WSM_0139 (sha ec5aa1e0…)

Data: 19/12/2026, antes de qualquer medida. O único passo executado foi
`escolhe_cubo_0139.py` (sha b3169d16…).

## Problema

O rótulo `labels_hf/pherc0139-w043` (21 × 5940 × 7900) está na grade do
segmento oficial renderizado a 9,596 µm a partir do scan de 2,4 µm. A malha
`w043_PROD_9362` (306 × 406 vértices, escala 0,05) tem grade de
6120 × 8120 px no frame nativo de 9,362 µm. As duas grades diferem em
~2,8% de escala e num deslocamento desconhecido. O script assumiu as grades
iguais, então o cubo que ele escolheu (6016 3264 1664 → 7040 4288 2688)
**é descartado**.

A versão do rótulo já alinhada à grade nativa (`segments_C`, set/2026) não
existe mais em disco.

## Correção (mesmo método do REGISTRO_TETO_FINO_W043, set/2026)

1. Recortar a malha O na região rotulada (caixa da tinta mapeada com
   fator 1/0,9725 e margem de 12 vértices) → `O_calib`.
2. Render de 24 camadas e v8-in nos dois sentidos, como no pipeline §4.
3. Correlação cruzada predição × tinta (máximo das 21 camadas), com o
   rótulo reamostrado pelos fatores {1,0; 1/0,9725}. Escolhe-se o
   (fator, deslocamento, sentido) de maior correlação normalizada
   (`alinha_rotulo.py`), salvo em `alinhamento.json`.
4. Regra do cubo (§3) **inalterada**, aplicada ao rótulo alinhado
   (`escolhe_cubo_0139_v2.py`).

## Efeito sobre o teste

- O alinhamento é escolhido pelo acordo com a predição de O, o que pode
  favorecer O na comparação. Isso é conservador para F (contra a previsão).
- O sentido oficial de O e F na medida continua definido pela regra §4.6,
  não pela calibração.
- Se o cubo escolhido cair dentro de `O_calib`, as predições de O da
  calibração são reutilizadas na medida (mesmo render). Senão, O é
  renderizado de novo na região do cubo.
