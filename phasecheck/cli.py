"""phasecheck OUT_DIR_OR_FIELDS [--ct URL_OR_PATH --ct-level L] [--out DIR] [--sync-only]

Checks one WSM v3 infer_volume output (a crop run with --bbox).

  1. Free alarm, from OUT_DIR/phase_sync.json only: share of tile links that
     infer_volume dropped as frustrated. >= 5% -> flagged.
  2. Alignment check (needs fields.zarr): share of the phase level surfaces that
     follow the sheets, against the model's own Q and optionally the CT
     structure tensor. Faces at infer_volume's radial branch cut are left out.

Writes summary.json and map.png to --out and prints the summary.
"""
import argparse
import json
import os

import numpy as np

from .core import FLAG_FRUSTRATED, check, load_cube, slice_map, structure_tensor, sync_stats


def _paths(p):
    p = p.rstrip("/")
    if p.endswith("phase_sync.json"):
        d = os.path.dirname(p)
        return os.path.join(d, "fields.zarr"), p
    if p.endswith("fields.zarr"):
        return p, os.path.join(os.path.dirname(p), "phase_sync.json")
    return os.path.join(p, "fields.zarr"), os.path.join(p, "phase_sync.json")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", help="infer_volume --out directory, its fields.zarr, or its phase_sync.json")
    ap.add_argument("--sync-only", action="store_true", help="only the free alarm from phase_sync.json")
    ap.add_argument("--bbox", type=int, nargs=6, metavar=("Z0", "Y0", "X0", "Z1", "Y1", "X1"),
                    help="full-resolution cube (default: bbox_zyx stored in fields.zarr)")
    ap.add_argument("--ct", help="CT OME-Zarr root (path or https URL) for the model-free CT check")
    ap.add_argument("--ct-level", type=int, default=1,
                    help="CT pyramid level matching the half-resolution phase grid (volume_scale + 1)")
    ap.add_argument("--out", default="phasecheck_out")
    ap.add_argument("--sigma", type=float, default=2.0)
    ap.add_argument("--z", type=int, help="slice (half-res index) for map.png; default middle")
    a = ap.parse_args(argv)
    fields, sync = _paths(a.path)
    res, umb = {}, None
    if os.path.exists(sync):
        st = sync_stats(sync)
        umb = st.pop("umbilicus_curve")
        res["sync"] = st
        msg = (f"frustrated tile links: {100 * st['frustrated_frac']:.1f}% "
               + (f"-> FLAGGED (>= {100 * FLAG_FRUSTRATED:.0f}%, threshold set at the default --overlap 38): expect poorer "
                  "sheet-following here; if this was run with --overlap 38, --overlap 76 recovered most of it in our tests"
                  if st["flag"] else "-> not flagged"))
        print(msg)
        if st["umbilicus_estimated"] and st["links_cut"]:
            print("note: infer_volume estimated an umbilicus inside/near this crop and cut the phase along a radial "
                  "half-plane; the phase steps there by design" + ("" if a.sync_only else " (faces there are excluded below)"))
    else:
        print(f"no phase_sync.json next to {fields}: skipping the free alarm")
    if a.sync_only:
        print(json.dumps(res, indent=1))
        return
    os.makedirs(a.out, exist_ok=True)
    cube = load_cube(fields, a.bbox)
    J = None
    if a.ct:
        import zarr
        z0, y0, x0, z1, y1, x1 = cube["bbox"]
        arr = zarr.open_array(a.ct.rstrip("/") + f"/{a.ct_level}", mode="r")
        J = structure_tensor(np.asarray(arr[z0 // 2:z1 // 2, y0 // 2:y1 // 2, x0 // 2:x1 // 2]))
    res["alignment"] = check(cube, J, sigma=a.sigma, umbilicus=umb)
    res.update(fields=fields, bbox_zyx=list(cube["bbox"]), voxel_um_half=cube["um"])
    json.dump(res, open(f"{a.out}/summary.json", "w"), indent=1)
    from PIL import Image
    Image.fromarray(slice_map(cube, a.z, a.sigma)).save(f"{a.out}/map.png")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
