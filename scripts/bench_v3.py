#!/usr/bin/env python3
"""PREREG_WSM_FRUSTRADAS: 2 cubos novos por rolo (40% e 60% da faixa de papiro), mesma regra de
janela e mesmo comando do WSM do bench v2. Por cubo: offset_stats do phase_sync.json (estagio 2 do
infer_volume), termometro Q e CT com e sem as faces do corte (mc_teste3.py), sobreposicao em z com
os cubos do v2 (descoberta). Retomavel. Uso: python bench_v3.py   (de ~/challenges/vesuvius/wsm_bench)"""
import csv
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_v2 import PY, ROLOS, faixa_papiro, janela, tensor_ct, wsm  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT3, OUT2 = "/mnt/dados/wsm/bench3", "/mnt/dados/wsm/bench2"
CSV = f"{AQUI}/resultados_v3.csv"
FRACS = (0.40, 0.60)


def sobreposicao_v2(nome, bb):
    """maior fracao do eixo z deste cubo coberta por um cubo do v2 do mesmo rolo."""
    import zarr
    m = 0.0
    for t in ("z15", "z30", "z70", "z85"):
        p = f"{OUT2}/{nome}_{t}/fields.zarr"
        if os.path.isdir(p):
            o = zarr.open_group(p, mode="r").attrs["bbox_zyx"]
            m = max(m, max(0, min(bb[3], o[3]) - max(bb[0], o[0])) / (bb[3] - bb[0]))
    return round(m, 3)


if __name__ == "__main__":
    os.makedirs(OUT3, exist_ok=True)
    feitos = {r["id"] for r in csv.DictReader(open(CSV))} if os.path.exists(CSV) else set()
    plano = []
    for nome, rel, esc, vox in ROLOS:
        a, b = faixa_papiro(rel, esc)
        for fr in FRACS:
            plano.append((nome, rel, esc, f"z{int(fr * 100)}", int(a + fr * (b - a))))
    plano.sort(key=lambda t: (t[3], t[0]))
    for nome, rel, esc, tag, zc in plano:
        cid = f"{nome}_{tag}"
        if cid in feitos:
            continue
        out = f"{OUT3}/{cid}"
        bb, _ = janela(rel, esc, zc)
        print(cid, "cubo", bb, flush=True)
        if not wsm(rel, esc, bb, out):
            print("  WSM FALHOU", cid, flush=True)
            continue
        try:
            tensor_ct(rel, esc, bb, f"{out}/st_J.npy")
            r = subprocess.run([PY, f"{AQUI}/mc_teste3.py", f"{out}/fields.zarr", "--out", f"{out}/mc3", "--q",
                                "--st", f"{out}/st_J.npy", "--umb", f"{out}/phase_sync.json"], capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError("mc_teste3: " + r.stderr[-300:])
            mc = json.load(open(f"{out}/mc3_resumo.json"))
            s = json.load(open(f"{out}/phase_sync.json")); o = s.get("offset_stats") or {}
        except Exception as e:
            print("  MEDIDA FALHOU", cid, repr(e)[:300], flush=True)
            continue
        res = dict(id=cid, rolo=nome, fatia=tag, cubo=" ".join(map(str, bb)), sobrep_v2=sobreposicao_v2(nome, bb),
                   arestas=o.get("edges", 0), frustradas=o.get("frustrated_omitted", 0),
                   frac_frustradas=round(o.get("frustrated_omitted", 0) / max(o.get("edges", 1), 1), 5),
                   cortadas=o.get("branch_cut_omitted", 0), res_med=o.get("edge_residual_median_abs"),
                   res_p95=o.get("edge_residual_p95_abs"), travados=o.get("ridge_locked_tiles"),
                   tem_umbilico=bool(s.get("umbilicus_curve")),
                   **{k: mc.get(k) for k in ("cosQ_frac09", "cosQ_frac09_sem_corte", "cosCT_frac09",
                                             "cosCT_frac09_sem_corte", "frac_area_perto_corte")})
        print("  ", {k: res[k] for k in ("id", "sobrep_v2", "frac_frustradas", "cosQ_frac09_sem_corte",
                                        "cosCT_frac09_sem_corte")}, flush=True)
        novo = not os.path.exists(CSV)
        with open(CSV, "a", newline="") as f:
            w = csv.DictWriter(f, list(res))
            if novo:
                w.writeheader()
            w.writerow(res)
    print("FIM")
