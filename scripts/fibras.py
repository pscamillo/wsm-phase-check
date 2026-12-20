#!/usr/bin/env python3
"""PREREG_WSM_FIBRAS: a fase do WSM v3 mantem fibras tracadas a mao numa volta so?
E o termometro (Q e CT) preve onde nao mantem?

Para cada rolo: 4 cubos de 1024^3 (nivel 2 = ~9,6 um) escolhidos pela maior
quantidade de fibra humana (guloso, sem sobreposicao). Em cada cubo: WSM v3,
tensor do CT, mc_teste2 (termometro do cubo) e, por pedaco de fibra dentro do cubo:
  LEN   = fracao das amostras com |fase - mediana| < 0,25 volta (fase crua, trilinear)
  q09   = fracao das amostras com |cos(grad fase, direcao Q)| > 0,9
  ct09  = idem com a direcao do tensor de estrutura do CT
  band  = mediana da band do WSM nas amostras (checagem de referencial)
Retomavel. Uso (de ~/challenges/vesuvius/wsm_bench):
  PYTHONPATH=$V/vesuvius/src:$V/dinovol python fibras.py [rolos...]"""
import csv
import json
import os
import sqlite3
import subprocess
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_wsm import arr  # noqa: E402
from bench_v2 import PY, tensor_ct, wsm  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
FIB = f"{AQUI}/fibras"
OUT = "/mnt/dados/wsm/fibras"
N, NCUBOS, PASSO_AMOSTRA = 1024, 4, 8  # cubo e passo das amostras em voxels de nivel 2
ROLOS = {  # nome: (volume relativo no bucket, banco de fibras)
    "PHerc0139": ("PHerc0139/volumes/20260102150214-2.399um-0.2m-78keV-masked.zarr",
                  "PHerc0139/objects-hosted-v21.vcobj"),
    "PHerc1451": ("PHerc1451/volumes/20260319101107-2.399um-0.2m-78keV-masked.zarr",
                  "PHerc1451/objects-hosted-v22.vcobj"),
    "PHerc0332": ("PHerc0332/volumes/20251211183505-2.399um-0.2m-78keV-masked.zarr",
                  "PHerc0332/objects-hosted-v22.vcobj"),
    "PHercParis4": ("PHercParis4/volumes/20260411134726-2.400um-0.2m-78keV-masked.zarr",
                    "PHercParis4/objects-hosted-v22-2026-12-18.vcobj"),
}
ESC = 2


def fibras(db):
    """nome -> (n,3) pontos x,y,z no nivel 0 (como kfit/score.py do fibre-fit)."""
    c = sqlite3.connect(db)
    def chunk(h):
        r = c.execute("select data from geometry_chunks where hash=?", (bytes.fromhex(h),)).fetchone()
        return r[0] if r else None
    out = {}
    q = ("select o.name, o.geometry_manifest from objects o join fibers f on f.object_id=o.id "
         "where o.kind='fiber' and o.state=0")
    for name, man in c.execute(q):
        if not man:
            continue
        a = json.loads(man)["arrays"].get("line_points")
        if not a:
            continue
        bs = [chunk(h) for h in a["chunks"]]
        if any(x is None for x in bs):
            continue
        out[name] = np.frombuffer(b"".join(bs), dtype=a["dtype"]).reshape(a["shape"]).astype(np.float64)
    return out


def amostra(p_xyz_l0):
    """Reamostra a fibra a cada PASSO_AMOSTRA voxels de nivel 2; devolve zyx no nivel 2."""
    p = p_xyz_l0[:, ::-1] / 4.0
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    ok = np.r_[True, np.diff(s) > 0]
    if s[-1] < PASSO_AMOSTRA:
        return np.zeros((0, 3))
    u = np.arange(0, s[-1], PASSO_AMOSTRA)
    return np.stack([np.interp(u, s[ok], p[ok, i]) for i in range(3)], 1)


