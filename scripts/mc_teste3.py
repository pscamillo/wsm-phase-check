#!/usr/bin/env python3
"""v3 (exploratorio): igual ao mc_teste2.py, mais --umb phase_sync.json: tambem mede o
termometro Q EXCLUINDO as faces a menos de --raio-corte voxels cheios do plano do corte radial
(branch cut do infer_volume: y = y_umb(z), x > x_umb(z)). Saidas novas: cosQ_frac09_sem_corte,
cosQ_frac09_perto_corte, frac_area_perto_corte.

v2: igual ao mc_teste.py (selado), mais --st: alinhamento com o tensor de
estrutura do proprio CT (st_J.npy de st_ct.py), nas MESMAS faces sorteadas do Q.

Teste descritivo: superficies da fase do WSM por marching cubes 3D
(mesma ideia do extract_surface do winding-field) contra fragmentacao.

Para cada nivel inteiro k da fase no cubo do bench:
  - pedacos conectados da malha e suas areas (cm2)
  - quanto da area cai em cima do papiro (band > 0.5 e > 0.3)
Sem leitura de tinta. Uso:
  python mc_teste.py /mnt/dados/wsm/bench/PHerc1447/fields.zarr --out mc_1447
"""
import argparse
import json
import time

import numpy as np
import zarr
from scipy.ndimage import binary_dilation, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes

p = argparse.ArgumentParser()
p.add_argument("zarr")
p.add_argument("--out", required=True, help="prefixo dos arquivos de saida")
p.add_argument("--sigma", type=float, default=2.0,
               help="suavizacao da fase em voxels de meia resolucao (2 = 4 vx cheios)")
p.add_argument("--min-cm2", type=float, default=0.06)
p.add_argument("--q", action="store_true", help="mede alinhamento da superficie com o campo Q do WSM")
p.add_argument("--st", help="st_J.npy (6,z,y,x: Jzz Jyy Jxx Jzy Jzx Jyx) do CT em meia resolucao")
p.add_argument("--umb", help="phase_sync.json do infer_volume (umbilicus_curve)")
p.add_argument("--raio-corte", type=float, default=24.0, help="voxels cheios")
p.add_argument("--q-amostra", type=int, default=200000, help="faces sorteadas por nivel para o teste Q")
A = p.parse_args()

t0 = time.time()
g = zarr.open_group(A.zarr, mode="r")
z0, y0, x0, z1, y1, x1 = g.attrs["bbox_zyx"]
d = int(g.attrs.get("q_phase_downsample", 2))
um = float(g["phase"].attrs["voxel_size_um"])          # um por voxel de meia resolucao
cm2 = (um * 1e-4) ** 2                                  # area de 1 voxel^2 em cm2

