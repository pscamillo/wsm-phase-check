import os, sys, json, csv, subprocess, numpy as np, zarr, s3fs
from scipy.ndimage import uniform_filter
from PIL import Image
B = "vesuvius-challenge-open-data"; HTTP = f"https://{B}.s3.us-east-1.amazonaws.com"
ROLOS = [  # nome, volume, escala usada, um efetivos
 ("PHerc1447",  "PHerc1447/volumes/20250521151220-8.640um-1.2m-116keV-masked.zarr", 0, 8.64),
 ("PHerc0139",  "PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr", 0, 9.362),
 ("PHercParis4","PHercParis4/volumes/20260411134726-2.400um-0.2m-78keV-masked.zarr", 2, 9.6),
 ("PHerc0172",  "PHerc0172/volumes/20241024131838-7.910um-53keV-masked.zarr", 0, 7.91),
 ("PHerc0814",  "PHerc0814/volumes/20250804134230-9.362um-1.2m-113keV-masked.zarr", 0, 9.362),
 ("PHerc1667",  "PHerc1667/volumes/20251217075048-2.399um-0.2m-78keV-masked.zarr", 2, 9.596),
 ("PHerc0490B", "PHerc0490B/volumes/20250521151215-8.640um-1.2m-116keV-masked.zarr", 0, 8.64),
 ("PHerc0800",  "PHerc0800/volumes/20250521135224-8.640um-1.2m-116keV-masked.zarr", 0, 8.64)]
OUT = "/mnt/dados/wsm/bench"; VILLA = os.path.expanduser("~/challenges/vesuvius/wsm2/villa_main")
CKPT = os.path.expanduser("~/challenges/vesuvius/wsm3/model/winding_surface_model_v3.pt"); N = 1024
fs = s3fs.S3FileSystem(anon=True)
def arr(rel, lvl): return zarr.open_array(zarr.storage.FsspecStore(fs, path=f"{B}/{rel}/{lvl}", read_only=True), mode="r")
def escolhe(rel, esc):
    full = arr(rel, esc).shape
    L = esc + 3; a = arr(rel, L); f = 2 ** (L - esc)
    sl = np.asarray(a[a.shape[0] // 2]) > 0
    w = N // f; m = uniform_filter(sl.astype(np.float32), w, mode="constant")
    H, W = m.shape; m[:w//2, :] = m[-w//2:, :] = -1; m[:, :w//2] = m[:, -w//2:] = -1
    best = m.max(); cand = np.argwhere(m >= best - 1e-6)
    c = cand[np.argmin(np.hypot(cand[:, 0] - H/2, cand[:, 1] - W/2))]
    zc, yc, xc = full[0] // 2, int(c[0] * f), int(c[1] * f)
    z0, y0, x0 = [int(np.clip(v - N//2, 0, s - N)) // 2 * 2 for v, s in zip((zc, yc, xc), full)]
    return (z0, y0, x0, z0 + N, y0 + N, x0 + N), float(best), full
def mede(out, bb, vox):
    from vesuvius.neural_tracing.winding_models.atlas_surface.tiled_stitch import extract_cube_sheet_surfaces
    z0, y0, x0, z1, y1, x1 = bb; g = zarr.open(f"{out}/fields.zarr", mode="r")
    phi = np.asarray(g["phase"][z0//2:z1//2, y0//2:y1//2, x0//2:x1//2], np.float32)
    band = np.asarray(g["band"][z0:z1:2, y0:y1:2, x0:x1:2], np.float32) / 255
    s = tuple(min(p, q) for p, q in zip(phi.shape, band.shape)); phi, band = phi[:s[0], :s[1], :s[2]], band[:s[0], :s[1], :s[2]]
    fg = np.isfinite(phi) & (band > 0)
    S = extract_cube_sheet_surfaces(phi, band_p_np=band, fg_mask_np=fg, grid_step=1)
    n = np.array([int((np.asarray(t["xyz"])[..., 0] >= 0).sum()) for t in S]); acm = n * (2 * vox * 1e-4) ** 2
    m = s[0] // 2; img = np.hstack([(band[m] * 255).astype(np.uint8),
        (np.mod(np.nan_to_num(phi[m]), 1) * 255).astype(np.uint8)])
    Image.fromarray(img).save(f"{OUT}/{os.path.basename(out)}_meio.png")
    pf = phi[fg]
    return dict(fg=round(float(fg.mean()), 3), band_gt05=round(float((band[fg] > 0.5).mean()), 3),
                voltas=round(float(pf.max() - pf.min()), 1) if pf.size else 0, n_pedacos=len(S),
                area_mediana_cm2=round(float(np.median(acm)), 4) if len(S) else 0, area_total_cm2=round(float(acm.sum()), 2),
                frac_area_ge006=round(float(acm[acm >= 0.06].sum() / max(acm.sum(), 1e-9)), 3),
                n_ge006=int((acm >= 0.06).sum()), maior_cm2=round(float(acm.max()), 3) if len(S) else 0)
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); so = sys.argv[1:]
    for nome, rel, esc, vox in ROLOS:
        if so and nome not in so: continue
        out = f"{OUT}/{nome}"; log = f"{OUT}/{nome}.log"
        bb, frac, full = escolhe(rel, esc); print(nome, "escala", esc, "volume", full, "cubo", bb, "papiro na janela %.3f" % frac, flush=True)
        if not os.path.exists(f"{out}/OK"):
            cmd = [f"{VILLA}/../.venv/bin/python", "-m", "vesuvius.neural_tracing.winding_models.atlas_surface.infer_volume",
                   "--volume", f"{HTTP}/{rel}", "--volume-scale", str(esc), "--ckpt", CKPT, "--out", out,
                   "--bbox", *map(str, bb), "--no-tifxyz", "--phase-dtype", "float16", "--gpus", "0",
                   "--cache-dir", "/mnt/dados/wsm/cache", "--cache-writes", "--overwrite"]
            r = subprocess.run(cmd, cwd=VILLA, env=dict(os.environ, PYTHONPATH="vesuvius/src:./dinovol"), stdout=open(log, "w"), stderr=subprocess.STDOUT)
            if "DONE" not in open(log).read(): print("  WSM FALHOU", nome, "— ver", log, flush=True); continue
            open(f"{out}/OK", "w").write("ok")
        res = dict(rolo=nome, escala=esc, um=vox, cubo=" ".join(map(str, bb)), papiro_janela=round(frac, 3), **mede(out, bb, vox))
        print("  ", res, flush=True); novo = not os.path.exists("resultados.csv")
        with open("resultados.csv", "a", newline="") as f:
            w = csv.DictWriter(f, list(res)); w.writeheader() if novo else None; w.writerow(res)
