#!/usr/bin/env python3
"""Analise do PREREG_WSM_FRUSTRADAS (escrita e selada antes dos dados). Uso: python analisa_v3.py"""
import csv
import numpy as np
from scipy.stats import spearmanr

R = list(csv.DictReader(open("resultados_v3.csv")))
f = lambda k, rr: np.array([float(r[k]) for r in rr])
fora = [r for r in R if float(r["sobrep_v2"]) >= 0.5]
P = [r for r in R if float(r["sobrep_v2"]) < 0.5]
print(f"{len(R)} cubos medidos; {len(fora)} fora do primario por sobreposicao >= 50% com cubo do v2: "
      f"{[r['id'] for r in fora]}")
print(f"\n{'cubo':18s} sobrep frustr%   Q_sc   CT_sc   Q_todas  umb")
for r in sorted(R, key=lambda r: -float(r["frac_frustradas"])):
    print(f"{r['id']:18s} {float(r['sobrep_v2']):5.2f} {100*float(r['frac_frustradas']):6.2f}  "
          f"{float(r['cosQ_frac09_sem_corte']):.3f}  {float(r['cosCT_frac09_sem_corte']):.3f}  "
          f"{float(r['cosQ_frac09']):.3f}    {r['tem_umbilico']}")
for nome, rr in (("PRIMARIO", P), ("SECUNDARIO (todos)", R)):
    if len(rr) < 5:
        print(f"\n{nome}: n={len(rr)} < 5, sem teste"); continue
    fr = f("frac_frustradas", rr)
    h1 = spearmanr(fr, f("cosQ_frac09_sem_corte", rr)).statistic
    h2 = spearmanr(fr, f("cosCT_frac09_sem_corte", rr)).statistic
    print(f"\n===== {nome}, n={len(rr)} =====")
    print(f"H1 Spearman(frac_frustradas, Q sem corte)  = {h1:+.3f}  previsao <= -0,60 -> {'PASSA' if h1 <= -0.6 else 'FALHA'}")
    print(f"H2 Spearman(frac_frustradas, CT sem corte) = {h2:+.3f}  previsao <= -0,50 -> {'PASSA' if h2 <= -0.5 else 'FALHA'}")
    rol = sorted({r["rolo"] for r in rr})
    med = {ro: np.median([float(r["frac_frustradas"]) for r in rr if r["rolo"] == ro]) for ro in rol}
    if "PHerc0490B" in med:
        h3 = med["PHerc0490B"] == max(med.values())
        print(f"H3 490B com a maior mediana de frustradas: {h3} -> {'PASSA' if h3 else 'FALHA'}   "
              + " ".join(f"{k[5:]}={100*v:.1f}%" for k, v in med.items()))
    print(f"   (descritivo) Spearman(frac_frustradas, Q todas faces) = {spearmanr(fr, f('cosQ_frac09', rr)).statistic:+.3f}")
