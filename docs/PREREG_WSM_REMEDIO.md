# PREREG_WSM_REMEDIO — duas opções do próprio infer_volume consertam os cubos onde a fase briga?

Data: 20/12/2026, antes de rodar. Autor: Paulo Sergio Camillo (com Claude).
Encadeamento: PREREG_WSM_BENCH_V2 (selado), PREREG_WSM_FRUSTRADAS (selado 11:03).

## 1. Pergunta

Nos cubos do bench v2 com muitas ligações frustradas entre tiles, o termômetro Q cai.
O `infer_volume` tem duas opções que mexem na sincronização: `--overlap` (padrão 38 voxels)
e `--sheet-graph-phase` (sincronização alternativa da fase no estágio 3). Elas consertam
esses cubos sem estragar os bons?

## 2. Cubos e braços (fixos)

- Ruins (os 4 de maior fração de frustradas no v2): PHerc0814_z70, PHerc0800_z70,
  PHerc0490B_z30, PHerc0490B_z15.
- Bons (controle): PHerc1447_z15, PHerc0139_z30.
- Braços: `base` (o cubo do v2, sem rodar de novo), `ov76` (`--overlap 76`),
  `sgp` (`--sheet-graph-phase`, sem `--afv-path`). Resto do comando igual ao v2
  (villa 4aedfb2, mesmo bbox, sem umbilico).
- Medidas: `mc_teste3.py` com o `st_J.npy` do cubo original (Q e CT sem as faces do
  corte) e `offset_stats` do `phase_sync.json`.
- Braço que falhar em rodar fica listado; o teste daquele braço fica INCOMPLETO.

## 3. Previsões (analisa_remedio.py), por braço

- **R1**: Q sem corte sobe ≥ 0,03 em pelo menos 3 dos 4 cubos ruins.
- **R2**: nenhum cubo bom cai mais de 0,02 no Q sem corte.
- **R3** (só `ov76`, porque o `sgp` não muda o estágio 2): a fração de frustradas cai em
  pelo menos 3 dos 4 ruins.

Reportado sem critério: variação do CT sem corte, resíduos.

## 4. Interpretação fixada antes

- R1 e R2 passam num braço: aquela opção é uma receita prática para cubos sinalizados
  pelo diagnóstico; entra na submissão como resultado selado, com n pequeno declarado.
- R1 passa e R2 falha: troca, não conserto.
- R1 falha nos dois: as opções existentes não resolvem; o problema fica para o modelo/solver
  (negativo útil, reportado).
- n = 4 + 2: resultado indicativo, não estimativa de efeito.
