# WSM phase check: where winding surfaces follow the sheets, across 8 scrolls (label-free)

The Winding Surface Model v3 predicts a winding phase per 192³ tile, and `infer_volume` stitches the
tiles into one phase field. Integer steps of that stitched phase are surfaces you can render and read.
Before spending GPU time on a whole scroll, it helps to know where those surfaces actually follow the
papyrus sheets. This repo gives two checks that need no labels, and one setting that recovers much of what
they flag.

![main figure](figures/figura_principal.png)

**What I found** (WSM v3 step 29000, villa `4aedfb2`, 1024³ crops at 8.6 to 9.6 µm, 8 scrolls):

- **Most crops are fine.** 38 of my 56 crops align at 0.85 or better, 30 of them above 0.9.
- **Free alarm.** `infer_volume` already counts, in `phase_sync.json`, the tile links it drops because
  their measured sign disagrees with the global sign assignment ("frustrated" links). Where that share
  is high, the phase surfaces stop following the sheets: **ρ = −0.74 on 16 new pre-registered crops**
  (−0.81 against a model-free CT measure). In those 16, every crop with ≥ 5% frustrated links
  aligned poorly (alignment < 0.85, 5 of 5), but the alarm caught only 5 of the 7 poor ones.
- **What helped.** Rerunning flagged crops with `--overlap 76` instead of the default 38 raised
  the alignment of all 9 I tried, in two pre-registered rounds (4 chosen crops, then 5 new ones);
  5 of the 9 went back above 0.85. PHerc0490B gains least (1 of its 4 crops recovered). Good crops
  did not drop (+0.01 to +0.02). It also helped one of the two poor crops the alarm missed, so it is
  worth trying on any crop that aligns poorly. `infer_volume` is deterministic, so this is not run
  noise. It costs about 2.3× the tiles.
- **Drops are local.** Scroll rank is not stable across heights (Kendall W = 0.53, below my 0.60 bar),
  though PHerc0490B sits below the overall median at every height. The useful output is a per-crop
  number and a map.
- **The motivating case.** My whole-scroll PHerc0490B run on rented GPUs (a hard scroll) came out
  fragmented, with 17% frustrated links. All 7 of my PHerc0490B crops are flagged (6.6% to 21.6%),
  so any single crop would have warned me first.

The alarm only works one way: a high share means trouble, a low share does not guarantee quality.
That is why the tool also runs the alignment check.

## Run it

```bash
pip install git+https://github.com/pscamillo/wsm-phase-check

# free alarm: reads only phase_sync.json (seconds, no GPU)
phasecheck /path/to/infer_volume_out --sync-only

# alignment check + map.png (CPU, minutes per 1024³ crop)
phasecheck /path/to/infer_volume_out --out check_out

# add the model-free CT check (level = volume scale + 1)
phasecheck /path/to/infer_volume_out --ct https://.../volume.zarr --ct-level 3
```

Run `infer_volume` on one crop of the region you care about first. If it is flagged or aligns
poorly, try `--overlap 76` there before committing to the whole scroll. After a rerun with 76, go by the
alignment number, not the flag: the 5% threshold was set at the default overlap.

<details><summary><b>The two measures</b></summary>

**Frustrated links.** Stage 2 of `infer_volume` aligns every pair of overlapping tiles. When the sign measured
between two tiles disagrees with the global sign assignment, the link is dropped and counted in
`offset_stats.frustrated_omitted`. I report `frustrated_omitted / edges`.

**Alignment.** For every integer level of the phase in the crop I extract the surface with marching
cubes and compare each face normal with the sheet normal: the principal direction of the model's own
Q tensor, and, independently, of the CT structure tensor (Gaussian gradient σ = 1, integration
ρ = 3, no learning). The number is the share of surface area with |cos| > 0.9. Faces within 24 voxels
of `infer_volume`'s radial branch cut are left out (see below).

</details>

<details><summary><b>Results in detail</b></summary>

**Bench v2 (pre-registered, 40 crops, 8 scrolls; 32 new crops are the primary set).**

| prediction | result | with branch-cut faces excluded |
|---|---|---|
| P1 scroll order stable across heights (Kendall W ≥ 0.60) | 0.533, fails | 0.577, fails |
| P2 model Q agrees with CT (Spearman ≥ 0.50) | 0.887, passes | 0.809, passes |
| P3 Q agrees with surface integrity (≥ 0.40) | 0.773, passes | 0.789, passes |
| P4 PHerc0490B lowest | median 0.728, passes | 0.759, passes |

