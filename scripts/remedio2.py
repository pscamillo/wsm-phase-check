#!/usr/bin/env python3
"""PREREG_WSM_REMEDIO2: --overlap 76 nos cubos novos do bench3 (alarme, perdidos, controles por regra fixa).
Mesmo bbox/checkpoint/opcoes do bench v3. Mede offset_stats e Q/CT sem corte (mc_teste3.py, st_J do cubo
original). Saida /mnt/dados/wsm/remedio2/<cubo>__ov76, resultados_remedio2.csv. Retomavel.
Uso (de ~/challenges/vesuvius/wsm_bench):
  python remedio2.py --plano     # so mostra a selecao, nao roda nada
  python remedio2.py             # roda"""
import csv
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_v2 import PY, ROLOS  # noqa: E402
from bench_wsm import CKPT, HTTP, VILLA  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT3 = "/mnt/dados/wsm/bench3"
OUTR = "/mnt/dados/wsm/remedio2"
CSV = f"{AQUI}/resultados_remedio2.csv"
LIMIAR, RUIM = 0.05, 0.85


def selecao():
    V = list(csv.DictReader(open(f"{AQUI}/resultados_v3.csv")))
    fr = lambda r: float(r["frac_frustradas"])
    q = lambda r: float(r["cosQ_frac09_sem_corte"])
    alarme = sorted((r["id"] for r in V if fr(r) >= LIMIAR))
    perdidos = sorted((r["id"] for r in V if fr(r) < LIMIAR and q(r) < RUIM))
    resto = sorted((r for r in V if fr(r) < LIMIAR), key=q, reverse=True)
    controles = [r["id"] for r in resto[:2]]
    info = {r["id"]: (fr(r), q(r)) for r in V}
    return [("alarme", c) for c in alarme] + [("perdido", c) for c in perdidos] + \
           [("controle", c) for c in controles], info


def mede(cid, d, grupo, braco):
    sj = f"{OUT3}/{cid}/st_J.npy"
    r = subprocess.run([PY, f"{AQUI}/mc_teste3.py", f"{d}/fields.zarr", "--out", f"{d}/mc3", "--q", "--st", sj,
                        "--umb", f"{d}/phase_sync.json"], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-300:])
    mc = json.load(open(f"{d}/mc3_resumo.json"))
    o = (json.load(open(f"{d}/phase_sync.json")).get("offset_stats") or {})
    return dict(cubo=cid, grupo=grupo, braco=braco,
                frustradas=o.get("frustrated_omitted"), arestas=o.get("edges"),
                frac_frustradas=round(o.get("frustrated_omitted", 0) / max(o.get("edges", 1), 1), 5),
                res_med=o.get("edge_residual_median_abs"), Q_sc=mc["cosQ_frac09_sem_corte"],
                CT_sc=mc["cosCT_frac09_sem_corte"], Q=mc["cosQ_frac09"])


if __name__ == "__main__":
    plano, info = selecao()
    print("selecao (grupo, cubo, frustradas% e Q sem corte no overlap 38):")
    for g, c in plano:
        print(f"  {g:9s} {c:18s} {100 * info[c][0]:6.2f}%  Q {info[c][1]:.4f}")
    if "--plano" in sys.argv:
        sys.exit(0)
    import zarr
    os.makedirs(OUTR, exist_ok=True)
    feitos = {(r["cubo"], r["braco"]) for r in csv.DictReader(open(CSV))} if os.path.exists(CSV) else set()
    for grupo, cid in plano:
        nome = cid.rsplit("_z", 1)[0]
        _, rel, esc, _ = next(r for r in ROLOS if r[0] == nome)
        base = f"{OUT3}/{cid}"
        bb = list(zarr.open_group(f"{base}/fields.zarr", mode="r").attrs["bbox_zyx"])
        for braco in ("base", "ov76"):
            if (cid, braco) in feitos:
                continue
            d = base if braco == "base" else f"{OUTR}/{cid}__ov76"
            if braco == "ov76" and not os.path.exists(f"{d}/OK"):
                cmd = [PY, "-m", "vesuvius.neural_tracing.winding_models.atlas_surface.infer_volume",
                       "--volume", f"{HTTP}/{rel}", "--volume-scale", str(esc), "--ckpt", CKPT, "--out", d,
                       "--bbox", *map(str, bb), "--no-tifxyz", "--phase-dtype", "float16", "--gpus", "0",
                       "--cache-dir", "/mnt/dados/wsm/cache", "--cache-writes", "--overwrite",
                       "--overlap", "76"]
                print(cid, braco, "rodando", flush=True)
                subprocess.run(cmd, cwd=VILLA, env=dict(os.environ, PYTHONPATH="vesuvius/src:./dinovol"),
                               stdout=open(f"{d}.log", "w"), stderr=subprocess.STDOUT)
                if "DONE" not in open(f"{d}.log").read():
                    print("  FALHOU", cid, braco, "veja", f"{d}.log", flush=True)
                    continue
                open(f"{d}/OK", "w").write("ok")
            try:
                res = mede(cid, d, grupo, braco)
            except Exception as e:
                print("  MEDIDA FALHOU", cid, braco, repr(e)[:200], flush=True)
                continue
            print("  ", res, flush=True)
            novo = not os.path.exists(CSV)
            with open(CSV, "a", newline="") as fh:
                w = csv.DictWriter(fh, list(res))
                if novo:
                    w.writeheader()
                w.writerow(res)
    print("FIM")
