#!/usr/bin/env python3
"""Exploratorio: os saltos da fase vem do corte radial (branch cut) do infer_volume?
O infer_volume estima um umbilico sozinho (Helmholtz) quando nao recebe --umbilicus, e corta
a fase num semiplano radial: y = y_umb(z), x > x_umb(z) (angulo 0). Num cubo recortado, esse
umbilico automatico pode cair em qualquer lugar.
Para cada cubo: le phase_sync.json, diz se o corte atravessa o cubo e compara o pulo da fase
atravessando o corte (linhas y_c-3 e y_c+3) com o mesmo pulo em linhas de controle longe dele.
Uso: python verifica_corte.py [pasta_base]   (padrao /mnt/dados/wsm/fibras)"""
import glob
import json
import os
import sys

import numpy as np
import zarr

base = sys.argv[1] if len(sys.argv) > 1 else "/mnt/dados/wsm/fibras"
for d in sorted(glob.glob(f"{base}/*/")):
    nome = os.path.basename(d.rstrip("/"))
    sj = os.path.join(d, "phase_sync.json")
    if not os.path.isfile(sj) or not os.path.isdir(os.path.join(d, "fields.zarr")):
        continue
    s = json.load(open(sj))
    umb = s.get("umbilicus_curve")
    cut = (s.get("offset_stats") or {}).get("branch_cut_omitted")
    g = zarr.open_group(os.path.join(d, "fields.zarr"), mode="r")
    z0, y0, x0, z1, y1, x1 = g.attrs["bbox_zyx"]
    if not umb:
        print(f"{nome:18s} sem umbilico -> sem corte | arestas cortadas={cut}")
        continue
    u = np.asarray(umb, float)
    zm = 0.5 * (z0 + z1)
    uy, ux = np.interp(zm, u[:, 0], u[:, 1]), np.interp(zm, u[:, 0], u[:, 2])
    dentro = (y0 <= uy < y1) and (ux < x1)
    linha = f"{nome:18s} umbilico (y,x)=({uy:.0f},{ux:.0f}) cubo y[{y0},{y1}) x[{x0},{x1}) arestas cortadas={cut}"
    if not dentro:
        print(linha + " | corte FORA do cubo")
        continue
    ph = g["phase"]
    res = {"corte": [], "controle": []}
    for zh in range(z0 // 2 + 8, z1 // 2 - 8, 16):
        z = 2 * zh
        cy, cx = np.interp(z, u[:, 0], u[:, 1]), np.interp(z, u[:, 0], u[:, 2])
        yh = int(round(cy / 2))
        xa = max(x0 // 2, int(np.ceil(cx / 2)) + 4)
        if xa >= x1 // 2:
            continue
        for tipo, yc in (("corte", yh), ("controle", yh + 60), ("controle", yh - 60)):
            if not (y0 // 2 + 3 <= yc < y1 // 2 - 3):
                continue
            a = np.asarray(ph[zh, yc - 3, xa:x1 // 2], np.float32)
            b = np.asarray(ph[zh, yc + 3, xa:x1 // 2], np.float32)
            dd = np.abs(b - a)
            res[tipo].append(dd[np.isfinite(dd)])
    out = []
    for tipo in ("corte", "controle"):
        v = np.concatenate(res[tipo]) if res[tipo] else np.zeros(0)
        out.append(f"{tipo}: n={len(v)} med|dphi|={np.median(v) if len(v) else np.nan:.2f} "
                   f">1.5={np.mean(v > 1.5) if len(v) else np.nan:.3f}")
    print(linha + " | corte ATRAVESSA | " + " | ".join(out), flush=True)
