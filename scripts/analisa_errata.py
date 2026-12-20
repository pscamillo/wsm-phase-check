#!/usr/bin/env python3
"""ERRATA_1_FRUSTRADAS_REMEDIO: analises adicionais declaradas ANTES de ver resultados_v3.csv e
resultados_remedio.csv. Nao altera as analises seladas (analisa_v3.py, analisa_remedio.py)."""
import csv
import json
import os

import numpy as np
import zarr
from scipy.stats import spearmanr

print("===== FRUSTRADAS: analises da errata =====")
R = [r for r in csv.DictReader(open("resultados_v3.csv")) if float(r["sobrep_v2"]) < 0.5]
for r in R:
    d = f"/mnt/dados/wsm/bench3/{r['id']}"
    mc = json.load(open(f"{d}/mc3_resumo.json"))
    r["Q_folha"] = mc.get("cosQ_frac09_na_folha", np.nan)
    o = json.load(open(f"{d}/phase_sync.json")).get("offset_stats") or {}
    tot = o.get("edges", 0) + o.get("frustrated_omitted", 0) + o.get("branch_cut_omitted", 0)
    r["fr_total"] = o.get("frustrated_omitted", 0) / max(tot, 1)
    g = zarr.open_group(f"{d}/fields.zarr", mode="r"); z0, y0, x0, z1, y1, x1 = g.attrs["bbox_zyx"]
    b = np.asarray(g["band"][z0:z1:8, y0:y1:8, x0:x1:8])
    r["band05"] = float(np.mean(b[b > 0] > 127)) if (b > 0).any() else np.nan
v = lambda k, rr: np.array([float(r[k]) for r in rr])
fr, Q = v("frac_frustradas", R), v("cosQ_frac09_sem_corte", R)
print(f"primario n={len(R)}")
m = np.array([r["rolo"] != "PHerc0490B" for r in R])
print(f"E1 sem 490B (n={m.sum()}): Spearman(frustr, Q sem corte) = {spearmanr(fr[m], Q[m]).statistic:+.3f}")
print(f"E2 contra Q so na folha: {spearmanr(fr, v('Q_folha', R)).statistic:+.3f}")
bd = v("band05", R)
print(f"E3 preditor rival, fracao band>0,5: Spearman(band, Q sem corte) = {spearmanr(bd, Q).statistic:+.3f} | "
      f"frustradas: {spearmanr(fr, Q).statistic:+.3f} | Spearman(frustr, band) = {spearmanr(fr, bd).statistic:+.3f}")
ac = fr >= 0.05
print(f"E4 regra: todo cubo com frustradas >= 5% tem Q sem corte < 0,85 -> "
      f"{'PASSA' if ac.any() and (Q[ac] < 0.85).all() else ('SEM CUBOS >= 5%' if not ac.any() else 'FALHA')} "
      f"(n>=5% = {ac.sum()}, Q: {np.round(Q[ac], 3).tolist()})")
nv = np.array([r["id"] != "PHerc0172_z40" for r in R]); a2 = ac & nv
print(f"E4b mesma regra sem PHerc0172_z40 (visto antes de selar) -> "
      f"{'PASSA' if a2.any() and (Q[a2] < 0.85).all() else ('SEM CUBOS >= 5%' if not a2.any() else 'FALHA')} (n={a2.sum()})")
print(f"E5 denominador total de pares: Spearman(frustr/total, Q sem corte) = {spearmanr(v('fr_total', R), Q).statistic:+.3f}")

if os.path.exists("resultados_remedio.csv"):
    print("\n===== REMEDIO: analises da errata =====")
    RR = list(csv.DictReader(open("resultados_remedio.csv")))
    V = {(r["cubo"], r["braco"]): r for r in RR}
    for c in ("PHerc0814_z70", "PHerc1447_z15"):
        if (c, "base2") in V:
            print(f"E6 piso de ruido {c}: dQ base2-base = {float(V[(c,'base2')]['Q_sc']) - float(V[(c,'base')]['Q_sc']):+.4f}, "
                  f"frustradas {V[(c,'base')]['frac_frustradas']} -> {V[(c,'base2')]['frac_frustradas']}")
    for b in ("ov76", "sgp"):
        ruins = [c for c in ("PHerc0814_z70", "PHerc0800_z70", "PHerc0490B_z30", "PHerc0490B_z15") if (c, b) in V and (c, "base") in V]
        bons = [c for c in ("PHerc1447_z15", "PHerc0139_z30") if (c, b) in V and (c, "base") in V]
        dq = lambda c: float(V[(c, b)]["Q_sc"]) - float(V[(c, "base")]["Q_sc"])
        if ruins and bons:
            print(f"E7 {b}: ganho medio ruins {np.mean([dq(c) for c in ruins]):+.3f} - ganho medio bons "
                  f"{np.mean([dq(c) for c in bons]):+.3f} = {np.mean([dq(c) for c in ruins]) - np.mean([dq(c) for c in bons]):+.3f}")
    for c in ("PHerc0814_z70", "PHerc0800_z70", "PHerc0490B_z30", "PHerc0490B_z15"):
        out = []
        for b, d in (("base", f"/mnt/dados/wsm/bench2/{c}"), ("ov76", f"/mnt/dados/wsm/remedio/{c}__ov76")):
            p = f"{d}/phase_sync.json"
            if os.path.exists(p):
                o = json.load(open(p)).get("offset_stats") or {}
                tot = o.get("edges", 0) + o.get("frustrated_omitted", 0) + o.get("branch_cut_omitted", 0)
                out.append(f"{b} {o.get('frustrated_omitted', 0)}/{tot} pares")
        print(f"E8 {c}: " + " | ".join(out))