def escolhe_cubos(pts, shape):
    """Guloso: cubo 1024^3 (cantos em grade de 128) com mais amostras, sem sobrepor os ja escolhidos."""
    P = 128
    nb = np.ceil(np.array(shape) / P).astype(int)
    H, _ = np.histogramdd(pts, bins=[np.arange(n + 1) * P for n in nb])
    k = N // P
    lim = np.maximum((np.array(shape) - N) // P, 0)
    escolhidos = []
    for _ in range(NCUBOS):
        S = np.zeros(np.array(H.shape) + 1)
        S[1:, 1:, 1:] = H.cumsum(0).cumsum(1).cumsum(2)
        i, j, l = np.meshgrid(*[np.arange(0, x + 1) for x in lim], indexing="ij")
        soma = (S[i + k, j + k, l + k] - S[i, j + k, l + k] - S[i + k, j, l + k] - S[i + k, j + k, l]
                + S[i, j, l + k] + S[i, j + k, l] + S[i + k, j, l] - S[i, j, l])
        if soma.max() <= 0:
            break
        c = np.unravel_index(np.argmax(soma), soma.shape)
        escolhidos.append((tuple(int(x) * P for x in c), int(soma.max())))
        H[c[0]:c[0] + k, c[1]:c[1] + k, c[2]:c[2] + k] = 0  # sem sobreposicao
    return escolhidos


def eixo_principal(M6, idx, traco_zero):
    """Autovetor do maior autovalor; M6 = 5 canais Q (traco zero) ou 6 canais J."""
    v = [np.asarray(M6[j][tuple(idx.T)], np.float32) for j in range(M6.shape[0])]
    M = np.empty((len(idx), 3, 3), np.float32)
    if traco_zero:
        qz, qy, qzy, qzx, qyx = v
        M[:, 0, 0], M[:, 1, 1], M[:, 2, 2] = qz, qy, -(qz + qy)
    else:
        jz, jy, jx, qzy, qzx, qyx = v
        M[:, 0, 0], M[:, 1, 1], M[:, 2, 2] = jz, jy, jx
    M[:, 0, 1] = M[:, 1, 0] = qzy
    M[:, 0, 2] = M[:, 2, 0] = qzx
    M[:, 1, 2] = M[:, 2, 1] = qyx
    return np.linalg.eigh(M)[1][:, :, -1]


def mede_pecas(out, bb, pecas):
    import zarr
    g = zarr.open_group(f"{out}/fields.zarr", mode="r")
    z0, y0, x0, z1, y1, x1 = bb
    ph = np.asarray(g["phase"][z0 // 2:z1 // 2, y0 // 2:y1 // 2, x0 // 2:x1 // 2]).astype(np.float32)
    sh = np.array(ph.shape)
    band = np.asarray(g["band"][z0:z1:2, y0:y1:2, x0:x1:2]).astype(np.float32)[:sh[0], :sh[1], :sh[2]] / 255
    Q = np.asarray(g["Q"][:, z0 // 2:z0 // 2 + sh[0], y0 // 2:y0 // 2 + sh[1], x0 // 2:x0 // 2 + sh[2]]).astype(np.float32) / 127
    J = np.load(f"{out}/st_J.npy", mmap_mode="r")
    sup = np.isfinite(ph)
    phf = np.where(sup, ph, np.nanmean(ph))
    grad = np.stack(np.gradient(gaussian_filter(phf, 1.0)), 0)
    linhas = []
    for nome, s in pecas:
        h = (s - np.array([z0, y0, x0])) / 2.0  # meia resolucao, relativo ao cubo
        dentro = np.all((h >= 1) & (h <= sh - 2), 1)
        h = h[dentro]
        if len(h) < 20:
            continue
        f = map_coordinates(phf, h.T, order=1)
        okf = map_coordinates(sup.astype(np.float32), h.T, order=1) > 0.99
        h, f = h[okf], f[okf]
        if len(h) < 20:
            continue
        idx = np.clip(np.rint(h).astype(int), 0, sh - 1)
        gv = grad[(slice(None),) + tuple(idx.T)].T
        gv /= np.linalg.norm(gv, axis=1, keepdims=True) + 1e-12
        cq = np.abs(np.einsum("ij,ij->i", gv, eixo_principal(Q, idx, True)))
        cj = np.abs(np.einsum("ij,ij->i", gv, eixo_principal(J, np.clip(idx, 0, np.array(J.shape[1:]) - 1), False)))
        linhas.append(dict(fibra=nome, amostras=len(h),
                           LEN=round(float(np.mean(np.abs(f - np.median(f)) < 0.25)), 4),
                           spread_iqr=round(float(np.subtract(*np.percentile(f, [75, 25]))), 4),
                           q09=round(float(np.mean(cq > 0.9)), 4), ct09=round(float(np.mean(cj > 0.9)), 4),
                           band_med=round(float(np.median(band[tuple(idx.T)])), 4)))
    return linhas


def grava(path, rows):
    if not rows:
        return
    novo = not os.path.exists(path)
    with open(path, "a", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), extrasaction="ignore")
        if novo:
            w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    so = sys.argv[1:]
    feitos = set()
    if os.path.exists(f"{AQUI}/fibras_cubos.csv"):
        feitos = {r["cubo_id"] for r in csv.DictReader(open(f"{AQUI}/fibras_cubos.csv"))}
    for nome, (rel, banco) in ROLOS.items():
        if so and nome not in so:
            continue
        shape = arr(rel, ESC).shape
        F = fibras(f"{FIB}/{banco}")
        amos = {n: amostra(p) for n, p in F.items()}
        amos = {n: a for n, a in amos.items() if len(a)}
        todos = np.concatenate(list(amos.values()))
        fora = np.mean(np.any((todos < 0) | (todos >= np.array(shape)), 1))
        print(nome, "volume nivel 2", shape, "fibras", len(amos), "amostras", len(todos),
              "fora do volume %.3f" % fora, flush=True)
        cubos = escolhe_cubos(todos[np.all((todos >= 0) & (todos < np.array(shape)), 1)], shape)
        json.dump(dict(rolo=nome, volume=rel, banco=banco, shape=list(shape),
                       cubos=[dict(canto=c, amostras=n) for c, n in cubos]),
                  open(f"{OUT}/{nome}_cubos.json", "w"), indent=1)
        for i, (c, n) in enumerate(cubos):
            cid = f"{nome}_c{i}"
            if cid in feitos:
                continue
            bb = tuple(c) + tuple(x + N for x in c)
            out = f"{OUT}/{cid}"
            print(cid, "cubo", bb, "amostras de fibra", n, flush=True)
            if not wsm(rel, ESC, bb, out):
                print("  WSM FALHOU", cid, flush=True)
                continue
            try:
                tensor_ct(rel, ESC, bb, f"{out}/st_J.npy")
                r = subprocess.run([PY, f"{AQUI}/mc_teste2.py", f"{out}/fields.zarr", "--out", f"{out}/mc2", "--q",
                                    "--st", f"{out}/st_J.npy"], capture_output=True, text=True)
                if r.returncode:
                    raise RuntimeError("mc_teste2: " + r.stderr[-300:])
                mc = json.load(open(f"{out}/mc2_resumo.json"))
                pecas = mede_pecas(out, bb, list(amos.items()))
            except Exception as e:
                print("  MEDIDA FALHOU", cid, repr(e)[:300], flush=True)
                continue
            for p in pecas:
                p.update(rolo=nome, cubo_id=cid)
            grava(f"{AQUI}/fibras_pecas.csv", pecas)
            Ls = np.array([p["LEN"] for p in pecas]); W = np.array([p["amostras"] for p in pecas])
            res = dict(cubo_id=cid, rolo=nome, cubo=" ".join(map(str, bb)), pecas=len(pecas),
                       amostras=int(W.sum()) if len(W) else 0,
                       LEN_medio=round(float((Ls * W).sum() / W.sum()), 4) if len(W) else float("nan"),
                       band_med_fibras=round(float(np.median([p["band_med"] for p in pecas])), 4) if pecas else float("nan"),
                       cosQ_frac09=mc.get("cosQ_frac09"), cosCT_frac09=mc.get("cosCT_frac09"))
            grava(f"{AQUI}/fibras_cubos.csv", [res])
            print("  ", res, flush=True)
    print("FIM")
