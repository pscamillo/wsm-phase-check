#!/usr/bin/env python3
"""Exploratorio: roda de novo um cubo do bench v2 com um umbilico dado (--umbilicus-json),
mesmo bbox, mesmo checkpoint e mesmas opcoes, para ver se o pulo no corte cai para ~1 volta.
Antes de rodar, confere se o umbilico esta no mesmo referencial: compara, na altura do cubo,
com o umbilico automatico que o infer_volume estimou (phase_sync.json do cubo original).
Se estiverem a mais de 600 voxels, para sem rodar (provavel escala ou eixo errado).
Uso: python refaz_umb.py PHerc1447_z70 /caminho/PHerc1447_umbilicus.json [--so-confere]
Saida em /mnt/dados/wsm/umb/<cubo> (com --keep-scratch, para refazer o estagio 2 barato)."""
import json
import os
import subprocess
import sys

import numpy as np
import zarr

from bench_wsm import CKPT, HTTP, ROLOS, VILLA  # noqa: E402

cubo, uj = sys.argv[1], sys.argv[2]
so_confere = "--so-confere" in sys.argv
orig = f"/mnt/dados/wsm/bench2/{cubo}"
out = f"/mnt/dados/wsm/umb/{cubo}"
nome = cubo.rsplit("_z", 1)[0]
_, rel, esc, _ = next(r for r in ROLOS if r[0] == nome)
bb = list(zarr.open_group(f"{orig}/fields.zarr", mode="r").attrs["bbox_zyx"])
zm = 0.5 * (bb[0] + bb[3])

raw = json.load(open(uj))
pts = raw if isinstance(raw, list) else raw.get("control_points", raw.get("points", raw.get("umbilicus", [])))
s = float(1 << int(esc))
if isinstance(pts[0], dict):
    H = np.array([[p["z"], p["y"], p["x"]] for p in pts], float) / s
else:
    a = np.array(pts, float) / s
    H = np.stack([a[:, 2], a[:, 1], a[:, 0]], 1)
H = H[np.argsort(H[:, 0])]
print(f"{cubo}: volume {rel} escala {esc}, bbox {bb}")
print(f"umbilico dado: {len(H)} pontos, z {H[0, 0]:.0f}..{H[-1, 0]:.0f} (escala do volume)")
if not (H[0, 0] <= zm <= H[-1, 0]):
    sys.exit(f"PARE: o umbilico dado nao cobre a altura do cubo (z {zm:.0f})")
hy, hx = np.interp(zm, H[:, 0], H[:, 1]), np.interp(zm, H[:, 0], H[:, 2])
A = json.load(open(f"{orig}/phase_sync.json")).get("umbilicus_curve")
if A:
    A = np.asarray(A, float)
    ay, ax = np.interp(zm, A[:, 0], A[:, 1]), np.interp(zm, A[:, 0], A[:, 2])
    dist = float(np.hypot(hy - ay, hx - ax))
    print(f"na altura do cubo: dado (y,x)=({hy:.0f},{hx:.0f}) | automatico ({ay:.0f},{ax:.0f}) | distancia {dist:.0f} vx")
    if dist > 600:
        sys.exit("PARE: mais de 600 vx do automatico; confira escala/eixos do arquivo antes de rodar")
else:
    print(f"na altura do cubo: dado (y,x)=({hy:.0f},{hx:.0f}) | o cubo original nao tinha umbilico automatico")
dentro = bb[1] <= hy < bb[4] and bb[2] <= hx < bb[5]
print("o umbilico dado cai", "DENTRO" if dentro else "FORA", "do cubo")
if so_confere:
    sys.exit(0)

os.makedirs(os.path.dirname(out), exist_ok=True)
cmd = [f"{VILLA}/../.venv/bin/python", "-m", "vesuvius.neural_tracing.winding_models.atlas_surface.infer_volume",
       "--volume", f"{HTTP}/{rel}", "--volume-scale", str(esc), "--ckpt", CKPT, "--out", out,
       "--bbox", *map(str, bb), "--no-tifxyz", "--phase-dtype", "float16", "--gpus", "0",
       "--cache-dir", "/mnt/dados/wsm/cache", "--cache-writes", "--overwrite",
       "--umbilicus-json", os.path.abspath(uj), "--keep-scratch"]
print("rodando infer_volume...", flush=True)
subprocess.run(cmd, cwd=VILLA, env=dict(os.environ, PYTHONPATH="vesuvius/src:./dinovol"),
               stdout=open(f"{out}.log", "w"), stderr=subprocess.STDOUT)
print("DONE" if "DONE" in open(f"{out}.log").read() else f"FALHOU, veja {out}.log")
