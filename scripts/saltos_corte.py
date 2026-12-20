#!/usr/bin/env python3
"""Exploratorio: quanto dos saltos e do LEN baixo vem do corte radial (branch cut) do infer_volume?
Corte = semiplano y = y_umb(z), x > x_umb(z), com o umbilico automatico de phase_sync.json
(coordenadas de nivel 2, as mesmas das fibras).
Para cada pedaco de fibra:
  - marca onde a fibra ATRAVESSA o plano do corte (criterio geometrico, nao olha a fase);
  - classifica cada salto (|dphi| > 1,5 entre amostras vizinhas) como "no corte" ou "fora";
  - recalcula o LEN cortando a fibra so nas travessias do corte (LEN sem corte) e
    cortando em todos os saltos (LEN por trecho, como no saltos_fibras).
Tambem: pulo da fase em cada travessia do corte (com sinal). Se a costura global fechasse,
esse pulo seria +-1 volta.
Uso: python saltos_corte.py [angulo_graus]   (0 = corte real; 90/180/270 = controle)"""
import csv
import json
import os

import numpy as np
import zarr
from scipy.ndimage import map_coordinates
from scipy.stats import spearmanr

src = open("fibras.py").read().split("if __name__")[0]
src = src.replace("from bench_wsm import arr  # noqa: E402", "arr = None").replace(
    "from bench_v2 import PY, tensor_ct, wsm  # noqa: E402", "PY = tensor_ct = wsm = None")
G = {"__file__": "fibras.py"}
exec(src, G)

LIM, MIN_SEG = 1.5, 10
import sys
ANG = np.deg2rad(float(sys.argv[1])) if len(sys.argv) > 1 else 0.0  # 0 = corte real; outro = plano falso (controle)
print("plano a", np.rad2deg(ANG), "graus", "(corte real)" if ANG == 0 else "(CONTROLE: plano falso)")
C = list(csv.DictReader(open("fibras_cubos.csv")))
P = list(csv.DictReader(open("fibras_pecas.csv")))


def lenf(f):
    return float(np.mean(np.abs(f - np.median(f)) < 0.25))


def len_cortado(f, idx_corte):
    cortes = np.r_[0, np.asarray(idx_corte, int) + 1, len(f)]
    v, w = [], []
    for a, b in zip(cortes[:-1], cortes[1:]):
        if b - a >= MIN_SEG:
            v.append(lenf(f[a:b])); w.append(b - a)
    return v, w


