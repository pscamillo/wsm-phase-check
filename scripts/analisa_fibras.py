#!/usr/bin/env python3
"""Analise do PREREG_WSM_FIBRAS (selada antes dos dados). Uso: python analisa_fibras.py"""
import csv

import numpy as np
from scipy.stats import spearmanr

P = list(csv.DictReader(open("fibras_pecas.csv")))
C = list(csv.DictReader(open("fibras_cubos.csv")))
f = lambda rows, k: np.array([float(r[k]) for r in rows])

print("== checagem de referencial (mediana da band nas fibras >= 0,30 por rolo)")
validos = []
for ro in sorted({r["rolo"] for r in P}):
    b = np.median(f([r for r in P if r["rolo"] == ro], "band_med"))
    ok = b >= 0.30
    print(f"  {ro:12s} band mediana {b:.3f} -> {'INCLUIDO' if ok else 'EXCLUIDO (referencial suspeito)'}")
    if ok:
        validos.append(ro)
P = [r for r in P if r["rolo"] in validos]
C = [r for r in C if r["rolo"] in validos]

print("\n== descritivo por rolo (pecas de fibra)")
for ro in validos:
    R = [r for r in P if r["rolo"] == ro]
    W = f(R, "amostras")
    print(f"  {ro:12s} pecas {len(R):4d}  LEN medio (ponderado) {(f(R,'LEN')*W).sum()/W.sum():.3f}  "
          f"q09 medio {f(R,'q09').mean():.3f}  ct09 medio {f(R,'ct09').mean():.3f}")

L, q, c = f(P, "LEN"), f(P, "q09"), f(P, "ct09")
r1 = spearmanr(q, L); r2 = spearmanr(c, L)
print(f"\nF1 Spearman(q09, LEN) em {len(L)} pecas = {r1.statistic:.3f} (p={r1.pvalue:.2g})  previsao >= 0,30 -> "
      f"{'PASSA' if r1.statistic >= 0.30 else 'FALHA'}")
print(f"F2 Spearman(ct09, LEN) em {len(L)} pecas = {r2.statistic:.3f} (p={r2.pvalue:.2g})  previsao >= 0,30 -> "
      f"{'PASSA' if r2.statistic >= 0.30 else 'FALHA'}")
cq, cl = f(C, "cosQ_frac09"), f(C, "LEN_medio")
r3 = spearmanr(cq, cl)
print(f"F3 Spearman(termometro do cubo, LEN medio do cubo) em {len(cl)} cubos = {r3.statistic:.3f} (p={r3.pvalue:.2g})"
      f"  previsao >= 0,40 -> {'PASSA' if r3.statistic >= 0.40 else 'FALHA'}")
baixo, alto = L[q < 0.8], L[q >= 0.9]
if len(baixo) and len(alto):
    razao = baixo.mean() / alto.mean()
    print(f"F4 LEN medio com q09<0,8: {baixo.mean():.3f} (n={len(baixo)}) | q09>=0,9: {alto.mean():.3f} (n={len(alto)}) | "
          f"razao {razao:.2f}  previsao <= 0,70 -> {'PASSA' if razao <= 0.70 else 'FALHA'}")
else:
    print("F4 sem pecas suficientes nos dois grupos -> INCONCLUSIVO")
for ro in validos:
    R = [r for r in P if r["rolo"] == ro]
    if len(R) >= 10:
        s = spearmanr(f(R, "q09"), f(R, "LEN"))
        print(f"   (descritivo) {ro:12s} Spearman(q09, LEN) = {s.statistic:.3f}  n={len(R)}")
