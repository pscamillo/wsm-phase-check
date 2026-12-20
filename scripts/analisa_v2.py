#!/usr/bin/env python3
"""Analise do PREREG_WSM_BENCH_V2 (escrita e selada antes dos dados).
Le resultados_v2.csv e testa P1-P4. Uso: python analisa_v2.py [resultados_v2.csv]"""
import csv
import sys

import numpy as np
from scipy.stats import rankdata, spearmanr

F = sys.argv[1] if len(sys.argv) > 1 else "resultados_v2.csv"
R = [r for r in csv.DictReader(open(F))]
val = lambda r, k: float(r[k]) if r.get(k) not in (None, "", "nan") else np.nan
rolos = sorted({r["rolo"] for r in R}); fatias = sorted({r["fatia"] for r in R})
print(f"{len(R)} cubos, {len(rolos)} rolos, fatias {fatias}")


def tabela(k):
    T = np.full((len(rolos), len(fatias)), np.nan)
    for r in R:
        if r["fatia"] in fatias:
            T[rolos.index(r["rolo"]), fatias.index(r["fatia"])] = val(r, k)
    return T


def kendall_w(T):
    T = T[:, ~np.isnan(T).any(0)]  # fatias completas
    T = T[~np.isnan(T).any(1)]
    n, m = T.shape
    if n < 3 or m < 2:
        return np.nan, n, m
    rk = np.column_stack([rankdata(T[:, j]) for j in range(m)])
    S = ((rk.sum(1) - m * (n + 1) / 2) ** 2).sum()
    return 12 * S / (m ** 2 * (n ** 3 - n)), n, m


def testes(sub, rotulo):
    global fatias
    todas = fatias
    fatias = [f for f in todas if f in sub]
    print(f"\n===== {rotulo}: fatias {fatias} =====")
    TQ, TC, TI = tabela("mc_cosQ_frac09"), tabela("mc_cosCT_frac09"), tabela("frac_area_ge006")
    print("\nrolo          " + "  ".join(f"{f:>5}" for f in fatias) + "   mediana Q | CT | integ")
    for i, ro in enumerate(rolos):
        print(f"{ro:12s}  " + "  ".join(f"{v:5.2f}" for v in TQ[i]) +
              f"   {np.nanmedian(TQ[i]):.3f} | {np.nanmedian(TC[i]):.3f} | {np.nanmedian(TI[i]):.3f}")

    w, n, m = kendall_w(TQ)
    print(f"\nP1  W de Kendall (Q, {n} rolos x {m} fatias) = {w:.3f}   previsao >= 0,60 -> {'PASSA' if w >= 0.6 else 'FALHA'}")
    wi, _, _ = kendall_w(TI)
    print(f"    (descritivo) W da integridade = {wi:.3f}")
    q, c, it = TQ.ravel(), TC.ravel(), TI.ravel()
    ok = ~np.isnan(q) & ~np.isnan(c)
    rho = spearmanr(q[ok], c[ok])
    print(f"P2  Spearman(Q, CT) em {ok.sum()} cubos = {rho.statistic:.3f} (p={rho.pvalue:.2g})   previsao >= 0,50 -> "
          f"{'PASSA' if rho.statistic >= 0.5 else 'FALHA'}")
    ok = ~np.isnan(q) & ~np.isnan(it)
    rho = spearmanr(q[ok], it[ok])
    print(f"P3  Spearman(Q, integridade) em {ok.sum()} cubos = {rho.statistic:.3f} (p={rho.pvalue:.2g})   previsao >= 0,40 -> "
          f"{'PASSA' if rho.statistic >= 0.4 else 'FALHA'}")
    if "PHerc0490B" in rolos:
        i = rolos.index("PHerc0490B")
        med = np.nanmedian(TQ, 1)
        pool = np.nanmedian(q)
        abaixo = int((TQ[i][~np.isnan(TQ[i])] < pool).sum()); tot = int((~np.isnan(TQ[i])).sum())
        p4 = bool(med[i] == np.nanmin(med)) and abaixo >= max(tot - 1, 1)
        print(f"P4  490B: mediana {med[i]:.3f} (menor de todas: {med[i] == np.nanmin(med)}), abaixo da mediana geral "
              f"({pool:.3f}) em {abaixo}/{tot} cubos   -> {'PASSA' if p4 else 'FALHA'}")
    rng = np.random.default_rng(20261219)
    print("\nIC 90% (bootstrap dos cubos) da mediana de Q por rolo:")
    for i, ro in enumerate(rolos):
        v = TQ[i][~np.isnan(TQ[i])]
        if len(v) >= 2:
            bs = np.median(rng.choice(v, (5000, len(v))), 1)
            print(f"  {ro:12s} {np.median(v):.3f}  [{np.percentile(bs, 5):.3f}, {np.percentile(bs, 95):.3f}]  n={len(v)}")
    fatias = todas


testes([f for f in fatias if f != "z50"], "PRIMARIO (cubos novos, cegos)")
testes(fatias, "SECUNDARIO (com o cubo z50 do bench v1, ja visto)")
