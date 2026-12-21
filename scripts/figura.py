#!/usr/bin/env python3
"""Figura principal da submissao (2 paineis), so leitura dos resultados ja selados.
(a) fracao de ligacoes frustradas (phase_sync.json do infer_volume) x termometro Q sem as faces do corte:
    descoberta = 32 cubos cegos do bench v2 (vazados), confirmacao = 16 cubos do v3 (cheios),
    cor por rolo, linha dos 5% (regra), linha do run do 490B inteiro na vast.
(b) remedio --overlap 76: seta base -> ov76 nos 15 cubos dos dois remedios selados, por grupo.
Saida: figura_principal.png e .pdf. Uso: python figura.py   (de ~/challenges/vesuvius/wsm_bench)"""
import csv
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import spearmanr

B = "/mnt/dados/wsm"
ROLOS = ["PHerc0139", "PHerc0172", "PHerc0490B", "PHerc0800", "PHerc0814", "PHerc1447", "PHerc1667", "PHercParis4"]
COR = dict(zip(ROLOS, ["#1b9e77", "#d95f02", "#e7298a", "#7570b3", "#66a61e", "#1f78b4", "#a6761d", "#666666"]))
PISO = 0.02  # % mostrado para fracao zero no eixo log


def frac(p):
    o = json.load(open(p)).get("offset_stats") or {}
    return 100 * o.get("frustrated_omitted", 0) / max(o.get("edges", 1), 1)


desc = []
for r in csv.DictReader(open("resultados_v2.csv")):
    if r["fatia"] == "z50":
        continue
    j = f"corte_q/{r['id']}_resumo.json"
    p = f"{B}/bench2/{r['id']}/phase_sync.json"
    if os.path.exists(j) and os.path.exists(p):
        desc.append((r["rolo"], frac(p), json.load(open(j))["cosQ_frac09_sem_corte"]))
conf = [(r["rolo"], 100 * float(r["frac_frustradas"]), float(r["cosQ_frac09_sem_corte"]))
        for r in csv.DictReader(open("resultados_v3.csv"))]
vast = f"{B}/vast_490b/wsm_meta/phase_sync.json"
fv = frac(vast) if os.path.exists(vast) else None

fig, (a, b) = plt.subplots(1, 2, figsize=(15, 5.8), gridspec_kw=dict(width_ratios=[1.25, 1.2]))
for dados, cheio in ((desc, False), (conf, True)):
    for ro, f, q in dados:
        a.scatter(max(f, PISO), q, s=46, facecolors=COR[ro] if cheio else "none", edgecolors=COR[ro], linewidths=1.6, zorder=3)
a.axvline(5, color="k", ls="--", lw=1)
a.text(5.3, 0.985, "5% rule", fontsize=9, va="top")
if fv:
    a.axvline(fv, color=COR["PHerc0490B"], ls=":", lw=1.5)
    a.text(fv * 1.06, 0.985, f"whole-scroll\n490B run\n({fv:.0f}%)", fontsize=8, color=COR["PHerc0490B"], va="top")
rd = spearmanr([x[1] for x in desc], [x[2] for x in desc]).statistic
rc = spearmanr([x[1] for x in conf], [x[2] for x in conf]).statistic
a.set_xscale("log"); a.set_xlim(PISO * 0.7, 80); a.set_ylim(0.58, 1.0)
a.set_xlabel("frustrated tile links in infer_volume stage 2 (% of links, log)")
a.set_ylabel("phase-surface / sheet alignment\n(cos>0.9 share, branch-cut faces excluded)")
a.set_title(f"(a) a free diagnostic: discovery n={len(desc)} (ρ={rd:.2f}, open), "
            f"sealed test n={len(conf)} (ρ={rc:.2f}, filled)", fontsize=10)
for ro in ROLOS:
    a.scatter([], [], color=COR[ro], label=ro.replace("PHerc", ""))
a.legend(fontsize=8, ncol=2, loc="lower left", frameon=False, title="scroll", title_fontsize=8)
a.grid(alpha=0.25, which="both")

# (b) os dois remedios selados: REMEDIO (4 escolhidos + 2 controles) e REMEDIO2 (5 novos com alarme,
#     2 ruins sem alarme, 2 controles), agrupados
col = []
for arq, rot in (("resultados_remedio.csv", 1), ("resultados_remedio2.csv", 2)):
    if not os.path.exists(arq):
        continue
    V = {(r["cubo"], r["braco"]): r for r in csv.DictReader(open(arq))}
    for c in dict.fromkeys(k[0] for k in V):
        if (c, "base") in V and (c, "ov76") in V:
            g = V[(c, "base")]["grupo"]
            g = {"ruim": "alarme", "bom": "controle"}.get(g, g)
            col.append((g, rot, c, float(V[(c, "base")]["Q_sc"]), float(V[(c, "ov76")]["Q_sc"])))
ORD = {("alarme", 1): 0, ("alarme", 2): 1, ("perdido", 2): 2, ("controle", 1): 3, ("controle", 2): 3}
col.sort(key=lambda t: (ORD[(t[0], t[1])], t[2]))
NOME = {0: "flagged,\nchosen", 1: "flagged,\nnew crops", 2: "poor, not\nflagged", 3: "good\n(controls)"}
grupos = [ORD[(t[0], t[1])] for t in col]
for i, (g, rot, c, q0, q1) in enumerate(col):
    ro = c.rsplit("_z", 1)[0]
    b.annotate("", xy=(i, q1), xytext=(i, q0), arrowprops=dict(arrowstyle="->", lw=2, color=COR[ro]))
    b.scatter([i], [q0], s=40, facecolors="none", edgecolors=COR[ro], zorder=3)
    b.scatter([i], [q1], s=40, color=COR[ro], zorder=3)
    b.text(i, max(q0, q1) + 0.012, f"{q1 - q0:+.2f}", ha="center", fontsize=7)
for k in sorted(set(grupos)):
    idx = [i for i, g in enumerate(grupos) if g == k]
    b.text((idx[0] + idx[-1]) / 2, 0.595, NOME[k], ha="center", va="bottom", fontsize=8, color="0.3")
    if idx[0] > 0:
        b.axvline(idx[0] - 0.5, color="0.6", lw=0.8)
b.axhline(0.85, color="k", ls="--", lw=0.8)
b.text(len(col) - 0.5, 0.853, "0.85", fontsize=7, ha="right", va="bottom")
b.set_xticks(range(len(col)))
b.set_xticklabels([c.replace("PHerc", "").replace("_", "\n") for _, _, c, _, _ in col], fontsize=7)
b.set_xlim(-0.6, len(col) - 0.4); b.set_ylim(0.58, 1.02); b.grid(alpha=0.25, axis="y")
b.set_ylabel("same alignment measure")
b.set_title("(b) same model, --overlap 76 instead of 38\n(two pre-registered rounds, 15 crops)", fontsize=10)
fig.suptitle("WSM v3 stitched phase: where it follows the sheets, how to tell for free, and a setting that helps",
             fontsize=12)
fig.tight_layout()
fig.savefig("figura_principal.png", dpi=150); fig.savefig("figura_principal.pdf")
print(f"ok: descoberta {len(desc)} (rho {rd:.3f}), confirmacao {len(conf)} (rho {rc:.3f}), vast {fv}")
