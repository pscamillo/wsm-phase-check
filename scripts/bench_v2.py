#!/usr/bin/env python3
"""PREREG_WSM_BENCH_V2: 4 cubos novos por rolo (15/30/70/85% da altura do papiro)
+ o cubo do bench v1 ("z50"). Em cada cubo:
  (1) integridade (mede() do bench_wsm.py, inalterado)
  (2) termometro Q e (3) termometro CT (tensor de estrutura do CT) via mc_teste2.py
Retomavel: pula WSM ja feito (OK) e cubos ja medidos (resultados_v2.csv).
Uso: python bench_v2.py [rolos...]      (rodar de ~/challenges/vesuvius/wsm_bench)"""
import csv
import json
import os
import subprocess
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, uniform_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_wsm import CKPT, HTTP, N, ROLOS, VILLA, arr, mede  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT2 = "/mnt/dados/wsm/bench2"
OUT1 = "/mnt/dados/wsm/bench"
CSV = f"{AQUI}/resultados_v2.csv"
PY = f"{VILLA}/../.venv/bin/python"
FRACS = (0.15, 0.30, 0.70, 0.85)
SIG_G, SIG_J = 1.0, 3.0  # tensor de estrutura em meia resolucao


def faixa_papiro(rel, esc):
    """z0,z1 (nivel esc) onde a fracao de papiro por fatia >= 10% do maximo (nivel esc+5)."""
    for L in range(esc + 5, esc + 2, -1):
        try:
            a = np.asarray(arr(rel, L)[:]) > 0
            break
        except Exception:
            continue
    fz = a.mean((1, 2))
    ok = np.flatnonzero(fz >= 0.1 * fz.max())
    f = 2 ** (L - esc)
    return int(ok[0] * f), int((ok[-1] + 1) * f)


def janela(rel, esc, zc):
    """Mesma regra do bench v1 (escolhe), mas na fatia zc em vez do meio."""
    full = arr(rel, esc).shape
    L = esc + 3; a = arr(rel, L); f = 2 ** (L - esc)
    sl = np.asarray(a[min(zc // f, a.shape[0] - 1)]) > 0
    w = N // f; m = uniform_filter(sl.astype(np.float32), w, mode="constant")
    H, W = m.shape; m[:w // 2, :] = m[-w // 2:, :] = -1; m[:, :w // 2] = m[:, -w // 2:] = -1
    best = m.max(); cand = np.argwhere(m >= best - 1e-6)
    c = cand[np.argmin(np.hypot(cand[:, 0] - H / 2, cand[:, 1] - W / 2))]
    yc, xc = int(c[0] * f), int(c[1] * f)
    z0, y0, x0 = [int(np.clip(v - N // 2, 0, s - N)) // 2 * 2 for v, s in zip((zc, yc, xc), full)]
    return (z0, y0, x0, z0 + N, y0 + N, x0 + N), float(best)


def tensor_ct(rel, esc, bb, dest):
    """J (6, z, y, x) float16 do CT no nivel esc+1 (= grade da fase em meia resolucao)."""
    if os.path.exists(dest):
        return
    z0, y0, x0, z1, y1, x1 = bb
    ct = np.asarray(arr(rel, esc + 1)[z0 // 2:z1 // 2, y0 // 2:y1 // 2, x0 // 2:x1 // 2]).astype(np.float32) / 255.0
    g = [gaussian_filter(ct, SIG_G, order=o) for o in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    del ct
    J = np.empty((6,) + g[0].shape, np.float16)
    for i, (a, b) in enumerate(((0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2))):
        J[i] = gaussian_filter(g[a] * g[b], SIG_J)
    np.save(dest + ".tmp.npy", J)
    os.replace(dest + ".tmp.npy", dest)


def wsm(rel, esc, bb, out):
    if os.path.exists(f"{out}/OK"):
        return True
    log = f"{out}.log"
    cmd = [PY, "-m", "vesuvius.neural_tracing.winding_models.atlas_surface.infer_volume",
           "--volume", f"{HTTP}/{rel}", "--volume-scale", str(esc), "--ckpt", CKPT, "--out", out,
           "--bbox", *map(str, bb), "--no-tifxyz", "--phase-dtype", "float16", "--gpus", "0",
           "--cache-dir", "/mnt/dados/wsm/cache", "--cache-writes", "--overwrite"]
    subprocess.run(cmd, cwd=VILLA, env=dict(os.environ, PYTHONPATH="vesuvius/src:./dinovol"),
                   stdout=open(log, "w"), stderr=subprocess.STDOUT)
    if "DONE" not in open(log).read():
        return False
    open(f"{out}/OK", "w").write("ok")
    return True


def ja_medidos():
    if not os.path.exists(CSV):
        return set()
    return {r["id"] for r in csv.DictReader(open(CSV))}


if __name__ == "__main__":
    os.makedirs(OUT2, exist_ok=True)
    so = sys.argv[1:]
    feitos = ja_medidos()
    # ordem: primeiro todos os cubos de todos os rolos para cada fracao (resultado parcial equilibrado)
    plano = []
    for nome, rel, esc, vox in ROLOS:
        if so and nome not in so:
            continue
        a, b = faixa_papiro(rel, esc)
        print(nome, "papiro z", a, b, flush=True)
        plano.append((nome, rel, esc, vox, "z50", None, (a, b)))
        for fr in FRACS:
            plano.append((nome, rel, esc, vox, f"z{int(fr*100)}", int(a + fr * (b - a)), (a, b)))
    plano.sort(key=lambda t: (t[4] != "z50", t[4], t[0]))
    for nome, rel, esc, vox, tag, zc, (pa, pb) in plano:
        cid = f"{nome}_{tag}"
        if cid in feitos:
            continue
        if tag == "z50":
            out = f"{OUT1}/{nome}"
            import zarr
            bb, frac = tuple(zarr.open_group(f"{out}/fields.zarr", mode="r").attrs["bbox_zyx"]), float("nan")
        else:
            out = f"{OUT2}/{cid}"
            bb, frac = janela(rel, esc, zc)
            print(cid, "cubo", bb, "papiro na janela %.3f" % frac, flush=True)
            if not wsm(rel, esc, bb, out):
                print("  WSM FALHOU", cid, flush=True)
                continue
        try:
            tensor_ct(rel, esc, bb, f"{out}/st_J.npy")
            r = subprocess.run([PY, f"{AQUI}/mc_teste2.py", f"{out}/fields.zarr", "--out", f"{out}/mc2", "--q",
                                "--st", f"{out}/st_J.npy"], capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError("mc_teste2: " + r.stderr[-300:])
            mc = json.load(open(f"{out}/mc2_resumo.json"))
            integ = mede(out, bb, vox)
        except Exception as e:  # registra e segue
            print("  MEDIDA FALHOU", cid, repr(e)[:300], flush=True)
            continue
        res = dict(id=cid, rolo=nome, fatia=tag, escala=esc, um=vox, cubo=" ".join(map(str, bb)),
                   papiro_z=f"{pa}-{pb}", papiro_janela=round(frac, 3), **integ,
                   **{f"mc_{k}": v for k, v in mc.items() if k not in ("zarr",)})
        print("  ", {k: res[k] for k in ("id", "frac_area_ge006", "mc_cosQ_frac09", "mc_cosCT_frac09")}, flush=True)
        novo = not os.path.exists(CSV)
        with open(CSV, "a", newline="") as f:
            w = csv.DictWriter(f, list(res), extrasaction="ignore")
            if novo:
                w.writeheader()
            w.writerow(res)
    print("FIM")