ph = np.asarray(g["phase"][z0 // d:z1 // d, y0 // d:y1 // d, x0 // d:x1 // d]).astype(np.float32)
nz, ny, nx = ph.shape
bd = np.asarray(g["band"][z0:z0 + nz * d, y0:y0 + ny * d, x0:x0 + nx * d])
nz, ny, nx = (min(nz, bd.shape[0] // d), min(ny, bd.shape[1] // d), min(nx, bd.shape[2] // d))
ph = ph[:nz, :ny, :nx]
bd = bd[:nz * d, :ny * d, :nx * d]
# band em meia resolucao: maximo de cada bloco 2x2x2 (a folha e fina)
band = bd.reshape(nz, d, ny, d, nx, d).max(axis=(1, 3, 5)).astype(np.float32) / 255.0
del bd

Q = None
if A.q:
    Q = np.asarray(g["Q"][:, z0 // d:z0 // d + nz, y0 // d:y0 // d + ny, x0 // d:x0 // d + nx]).astype(np.float32) / 127.0
ST = np.load(A.st, mmap_mode="r") if A.st else None
rng = np.random.default_rng(0)
qacc = dict(w=[], c=[], b=[], gr=[], s=[], pc=[])
U = None
if A.umb:
    _u = json.load(open(A.umb)).get("umbilicus_curve")
    U = np.asarray(_u, float) if _u else None
ORIG = np.array([z0 // d, y0 // d, x0 // d], float)


def perto_corte(cc):
    """faces (centro em meia resolucao, local) a menos de raio do semiplano do corte."""
    if U is None:
        return np.zeros(len(cc), bool)
    full = (cc + ORIG) * d
    uy = np.interp(full[:, 0], U[:, 0], U[:, 1]); ux = np.interp(full[:, 0], U[:, 0], U[:, 2])
    dy = full[:, 1] - uy; dx = full[:, 2] - ux
    dist = np.where(dx > 0, np.abs(dy), np.hypot(dx, dy))
    return dist < A.raio_corte

sup = np.isfinite(ph)
print(f"fase {ph.shape}, {um} um/vx, validos {sup.mean():.3f}, carga {time.time()-t0:.0f}s", flush=True)
if not sup.all():
    ph = np.where(sup, ph, np.nanmean(ph))
if A.sigma > 0:
    ph = gaussian_filter(ph, A.sigma)
ruim = binary_dilation(~sup, iterations=2) if not sup.all() else None

kmin, kmax = int(np.ceil(ph[sup].min())), int(np.floor(ph[sup].max()))
linhas, todas_areas = [], []
tot = dict(area=0.0, b05=0.0, b03=0.0, area_g=0.0, b05_g=0.0, area_p=0.0, b05_p=0.0)

for k in range(kmin, kmax + 1):
    perto = np.abs(ph - k) < 1.5
    if not perto.any():
        continue
    idx = [np.flatnonzero(perto.any(axis=ax)) for ax in ((1, 2), (0, 2), (0, 1))]
    lo = [max(int(i[0]) - 1, 0) for i in idx]
    hi = [min(int(i[-1]) + 2, s) for i, s in zip(idx, ph.shape)]
    sub = ph[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]]
    if min(sub.shape) < 2 or not sub.min() < k < sub.max():
        continue
    try:
        v, f, _, _ = marching_cubes(sub, level=float(k), allow_degenerate=False)
    except (ValueError, RuntimeError):
        continue
    v += np.array(lo, dtype=v.dtype)
    vi = np.clip(np.rint(v).astype(int), 0, np.array(ph.shape) - 1)
    if ruim is not None:
        okv = ~ruim[tuple(vi.T)]
        f = f[okv[f].all(1)]
    if not len(f):
        continue
    tri = v[f]
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2 * cm2
    bv = band[tuple(vi.T)]
    bf = bv[f].mean(1)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    G = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v), len(v)))
    nc, lab = connected_components(G, directed=False)
    fl = lab[f[:, 0]]
    ca = np.bincount(fl, weights=area, minlength=nc)
    ca = ca[ca > 0]
    grande = np.isin(fl, np.flatnonzero(np.bincount(fl, weights=area, minlength=nc) >= A.min_cm2))
    at = area.sum()
    cmed = float("nan")
    if Q is not None:
        m = min(len(f), A.q_amostra)
        sel = rng.choice(len(f), m, replace=False) if m < len(f) else np.arange(len(f))
        t = tri[sel]
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
        c = np.clip(np.rint(t.mean(1)).astype(int), 0, np.array(ph.shape) - 1)
        qz, qy, qzy, qzx, qyx = (Q[j][tuple(c.T)] for j in range(5))
        M = np.empty((m, 3, 3), np.float32)
        M[:, 0, 0], M[:, 1, 1], M[:, 2, 2] = qz, qy, -(qz + qy)
        M[:, 0, 1] = M[:, 1, 0] = qzy
        M[:, 0, 2] = M[:, 2, 0] = qzx
        M[:, 1, 2] = M[:, 2, 1] = qyx
        _, ev = np.linalg.eigh(M)
        cos = np.abs(np.einsum("ij,ij->i", nrm, ev[:, :, -1]))
        w = area[sel] * (len(f) / m)
        qacc["pc"].append(perto_corte(t.mean(1))); qacc["w"].append(w); qacc["c"].append(cos); qacc["b"].append(bf[sel]); qacc["gr"].append(grande[sel])
        cmed = float(np.median(cos))
        if ST is not None:
            cs = np.clip(c, 0, np.array(ST.shape[1:]) - 1)
            jz, jy, jx, jzy, jzx, jyx = (np.asarray(ST[j][tuple(cs.T)], np.float32) for j in range(6))
            Ms = np.empty((m, 3, 3), np.float32)
            Ms[:, 0, 0], Ms[:, 1, 1], Ms[:, 2, 2] = jz, jy, jx
            Ms[:, 0, 1] = Ms[:, 1, 0] = jzy
            Ms[:, 0, 2] = Ms[:, 2, 0] = jzx
            Ms[:, 1, 2] = Ms[:, 2, 1] = jyx
            _, evs = np.linalg.eigh(Ms)
            qacc["s"].append(np.abs(np.einsum("ij,ij->i", nrm, evs[:, :, -1])))
    r = dict(k=k, n_pedacos=int(len(ca)), area_cm2=round(float(at), 4),
             frac_ge=round(float(ca[ca >= A.min_cm2].sum() / at), 4),
             maior_cm2=round(float(ca.max()), 4),
             frac_band05=round(float(area[bf > 0.5].sum() / at), 4),
             frac_band03=round(float(area[bf > 0.3].sum() / at), 4))
    linhas.append(r)
    todas_areas.extend(ca.tolist())
    tot["area"] += at
    tot["b05"] += area[bf > 0.5].sum()
    tot["b03"] += area[bf > 0.3].sum()
    tot["area_g"] += area[grande].sum()
    tot["b05_g"] += area[grande & (bf > 0.5)].sum()
    tot["area_p"] += area[~grande].sum()
    tot["b05_p"] += area[~grande & (bf > 0.5)].sum()
    print(f"k={k:4d} pedacos={r['n_pedacos']:4d} area={r['area_cm2']:7.3f} "
          f"frac_ge={r['frac_ge']:.3f} maior={r['maior_cm2']:.3f} band>.5={r['frac_band05']:.3f} cosQ={cmed:.3f}", flush=True)

ta = np.array(todas_areas)
res = dict(
    zarr=A.zarr, sigma=A.sigma, niveis=len(linhas),
    n_pedacos=int(len(ta)),
    area_mediana_cm2=round(float(np.median(ta)), 4),
    area_total_cm2=round(float(tot["area"]), 2),
    frac_area_ge006=round(float(ta[ta >= A.min_cm2].sum() / ta.sum()), 4),
    n_ge006=int((ta >= A.min_cm2).sum()),
    maior_cm2=round(float(ta.max()), 3),
    frac_band05=round(float(tot["b05"] / tot["area"]), 4),
    frac_band03=round(float(tot["b03"] / tot["area"]), 4),
    frac_band05_grandes=round(float(tot["b05_g"] / max(tot["area_g"], 1e-12)), 4),
    frac_band05_pequenos=round(float(tot["b05_p"] / max(tot["area_p"], 1e-12)), 4),
    segundos=round(time.time() - t0),
)
if Q is not None and qacc["w"]:
    w, c, b, gr = (np.concatenate(qacc[k]) for k in ("w", "c", "b", "gr"))
    pc = np.concatenate(qacc["pc"])
    if qacc["s"]:
        cst = np.concatenate(qacc["s"])
        def frs(msk, lim=0.9):
            return round(float(w[msk & (cst > lim)].sum() / max(w[msk].sum(), 1e-12)), 4)
        tud = np.ones(len(w), bool)
        res.update(cosCT_frac09=frs(tud), cosCT_frac07=frs(tud, 0.7),
                   cosCT_frac09_na_folha=frs(b > 0.5), cosCT_frac09_fora_folha=frs(b <= 0.5),
                   cosQCT_frac09=round(float(w[(c > 0.9) == (cst > 0.9)].sum() / w.sum()), 4),
                   cosCT_frac09_sem_corte=frs(~pc))
    def fr(msk, lim=0.9):
        return round(float(w[msk & (c > lim)].sum() / max(w[msk].sum(), 1e-12)), 4)
    tudo = np.ones(len(w), bool)
    res.update(cosQ_frac09_sem_corte=fr(~pc), cosQ_frac09_perto_corte=fr(pc) if pc.any() else None,
               frac_area_perto_corte=round(float(w[pc].sum() / w.sum()), 4), tem_umbilico=U is not None)
    res.update(
        cosQ_frac09=fr(tudo), cosQ_frac07=fr(tudo, 0.7),
        cosQ_frac09_na_folha=fr(b > 0.5), cosQ_frac09_fora_folha=fr(b <= 0.5),
        cosQ_frac09_grandes=fr(gr), cosQ_frac09_pequenos=fr(~gr),
    )
with open(A.out + "_niveis.json", "w") as fh:
    json.dump(linhas, fh, indent=1)
with open(A.out + "_resumo.json", "w") as fh:
    json.dump(res, fh, indent=1)
print("RESUMO", json.dumps(res))
