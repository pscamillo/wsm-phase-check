"""Label-free check of whether WSM v3 phase surfaces follow the papyrus sheets.

For every integer level k of the phase inside a cube, the level surface is
extracted with marching cubes. Each surface face is compared with two
orientation estimates of the sheet at that point:

* Q   - the sheet-orientation tensor predicted by the same WSM model;
* CT  - the structure tensor of the CT itself (no learning, optional).

The headline number is the area fraction of surface whose normal is within
~26 degrees (|cos| > 0.9) of the sheet normal. Surfaces that cut across
layers score low. Area in pieces >= 0.06 cm2 ("integrity") is reported too.

Two things come from infer_volume's own phase_sync.json (stage 2, free):
* the share of tile links dropped as "frustrated" (neighbouring tiles disagree
  on the phase sign) - the cheap alarm, see sync_stats();
* the umbilicus infer_volume estimated, if any: faces within `cut_radius`
  voxels of its radial branch-cut half-plane (y = y_umb(z), x > x_umb(z)) are
  left out of the alignment numbers, because the phase steps there by design.
"""
import json
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes


def load_cube(fields_zarr, bbox_zyx=None):
    """Read phase (half res), band max-pooled to half res, and Q for one WSM cube."""
    import zarr

    g = zarr.open_group(fields_zarr, mode="r")
    z0, y0, x0, z1, y1, x1 = bbox_zyx or g.attrs["bbox_zyx"]
    d = int(g.attrs.get("q_phase_downsample", 2))
    um = float(g["phase"].attrs["voxel_size_um"])
    ph = np.asarray(g["phase"][z0 // d:z1 // d, y0 // d:y1 // d, x0 // d:x1 // d]).astype(np.float32)
    nz, ny, nx = ph.shape
    bd = np.asarray(g["band"][z0:z0 + nz * d, y0:y0 + ny * d, x0:x0 + nx * d])
    nz, ny, nx = min(nz, bd.shape[0] // d), min(ny, bd.shape[1] // d), min(nx, bd.shape[2] // d)
    ph = ph[:nz, :ny, :nx]
    band = bd[:nz * d, :ny * d, :nx * d].reshape(nz, d, ny, d, nx, d).max(axis=(1, 3, 5)).astype(np.float32) / 255.0
    Q = np.asarray(g["Q"][:, z0 // d:z0 // d + nz, y0 // d:y0 // d + ny, x0 // d:x0 // d + nx]).astype(np.float32) / 127.0
    return dict(phase=ph, band=band, Q=Q, um=um, bbox=(z0, y0, x0, z1, y1, x1), down=d)


FLAG_FRUSTRATED = 0.05  # sealed rule: >= 5% frustrated links -> alignment < 0.85 in 5/5 blind cubes


def sync_stats(phase_sync_json):
    """Stage-2 statistics infer_volume already writes. No phase, no CT, no GPU."""
    s = json.load(open(phase_sync_json))
    o = s.get("offset_stats") or {}
    e, fr, cut = o.get("edges", 0), o.get("frustrated_omitted", 0), o.get("branch_cut_omitted", 0)
    f = fr / max(e, 1)
    return dict(links_used=e, links_frustrated=fr, links_cut=cut, frustrated_frac=round(f, 5),
                frustrated_frac_of_all=round(fr / max(e + fr + cut, 1), 5),
                residual_median=o.get("edge_residual_median_abs"), residual_p95=o.get("edge_residual_p95_abs"),
                umbilicus_estimated=bool(s.get("umbilicus_curve")),
                flag=bool(f >= FLAG_FRUSTRATED),
                umbilicus_curve=s.get("umbilicus_curve"))


def near_cut(c_half, origin_half, down, umb, radius):
    """Faces (half-res local coords) within `radius` full-res voxels of the branch-cut half-plane."""
    if not umb:
        return np.zeros(len(c_half), bool)
    U = np.asarray(umb, float)
    full = (c_half + np.asarray(origin_half, float)) * down
    uy = np.interp(full[:, 0], U[:, 0], U[:, 1]); ux = np.interp(full[:, 0], U[:, 0], U[:, 2])
    dy, dx = full[:, 1] - uy, full[:, 2] - ux
    return np.where(dx > 0, np.abs(dy), np.hypot(dx, dy)) < radius


def structure_tensor(ct, sigma_grad=1.0, sigma_int=3.0):
    """(6, z, y, x) float16: Jzz Jyy Jxx Jzy Jzx Jyx of a CT crop (any dtype)."""
    ct = np.asarray(ct, np.float32)
    ct = ct / max(float(ct.max()), 1e-6)
    g = [gaussian_filter(ct, sigma_grad, order=o) for o in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    J = np.empty((6,) + ct.shape, np.float16)
    for i, (a, b) in enumerate(((0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2))):
        J[i] = gaussian_filter(g[a] * g[b], sigma_int)
    return J


def _q_dirs(Q, c):
    qz, qy, qzy, qzx, qyx = (Q[j][tuple(c.T)] for j in range(5))
    M = np.empty((len(c), 3, 3), np.float32)
    M[:, 0, 0], M[:, 1, 1], M[:, 2, 2] = qz, qy, -(qz + qy)
    M[:, 0, 1] = M[:, 1, 0] = qzy
    M[:, 0, 2] = M[:, 2, 0] = qzx
    M[:, 1, 2] = M[:, 2, 1] = qyx
    return np.linalg.eigh(M)[1][:, :, -1]


def _j_dirs(J, c):
    c = np.clip(c, 0, np.array(J.shape[1:]) - 1)
    jz, jy, jx, jzy, jzx, jyx = (np.asarray(J[j][tuple(c.T)], np.float32) for j in range(6))
    M = np.empty((len(c), 3, 3), np.float32)
    M[:, 0, 0], M[:, 1, 1], M[:, 2, 2] = jz, jy, jx
    M[:, 0, 1] = M[:, 1, 0] = jzy
    M[:, 0, 2] = M[:, 2, 0] = jzx
    M[:, 1, 2] = M[:, 2, 1] = jyx
    return np.linalg.eigh(M)[1][:, :, -1]


def check(cube, J=None, sigma=2.0, min_cm2=0.06, sample=200_000, seed=0, verbose=False, umbilicus=None, cut_radius=24.0):
    """Marching cubes per integer phase level + alignment with Q (and CT, if J given).
    umbilicus: infer_volume's umbilicus_curve (zyx, full res); faces near its branch cut are excluded."""
    ph, band, Q, um = cube["phase"], cube["band"], cube["Q"], cube["um"]
    cm2 = (um * 1e-4) ** 2
    sup = np.isfinite(ph)
    if not sup.all():
        ph = np.where(sup, ph, np.nanmean(ph))
    if sigma > 0:
        ph = gaussian_filter(ph, sigma)
    bad = binary_dilation(~sup, iterations=2) if not sup.all() else None
    rng = np.random.default_rng(seed)
    acc = dict(w=[], q=[], j=[], b=[], big=[], cut=[])
    origin = [v // cube["down"] for v in cube["bbox"][:3]]
    areas, total = [], 0.0
    for k in range(int(np.ceil(ph[sup].min())), int(np.floor(ph[sup].max())) + 1):
        near = np.abs(ph - k) < 1.5
        if not near.any():
            continue
        idx = [np.flatnonzero(near.any(axis=ax)) for ax in ((1, 2), (0, 2), (0, 1))]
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
        if bad is not None:
            f = f[(~bad[tuple(vi.T)])[f].all(1)]
        if not len(f):
            continue
        tri = v[f]
        area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2 * cm2
        bf = band[tuple(vi.T)][f].mean(1)
        e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
        nc, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2),
                                       directed=False)
        fl = lab[f[:, 0]]
        ca_all = np.bincount(fl, weights=area, minlength=nc)
        big = np.isin(fl, np.flatnonzero(ca_all >= min_cm2))
        areas.extend(ca_all[ca_all > 0].tolist())
        total += area.sum()
        m = min(len(f), sample)
        sel = rng.choice(len(f), m, replace=False) if m < len(f) else np.arange(len(f))
        t = tri[sel]
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
        c = np.clip(np.rint(t.mean(1)).astype(int), 0, np.array(ph.shape) - 1)
        acc["q"].append(np.abs(np.einsum("ij,ij->i", nrm, _q_dirs(Q, c))))
        if J is not None:
            acc["j"].append(np.abs(np.einsum("ij,ij->i", nrm, _j_dirs(J, c))))
        acc["cut"].append(near_cut(t.mean(1), origin, cube["down"], umbilicus, cut_radius))
        acc["w"].append(area[sel] * (len(f) / m)); acc["b"].append(bf[sel]); acc["big"].append(big[sel])
        if verbose:
            print(f"k={k:4d} area={area.sum():7.3f} cm2  cosQ_med={np.median(acc['q'][-1]):.3f}", flush=True)
    a = np.array(areas)
    w, cq, b, nc_ = (np.concatenate(acc[x]) for x in ("w", "q", "b", "cut"))
    fr = lambda cos, msk, lim=0.9: round(float(w[msk & (cos > lim)].sum() / max(w[msk].sum(), 1e-12)), 4)
    every = ~nc_  # headline numbers leave out the branch-cut faces
    out = dict(levels_area_cm2=round(float(total), 2), pieces=int(len(a)),
               integrity_frac_ge006=round(float(a[a >= min_cm2].sum() / max(a.sum(), 1e-12)), 4),
               on_sheet_frac=round(float(w[b > 0.5].sum() / w.sum()), 4),
               q_aligned=fr(cq, every), q_aligned_on_sheet=fr(cq, every & (b > 0.5)), q_aligned_off_sheet=fr(cq, every & (b <= 0.5)),
               q_aligned_all_faces=fr(cq, np.ones(len(w), bool)), cut_area_frac=round(float(w[nc_].sum() / w.sum()), 4))
    if acc["j"]:
        cj = np.concatenate(acc["j"])
        out.update(ct_aligned=fr(cj, every), ct_aligned_on_sheet=fr(cj, every & (b > 0.5)),
                   ct_aligned_off_sheet=fr(cj, every & (b <= 0.5)))
    return out


def slice_map(cube, z=None, sigma=2.0, tol=0.08):
    """RGB uint8 map of one z slice: band (grey) + integer-level traces coloured by
    alignment with Q (green = follows the sheet, red = cuts across layers)."""
    ph = cube["phase"].copy()
    sup = np.isfinite(ph)
    ph[~sup] = np.nanmean(ph)
    if sigma > 0:
        ph = gaussian_filter(ph, sigma)
    z = ph.shape[0] // 2 if z is None else z
    gz, gy, gx = (np.gradient(ph, axis=a)[z] for a in range(3))
    s = ph[z]
    trace = np.abs(s - np.round(s)) < tol
    yy, xx = np.nonzero(trace)
    c = np.stack([np.full(len(yy), z), yy, xx], 1)
    n = np.stack([gz[yy, xx], gy[yy, xx], gx[yy, xx]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    cos = np.abs(np.einsum("ij,ij->i", n, _q_dirs(cube["Q"], c)))
    grey = (np.clip(cube["band"][z], 0, 1) * 160).astype(np.uint8)
    rgb = np.dstack([grey] * 3)
    t = np.clip((cos - 0.7) / 0.25, 0, 1)  # 0.7 -> red, 0.95 -> green
    rgb[yy, xx] = np.stack([(255 * (1 - t)), (255 * t), np.full_like(t, 40)], 1).astype(np.uint8)
    return rgb