The P1 failure is the main finding of this set: drops are local (for example the 70% height crops of
0800 and 0814), so the tool reports per-crop numbers and a map.

**Frustrated links (pre-registered after discovery, 16 new crops at 40% and 60% height).**
H1 ρ(frustrated, Q alignment) = −0.741 (≤ −0.60 required), H2 ρ(frustrated, CT alignment) = −0.812
(≤ −0.50), H3 PHerc0490B has the highest median (13.0%). Checks added before opening the results:
without 0490B −0.714; on-sheet faces only −0.679; a trivial rival (share of sheet voxels) only −0.341;
counting all tile pairs −0.762; ≥ 5% rule 5/5 (4/4 without the one crop seen before sealing).

**Overlap 76, first round (pre-registered).** 4 crops with the most frustrated links and 2 controls. The last
column counts frustrated links over all tile pairs: the share falls, but the count goes up, because
with overlap 76 there are 2.3× as many pairs.

| crop | alignment, overlap 38 | overlap 76 | frustrated links / pairs |
|---|---|---|---|
| PHerc0814 z70 | 0.607 | 0.885 | 521/3258 → 643/7448 |
| PHerc0800 z70 | 0.699 | 0.900 | 377/3258 → 433/7448 |
| PHerc0490B z30 | 0.724 | 0.812 | 417/3258 → 704/7448 |
| PHerc0490B z15 | 0.631 | 0.743 | 335/3002 → 511/6976 |
| PHerc1447 z15 (control) | 0.966 | 0.979 | ~0 |
| PHerc0139 z30 (control) | 0.972 | 0.981 | ~0 |

![same slice before and after](figures/map_0814_before_after.png)

Same slice of PHerc0814 z70 (phasecheck map: green follows the sheet, red cuts across layers). With the
default overlap the red runs along straight lines that look like tile borders; with `--overlap 76` they
are gone. This is a visual reading of one slice, not a measurement. The 20.6% in the panel title is
the headline measure (links used); the table above counts all pairs.

Cost: about 2.3× the tiles. The 5% threshold was set at the
default `--overlap 38` and I did not recalibrate it; 0814 z70 at overlap 76 is still flagged (9.6%)
while aligning at 0.885. The `--sheet-graph-phase` arm could
not be tested: in this villa version it stops at `infer_volume.py` line 2448
(`q_path` is a `str`, `.exists()` fails).

**Overlap 76, second round (pre-registered, new crops).** Crops picked by a fixed rule from the 16
new ones: all 5 flagged, the 2 poor ones the alarm missed, and the 2 best as controls. Frustrated
links are counted over the links used, as in the headline.

| crop | group | alignment, overlap 38 | overlap 76 | frustrated links |
|---|---|---|---|---|
| PHerc0172 z40 | flagged | 0.779 | 0.912 | 10.3% → 3.0% |
| PHerc0172 z60 | flagged | 0.652 | 0.807 | 8.7% → 2.5% |
| PHerc0490B z40 | flagged | 0.770 | 0.816 | 15.9% → 15.3% |
| PHerc0490B z60 | flagged | 0.809 | 0.909 | 10.1% → 3.9% |
| PHerc0814 z60 | flagged | 0.748 | 0.854 | 9.6% → 5.5% |
| PHerc0800 z60 | missed | 0.770 | 0.779 | 2.8% → 3.2% |
| PHerc1667 z40 | missed | 0.816 | 0.932 | 0.6% → 0.5% |
| PHerc1447 z40 | control | 0.971 | 0.987 | 0.3% → 0.1% |
| PHercParis4 z60 | control | 0.960 | 0.978 | 0.6% → 0.6% |

S1 (≥ +0.03 in at least 4 of 5 flagged): 5 of 5, passes. S2 (no control drops more than 0.02):
passes. S3 (the missed crops gain less than the flagged ones, by median): +0.063 against +0.106,
passes on paper, but one missed crop (1667 z40) gained +0.12, as much as the flagged ones. I read
this as: `--overlap 76` is a general improvement, not specific to what the alarm flags.

Exploratory, on all 15 crops run at overlap 76: the 5% flag no longer means poor (6 crops at or
above 5%, only 3 of them poor), so after a rerun go by the alignment number. The gain grows with the
frustrated share at overlap 38 (Spearman 0.60, 15 crops).

</details>