cacheF, por_rolo, por_cubo = {}, {}, []
for c in C:
    cid, rolo = c["cubo_id"], c["rolo"]
    rel, banco = G["ROLOS"][rolo]
    if banco not in cacheF:
        cacheF[banco] = G["fibras"](f"{G['FIB']}/{banco}")
    F = cacheF[banco]
    out = f"{G['OUT']}/{cid}"
    sync = json.load(open(os.path.join(out, "phase_sync.json")))
    umb = sync.get("umbilicus_curve")
    U = np.asarray(umb, float) if umb else None
    g = zarr.open_group(f"{out}/fields.zarr", mode="r")
    z0, y0, x0, z1, y1, x1 = g.attrs["bbox_zyx"]
    ph = np.asarray(g["phase"][z0 // 2:z1 // 2, y0 // 2:y1 // 2, x0 // 2:x1 // 2]).astype(np.float32)
    sh = np.array(ph.shape); sup = np.isfinite(ph)
    ph = np.where(sup, ph, np.nanmean(ph))
    o = np.array([z0, y0, x0], float)
    R = por_rolo.setdefault(rolo, dict(n_corte=0, n_fora=0, mm=0.0, travessias=0, pulo=[],
                                       lo=[], wo=[], lc=[], wc=[], lt=[], wt=[]))
    K = dict(cubo_id=cid, rolo=rolo, tem_corte=U is not None, n_corte=0, n_fora=0, pulo=[],
             lo=[], wo=[], lc=[], wc=[], cosQ=float(c["cosQ_frac09"]))
    for r in [p for p in P if p["cubo_id"] == cid]:
        s = G["amostra"](F[r["fibra"]]); h = (s - o) / 2.0
        h = h[np.all((h >= 1) & (h <= sh - 2), 1)]
        if len(h) < 20:
            continue
        h = h[map_coordinates(sup.astype(np.float32), h.T, order=1) > 0.99]
        if len(h) < 20:
            continue
        f = map_coordinates(ph, h.T, order=1)
        pos = h * 2 + o
        d = np.diff(f)
        j = np.flatnonzero(np.abs(d) > LIM)
        if U is not None:
            uy = np.interp(pos[:, 0], U[:, 0], U[:, 1]); ux = np.interp(pos[:, 0], U[:, 0], U[:, 2])
            a = (np.arctan2(pos[:, 1] - uy, pos[:, 2] - ux) - ANG + np.pi) % (2 * np.pi) - np.pi
            trav = np.flatnonzero((np.sign(a[:-1]) * np.sign(a[1:]) <= 0) & (np.abs(a[:-1] - a[1:]) < np.pi))
        else:
            trav = np.zeros(0, int)
        perto = np.zeros(len(d), bool)
        for t in trav:
            perto[max(0, t - 1):t + 2] = True  # salto ate 1 amostra da travessia conta como "no corte"
        nc = int(perto[j].sum()); nf = len(j) - nc
        R["n_corte"] += nc; R["n_fora"] += nf; K["n_corte"] += nc; K["n_fora"] += nf
        R["travessias"] += len(trav)
        for t in trav:
            a, b = max(0, t - 2), min(len(f) - 1, t + 3)  # pulo medido entre 2 amostras de cada lado
            R["pulo"].append(float(f[b] - f[a])); K["pulo"].append(float(f[b] - f[a]))
        R["mm"] += len(h) * G["PASSO_AMOSTRA"] * 9.6e-3
        lo = lenf(f)
        R["lo"].append(lo); R["wo"].append(len(f)); K["lo"].append(lo); K["wo"].append(len(f))
        v, w = len_cortado(f, trav); R["lc"] += v; R["wc"] += w; K["lc"] += v; K["wc"] += w
        v, w = len_cortado(f, j); R["lt"] += v; R["wt"] += w
    por_cubo.append(K)
    print("ok", cid, "corte" if U is not None else "sem corte", K["n_corte"], K["n_fora"], flush=True)

av = lambda v, w: float(np.average(v, weights=w)) if len(w) else float("nan")
print("\nrolo         saltos/cm: no corte  fora | travessias  |pulo| mediano no corte | LEN orig -> sem corte -> por trecho")
for rolo, R in por_rolo.items():
    cm = R["mm"] / 10
    pm = np.median(np.abs(R["pulo"])) if R["pulo"] else float("nan")
    print(f"{rolo:12s}  {R['n_corte'] / cm:8.2f}  {R['n_fora'] / cm:6.2f} | {R['travessias']:6d}  {pm:8.2f}"
          f"              | {av(R['lo'], R['wo']):.3f} -> {av(R['lc'], R['wc']):.3f} -> {av(R['lt'], R['wt']):.3f}")
print("\ncubo             corte  saltos(corte/fora)  pulo mediano c/ sinal  |pulo|  LEN orig -> sem corte")
for K in por_cubo:
    p = np.array(K["pulo"])
    print(f"{K['cubo_id']:16s} {'sim' if K['tem_corte'] else 'nao':5s} {K['n_corte']:5d}/{K['n_fora']:<5d}"
          f"          {np.median(p) if len(p) else float('nan'):7.2f}         {np.median(np.abs(p)) if len(p) else float('nan'):6.2f}"
          f"  {av(K['lo'], K['wo']):.3f} -> {av(K['lc'], K['wc']):.3f}")
q = np.array([K["cosQ"] for K in por_cubo])
L0 = np.array([av(K["lo"], K["wo"]) for K in por_cubo]); L1 = np.array([av(K["lc"], K["wc"]) for K in por_cubo])
print("\nCUBOS (16): Spearman(cosQ_frac09, LEN orig) = %.3f | Spearman(cosQ_frac09, LEN sem corte) = %.3f"
      % (spearmanr(q, L0).statistic, spearmanr(q, L1).statistic))
