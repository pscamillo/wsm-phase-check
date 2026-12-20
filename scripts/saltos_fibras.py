#!/usr/bin/env python3
"""Exploratorio: os saltos da fase ao longo das fibras humanas caem nas costuras dos tiles do WSM?
E quanto do LEN baixo vem dos saltos?

Salto = |fase(i+1) - fase(i)| > 1,5 volta entre amostras vizinhas (8 voxels de nivel 2).
Costura: tiles de 192 com passo 154 (nivel 2); a faixa de mistura vai de 154k+154 a 154k+192,
centro em 154k+173. Testa a grade ancorada na origem do cubo e na origem do volume.
Para cada salto e para todas as amostras (referencia): distancia ate o centro de costura mais
proximo, no eixo mais proximo. Se os saltos se concentram perto das costuras, a distancia
mediana deles e bem menor que a das amostras em geral.
Tambem: LEN recalculado dentro de cada trecho entre saltos (trechos >= 10 amostras).
Uso: python saltos_fibras.py"""
import csv
import json

import numpy as np
import zarr
from scipy.ndimage import map_coordinates

src = open("fibras.py").read().split("if __name__")[0]
src = src.replace("from bench_wsm import arr  # noqa: E402", "arr = None").replace(
    "from bench_v2 import PY, tensor_ct, wsm  # noqa: E402", "PY = tensor_ct = wsm = None")
G = {"__file__": "fibras.py"}
exec(src, G)

STRIDE, TILE, LIM = 154, 192, 1.5
C = list(csv.DictReader(open("fibras_cubos.csv")))
P = list(csv.DictReader(open("fibras_pecas.csv")))


def dist_costura(pos, anchor):
    """menor distancia (nivel 2) ate um centro de costura, em qualquer eixo."""
    r = (pos - anchor - (STRIDE + (TILE - STRIDE) / 2)) % STRIDE
    d = np.minimum(r, STRIDE - r)
    return d.min(1)


res = {}
cache_F = {}
for c in C:
    cid, rolo = c["cubo_id"], c["rolo"]
    rel, banco = G["ROLOS"][rolo]
    if banco not in cache_F:
        cache_F[banco] = G["fibras"](f"{G['FIB']}/{banco}")
    F = cache_F[banco]
    out = f"{G['OUT']}/{cid}"
    g = zarr.open_group(f"{out}/fields.zarr", mode="r")
    z0, y0, x0, z1, y1, x1 = g.attrs["bbox_zyx"]
    ph = np.asarray(g["phase"][z0 // 2:z1 // 2, y0 // 2:y1 // 2, x0 // 2:x1 // 2]).astype(np.float32)
    sh = np.array(ph.shape)
    sup = np.isfinite(ph)
    ph = np.where(sup, ph, np.nanmean(ph))
    o = np.array([z0, y0, x0], float)
    R = res.setdefault(rolo, dict(saltos=[], todos=[], saltos_vol=[], todos_vol=[], seg_len=[], seg_w=[],
                                  len_orig=[], w_orig=[], mm=0.0, nsaltos=0, tam=[]))
    for r in [p for p in P if p["cubo_id"] == cid]:
        s = G["amostra"](F[r["fibra"]])
        h = (s - o) / 2.0
        h = h[np.all((h >= 1) & (h <= sh - 2), 1)]
        if len(h) < 20:
            continue
        ok = map_coordinates(sup.astype(np.float32), h.T, order=1) > 0.99
        h = h[ok]
        if len(h) < 20:
            continue
        f = map_coordinates(ph, h.T, order=1)
        pos = h * 2 + o  # nivel 2, coordenadas do volume
        d = np.abs(np.diff(f))
        j = np.flatnonzero(d > LIM)
        mid = (pos[j] + pos[j + 1]) / 2
        R["saltos"] += list(dist_costura(mid, o)); R["todos"] += list(dist_costura(pos, o))
        R["saltos_vol"] += list(dist_costura(mid, 0)); R["todos_vol"] += list(dist_costura(pos, 0))
        R["tam"] += list(d[j])
        R["nsaltos"] += len(j); R["mm"] += len(h) * G["PASSO_AMOSTRA"] * 9.6e-3
        R["len_orig"].append(np.mean(np.abs(f - np.median(f)) < 0.25)); R["w_orig"].append(len(h))
        cortes = np.r_[0, j + 1, len(f)]
        for a, b in zip(cortes[:-1], cortes[1:]):
            if b - a >= 10:
                seg = f[a:b]
                R["seg_len"].append(np.mean(np.abs(seg - np.median(seg)) < 0.25)); R["seg_w"].append(b - a)
    print("ok", cid, flush=True)

print("\nrolo          saltos/cm  tam.mediano | dist. ate costura (mediana): saltos vs amostras [ancora cubo] [ancora volume] | LEN orig -> LEN por trecho")
resumo = {}
for rolo, R in res.items():
    s, t = np.array(R["saltos"]), np.array(R["todos"])
    sv, tv = np.array(R["saltos_vol"]), np.array(R["todos_vol"])
    lo = np.average(R["len_orig"], weights=R["w_orig"])
    ls = np.average(R["seg_len"], weights=R["seg_w"]) if R["seg_w"] else float("nan")
    perto = lambda a: float(np.mean(a < 15)) if len(a) else float("nan")
    print(f"{rolo:12s}  {R['nsaltos'] / (R['mm'] / 10):8.2f}  {np.median(R['tam']) if R['tam'] else 0:6.2f}     |"
          f"  cubo {np.median(s) if len(s) else float('nan'):5.1f} vs {np.median(t):5.1f}  (<15vx: {perto(s):.2f} vs {perto(t):.2f})"
          f"  vol {np.median(sv) if len(sv) else float('nan'):5.1f} vs {np.median(tv):5.1f}  (<15vx: {perto(sv):.2f} vs {perto(tv):.2f})"
          f"  | {lo:.3f} -> {ls:.3f}")
    resumo[rolo] = dict(saltos=int(R["nsaltos"]), saltos_por_cm=round(R["nsaltos"] / (R["mm"] / 10), 3),
                        tam_mediano=float(np.median(R["tam"])) if R["tam"] else None,
                        perto_costura_saltos_cubo=perto(s), perto_costura_amostras_cubo=perto(t),
                        perto_costura_saltos_vol=perto(sv), perto_costura_amostras_vol=perto(tv),
                        LEN_orig=round(float(lo), 4), LEN_por_trecho=round(float(ls), 4))
json.dump(resumo, open("saltos_fibras.json", "w"), indent=1)
