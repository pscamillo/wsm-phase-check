# PREREG_WSM_REMEDIO2 — o `--overlap 76` replica em cubos novos?

Data: 21/12/2026, antes de rodar. Autor: Paulo Sergio Camillo (com Claude; revisão externa: Fable).
Encadeamento: PREREG_WSM_FRUSTRADAS (selado 20/12 11:03), PREREG_WSM_REMEDIO (selado 20/12 11:13:56),
ERRATA_1_FRUSTRADAS_REMEDIO (selada 20/12 11:22:47).

## 1. Pergunta

No PREREG_WSM_REMEDIO o `--overlap 76` subiu o termômetro Q nos 4 cubos ruins, mas esses 4 foram
escolhidos no conjunto de descoberta (bench v2). O efeito se repete em cubos que nunca passaram
pelo remédio? E ele é específico dos cubos que o alarme (frustradas ≥ 5%) aponta, ou melhora
qualquer cubo ruim?

## 2. Cubos (regra fixa, aplicada a `resultados_v3.csv`, os 16 cubos do PREREG_WSM_FRUSTRADAS)

- **alarme**: todos os cubos com `frac_frustradas` ≥ 0,05 (esperados 5).
- **perdidos**: cubos com `frac_frustradas` < 0,05 e `cosQ_frac09_sem_corte` < 0,85 (esperados 2).
- **controles**: os 2 cubos com maior `cosQ_frac09_sem_corte` entre os de `frac_frustradas` < 0,05.

A lista sai de `remedio2.py --plano`, que só lê o CSV e não roda nada; ela é colada no SELO junto
com este arquivo. Nenhum resultado com `--overlap 76` destes cubos foi visto antes do selo.
Nota: PHerc0172_z40 foi visto antes da errata de 20/12 (só no overlap 38); entra aqui normalmente.

## 3. Braços e medidas

- `base`: o cubo do bench3 como está (overlap 38), medido de novo com `mc_teste3.py`
  (determinístico; deve reproduzir `resultados_v3.csv`).
- `ov76`: mesmo comando do bench v3 (villa 4aedfb2, mesmo bbox, sem umbilico) + `--overlap 76`.
- Medidas: `mc_teste3.py` com o `st_J.npy` do cubo original (Q e CT sem as faces do corte) e
  `offset_stats` do `phase_sync.json`. Saída em `/mnt/dados/wsm/remedio2/<cubo>__ov76`,
  `resultados_remedio2.csv`.
- Cubo que falhar em rodar fica listado; a previsão que depende dele fica INCOMPLETA.

## 4. Previsões (analisa_remedio2.py)

- **S1** (replicação): Q sem corte sobe ≥ 0,03 em pelo menos 4 dos 5 cubos do alarme.
- **S2** (não estraga): nenhum controle cai mais de 0,02 no Q sem corte.
- **S3** (especificidade): a mediana do ganho de Q nos 2 perdidos é menor que a mediana do ganho
  nos 5 do alarme.

Reportado sem critério: variação do CT sem corte, contagem de frustradas por par, resíduos.

## 5. Exploratório (declarado, sem critério)

- Com todos os cubos rodados em `--overlap 76` (6 do REMEDIO + 9 daqui): menor fração de
  frustradas a partir da qual todos os cubos têm Q < 0,85, e quantos ficam acima de 5%
  ("recalibrar" o alarme no overlap 76).
- Spearman entre a fração de frustradas no overlap 38 e o ganho de Q, nos 15 cubos.

## 6. Interpretação fixada antes

- S1 e S2 passam: o `--overlap 76` replica em cubos novos; o README passa a falar em
  replicação, com n declarado.
- S1 falha: o efeito não replicou; o README diz isso com os números, e o conselho de
  "tente --overlap 76" fica marcado como resultado de 4 cubos escolhidos.
- S2 falha: troca, não conserto.
- S3 passa: alarme e remédio apontam o mesmo defeito. S3 falha: o overlap 76 é uma melhora
  geral, não específica do que o alarme aponta (com 2 perdidos, indicativo apenas).
- n = 5 + 2 + 2: resultado indicativo, não estimativa de efeito.
