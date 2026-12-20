#!/usr/bin/env python3
"""EXPLORATORIO: o que tem no CT (sem modelo) onde a sincronizacao do infer_volume briga?
Por cubo (bench, bench2, fibras e bench3 se existir), do st_J.npy (tensor de estrutura do CT,
meia resolucao) amostrado a cada 4 voxels, so onde ha papiro (traco alto):
  coerencia planar mediana (l1-l2)/l1, fracao com coerencia < 0,5, energia mediana (l1);
e do proprio modelo (rotulado como tal): fracao band > 0,5.
Correlaciona com frac_frustradas do phase_sync.json. Uso: python mecanismo.py"""
import glob
import json
import os

import numpy as np
import zarr
from scipy.stats import spearmanr

L = []
for d in sorted(glob.glob("/mnt/dados/wsm/*/*/")):
    grupo = d.split("/")[-3]
    if grupo not in ("bench", "bench2", "fibras", "bench3"):
        continue
    sj, sp = os.path.join(d, "st_J.npy"), os.path.join(d, "phase_sync.json")
    if not (os.path.exists(sj) and os.path.exists(sp)):
        continue
    o = json.load(open(sp)).get("offset_stats") or {}
    fr = o.get("frustrated_omitted", 0) / max(o.get("edges", 1), 1)
    J = np.load(sj, mmap_mode="r")
    S = [np.asarray(J[i, ::4, ::4, ::4], np.float32) for i in range(6)]
    M = np.empty(S[0].shape + (3, 3), np.float32)
    M[..., 0, 0], M[..., 1, 1], M[..., 2, 2] = S[0], S[1], S[2]
    M[..., 0, 1] = M[..., 1, 0] = S[3]; M[..., 0, 2] = M[..., 2, 0] = S[4]; M[..., 1, 2] = M[..., 2, 1] = S[5]
    ev = np.linalg.eigvalsh(M.reshape(-1, 3, 3))[:, ::-1]
    tr = ev.sum(1); ok = tr > np.percentile(tr, 50)
    c = (ev[ok, 0] - ev[ok, 1]) / np.maximum(ev[ok, 0], 1e-12)
    g = zarr.open_group(os.path.join(d, "fields.zarr"), mode="r"); z0, y0, x0, z1, y1, x1 = g.attrs["bbox_zyx"]
    b = np.asarray(g["band"][z0:z1:8, y0:y1:8, x0:x1:8])
    L.append(dict(cubo=f"{grupo}/{os.path.basename(d.rstrip('/'))}", frustr=fr, coer=float(np.median(c)),
                  coer_baixa=float(np.mean(c < 0.5)), energia=float(np.median(ev[ok, 0])),
                  band05=float(np.mean(b[b > 0] > 127)) if (b > 0).any() else np.nan))
    print(f"{L[-1]['cubo']:24s} frustr {100*fr:5.1f}%  coer {L[-1]['coer']:.3f}  coer<0,5 {L[-1]['coer_baixa']:.3f}  "
          f"energia {L[-1]['energia']:.2e}  band>0,5 {L[-1]['band05']:.3f}", flush=True)
f = np.array([x["frustr"] for x in L])
print(f"\n{len(L)} cubos. Spearman com frac_frustradas (EXPLORATORIO):")
for k, rot in (("coer", "coerencia planar do CT (sem modelo)"), ("coer_baixa", "fracao coerencia < 0,5 (sem modelo)"),
               ("energia", "energia do gradiente do CT (sem modelo)"), ("band05", "fracao band > 0,5 (MODELO)")):
    v = np.array([x[k] for x in L]); m = np.isfinite(v)
    print(f"  {rot:42s} {spearmanr(v[m], f[m]).statistic:+.3f}")