<details><summary><b>Branch cut in crops (practical note)</b></summary>

Run on a crop without `--umbilicus-json`, `infer_volume` estimates an umbilicus by itself and, when
it falls in or near the crop, stitches the phase with a radial half-plane cut from it
(y = y_umb, x > x_umb). Around a scroll centre a phase that is constant along a sheet must step
somewhere, so the cut is by design. Marching cubes then stacks surfaces along that plane, which score
low. This affected 20 of the 32 primary crops; the checks above exclude those faces, and P1 to P4
keep their verdicts either way. Whether the step at the cut is the expected one winding is a separate
question I did not settle.

</details>

<details><summary><b>Against hand-traced fibres (preliminary)</b></summary>

Using the hand-traced fibres on dl.ash2txt.org (fibers_db; PHerc0332, 1451, Paris4), I measured how
much of each fibre the phase keeps within ¼ winding (LEN, as in Abd Elilah's fibre-fit). Pre-registered
correlations with alignment were weak to moderate (0.30 per piece, 0.58 per crop, 12 crops); the
low/high contrast failed. Most of these crops contain the branch cut and span far more windings than
the about 6 Sean gives as the model's range, so this is supportive at most.

</details>

<details><summary><b>What this does not show</b></summary>

- Crops are 1024³ near the scroll centre, chosen by a fixed rule; no whole-scroll validation.
- `--overlap 76` was tested on 15 crops from all 8 scrolls; I did not rerun a whole scroll with it.
- Alignment with sheet orientation is not ink: a surface can follow a sheet and still be the wrong
  winding. An ink test on PHerc0139 was inconclusive at 9.4 µm (no letters with the manual mesh either).
- All of this is about the stitched phase of `infer_volume`, not the per-tile model output.

</details>

<details><summary><b>Reproduce</b></summary>

`scripts/` has every script as sealed; `docs/` the pre-registrations and errata (in Portuguese, the
sealed originals; sha256 in `docs/SELO.txt`); `results/` the CSVs, analysis outputs and a table of
`offset_stats` for every crop. Scripts read data from `/mnt/dados/wsm/...` on my machine; change the
paths at the top of each file.

| question | pre-registration | scripts | output in `results/` |
|---|---|---|---|
| bench v2, 40 crops | `PREREG_WSM_BENCH_V2.md` | `bench_v2.py`, `mc_teste2.py`, `analisa_v2.py` | `analise_v2.txt` |
| branch-cut faces excluded | exploratory | `mc_teste3.py`, `roda_corte_qct.sh` | `corte_qct.log` |
| frustrated links, 16 new crops | `PREREG_WSM_FRUSTRADAS.md` | `bench_v3.py`, `analisa_v3.py` | `analise_v3.txt` |
| overlap 76, first round | `PREREG_WSM_REMEDIO.md` | `remedio.py`, `analisa_remedio.py` | `analise_remedio.txt` |
| overlap 76, new crops | `PREREG_WSM_REMEDIO2.md` | `remedio2.py`, `analisa_remedio2.py` | `analise_remedio2.txt` |
| added checks, noise floor | `ERRATA_1_FRUSTRADAS_REMEDIO.md` | `remedio_piso.py`, `analisa_errata.py` | `analise_errata.txt` |
| hand-traced fibres | `PREREG_WSM_FIBRAS.md` + 2 errata in `SELO.txt` | `fibras.py`, `analisa_fibras.py` | `analise_fibras.txt` |

WSM runs: `infer_volume --volume-scale S --bbox ... --no-tifxyz --phase-dtype float16`, checkpoint
`scrollprize/winding_surface_model_v3` step 29000. The main figure is made by `figura.py`.

</details>

## Credits

- **Sean**: Winding Surface Model v3 and `infer_volume`, including the stage-2 statistics this relies on.
- **LimeGS**: the method of extracting surfaces from the phase with marching cubes
  (`extract_surface` in [LimeGS/winding-field-cli](https://github.com/LimeGS/winding-field-cli), MIT),
  which the alignment check is built on.
- **KLAVIS**: the input normalisation fix in `infer_volume`.
- **Abd Elilah** and the fibre annotators: the hand-traced fibre store and the LEN measure.
- Claude (Anthropic) was used as a tool for analysis code, drafting and review. I ran everything
  myself: all crops on my own machine, and the one whole-scroll PHerc0490B run on rented GPUs. Every
  number here comes from those runs.

Paulo Sergio Camillo · MIT licence
