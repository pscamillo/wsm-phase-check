#!/usr/bin/env python3
"""PREREG_WSM_REMEDIO: refaz cubos ruins e bons do bench v2 com (a) --overlap 76 e (b) --sheet-graph-phase,
mesmo bbox/checkpoint/demais opcoes. Mede offset_stats e Q/CT sem corte (mc_teste3.py, st_J do cubo original).
Saida /mnt/dados/wsm/remedio/<cubo>__<braco>, resultados_remedio.csv. Uso: python remedio.py"""
import csv
import json
import os
import subprocess

import zarr

from bench_v2 import PY, ROLOS  # noqa: E402
from bench_wsm import CKPT, HTTP, VILLA  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RUINS = ["PHerc0814_z70", "PHerc0800_z70", "PHerc0490B_z30", "PHerc0490B_z15"]
BONS = ["PHerc1447_z15", "PHerc0139_z30"]
BRACOS = {"ov76": ["--overlap", "76"], "sgp": ["--sheet-graph-phase"]}
CSV = f"{AQUI}/resultados_remedio.csv"


def mede(cid, d, braco):
    sj = f"/mnt/dados/wsm/bench2/{cid}/st_J.npy"
    r = subprocess.run([PY, f"{AQUI}/mc_teste3.py", f"{d}/fields.zarr", "--out", f"{d}/mc3", "--q", "--st", sj,
                        "--umb", f"{d}/phase_sync.json"], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-300:])
    mc = json.load(open(f"{d}/mc3_resumo.json"))
    o = (json.load(open(f"{d}/phase_sync.json")).get("offset_stats") or {})
    return dict(cubo=cid, grupo="ruim" if cid in RUINS else "bom", braco=braco,
                frac_frustradas=round(o.get("frustrated_omitted", 0) / max(o.get("edges", 1), 1), 5),
                res_med=o.get("edge_residual_median_abs"), Q_sc=mc["cosQ_frac09_sem_corte"],
                CT_sc=mc["cosCT_frac09_sem_corte"], Q=mc["cosQ_frac09"])


feitos = {(r["cubo"], r["braco"]) for r in csv.DictReader(open(CSV))} if os.path.exists(CSV) else set()
for cid in RUINS + BONS:
    nome = cid.rsplit("_z", 1)[0]; _, rel, esc, _ = next(r for r in ROLOS if r[0] == nome)
    base = f"/mnt/dados/wsm/bench2/{cid}"
    bb = list(zarr.open_group(f"{base}/fields.zarr", mode="r").attrs["bbox_zyx"])
    for braco, extra in [("base", None)] + list(BRACOS.items()):
        if (cid, braco) in feitos:
            continue
        d = base if braco == "base" else f"/mnt/dados/wsm/remedio/{cid}__{braco}"
        if braco != "base" and not os.path.exists(f"{d}/OK"):
            os.makedirs(os.path.dirname(d), exist_ok=True)
            cmd = [PY, "-m", "vesuvius.neural_tracing.winding_models.atlas_surface.infer_volume",
                   "--volume", f"{HTTP}/{rel}", "--volume-scale", str(esc), "--ckpt", CKPT, "--out", d,
                   "--bbox", *map(str, bb), "--no-tifxyz", "--phase-dtype", "float16", "--gpus", "0",
                   "--cache-dir", "/mnt/dados/wsm/cache", "--cache-writes", "--overwrite", *extra]
            print(cid, braco, "rodando", flush=True)
            subprocess.run(cmd, cwd=VILLA, env=dict(os.environ, PYTHONPATH="vesuvius/src:./dinovol"),
                           stdout=open(f"{d}.log", "w"), stderr=subprocess.STDOUT)
            if "DONE" not in open(f"{d}.log").read():
                print("  FALHOU", cid, braco, "veja", f"{d}.log", flush=True); continue
            open(f"{d}/OK", "w").write("ok")
        try:
            res = mede(cid, d, braco)
        except Exception as e:
            print("  MEDIDA FALHOU", cid, braco, repr(e)[:200], flush=True); continue
        print("  ", res, flush=True)
        novo = not os.path.exists(CSV)
        with open(CSV, "a", newline="") as fh:
            w = csv.DictWriter(fh, list(res))
            if novo:
                w.writeheader()
            w.writerow(res)
print("FIM")
