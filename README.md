# WSM phase check: where winding surfaces follow the sheets, across 8 scrolls (label-free)

The Winding Surface Model v3 predicts a winding phase per 192³ tile, and `infer_volume` stitches the
tiles into one phase field. Integer steps of that stitched phase are surfaces you can render and read.
Before spending GPU time on a whole scroll, it helps to know where those surfaces actually follow the
papyrus sheets. This repo gives two checks that need no labels, and one setting that fixes most of
what they flag.

![main figure](figures/figura_principal.png)

**What we found** (WSM v3 step 29000, villa `4aedfb2`, 1024³ crops at 8.6 to 9.6 µm, 8 scrolls):

- **Free alarm.** `infer_volume` already counts, in `phase_sync.json`, the tile links it drops because
  neighbouring tiles disagree on the phase sign ("frustrated" links). The share of those links tracks
  how well the phase surfaces follow the sheets: ρ = −0.89 on 32 crops where we found it, then
  **ρ = −0.74 on 16 new crops (pre-registered)**, and −0.81 against a model-free CT measure.
  Every crop with ≥ 5% frustrated links had poor sheet-following (5 of 5, sealed rule).
- **Fix.** Rerunning the same crops with `--overlap 76` instead of the default 38 raised the
  alignment of all 4 flagged crops (0.61→0.89, 0.70→0.90, 0.72→0.81, 0.63→0.74) and left 2 good
  crops unchanged (+0.01). Pre-registered; `infer_volume` is deterministic, so this is not run noise.
- **It varies inside a scroll more than between scrolls.** The useful output is a local map, not a
  score per scroll.
- **The motivating case.** Our whole-scroll PHerc0490B run on rented GPUs (about US$30, 300 cm² read,
  fragmented sheets, no letters) had 17% frustrated links. One crop would have flagged it first.

It is an alarm, not a certificate: a high share means trouble, a low share does not guarantee
quality (two crops below 3% still aligned poorly). That is why the tool also runs the alignment check.

## Run it

```bash
pip install git+https://github.com/pscamillo/wsm-phase-check
# free alarm, reads only phase_sync.json (seconds, no GPU)
phasecheck /path/to/infer_volume_out --sync-only
# alignment check + map.png (CPU, a few minutes per 1024³ crop); --ct adds the model-free CT check
phasecheck /path/to/infer_volume_out --ct https://.../volume.zarr --ct-level 3 --out check_out
```

Run `infer_volume` on one crop of the region you care about first. If it is flagged, try
`--overlap 76` there before committing to the whole scroll.

<details><summary><b>The two measures</b></summary>

**Frustrated links.** Stage 2 of `infer_volume` aligns every pair of overlapping tiles. When the two
tiles disagree on the sign of the phase, the link is dropped and counted in
`offset_stats.frustrated_omitted`. We report `frustrated_omitted / edges`.

**Alignment.** For every integer level of the phase in the crop we extract the surface with marching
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

**Overlap 76 (pre-registered).** 4 crops with the most frustrated links and 2 controls.

| crop | alignment, overlap 38 | overlap 76 | frustrated links |
|---|---|---|---|
| PHerc0814 z70 | 0.607 | 0.885 | 16% → 8.6% of pairs |
| PHerc0800 z70 | 0.699 | 0.900 | 11.6% → 5.8% |
| PHerc0490B z30 | 0.724 | 0.812 | 12.8% → 9.5% |
| PHerc0490B z15 | 0.631 | 0.743 | 11.2% → 7.3% |
| PHerc1447 z15 (control) | 0.966 | 0.979 | ~0 |
| PHerc0139 z30 (control) | 0.972 | 0.981 | ~0 |

![same slice before and after](figures/map_0814_before_after.png)

Same slice of PHerc0814 z70 (phasecheck map: green follows the sheet, red cuts across layers). With the
default overlap the red runs along straight lines that look like tile borders; with `--overlap 76` they
are gone. This is a visual reading of one slice, not a measurement.

Cost: about twice the tiles. On 0490B the recovery is partial. The 5% threshold was set at the
default `--overlap 38`; with more overlap there are more links per crop and we did not recalibrate it. The `--sheet-graph-phase` arm could
not be tested: in this villa version it stops at `infer_volume.py` line 2448
(`q_path` is a `str`, `.exists()` fails).

</details>

<details><summary><b>Branch cut in crops (practical note)</b></summary>

Run on a crop without `--umbilicus-json`, `infer_volume` estimates an umbilicus by itself and, when
it falls in or near the crop, stitches the phase with a radial half-plane cut from it
(y = y_umb, x > x_umb). Around a scroll centre a phase that is constant along a sheet must step
somewhere, so the cut is by design. Marching cubes then stacks surfaces along that plane, which score
low. This affected 20 of our 32 primary crops; the checks above exclude those faces, and P1 to P4
keep their verdicts either way. Whether the step at the cut is the expected one winding is a separate
question we did not settle.

</details>

<details><summary><b>Against hand-traced fibres (preliminary)</b></summary>

Using the hand-traced fibres hosted on dl.ash2txt.org (fibers_db, PHerc0332, 1451, Paris4; 0139 was
excluded by a pre-registered sanity check), we measured how much of each fibre the phase keeps within
¼ winding (LEN, as in Abd Elilah's fibre-fit). Pre-registered: piece-level ρ(Q alignment, LEN) = 0.30,
ρ(CT alignment, LEN) = 0.30, crop-level 0.58 (12 crops) passed; the low/high contrast failed. Most of
these crops sit near a scroll centre and contain the branch cut, and the phase is only claimed reliable
over spans of about 6 windings, so treat this as supportive, not as a validation.

</details>

<details><summary><b>What this does not show</b></summary>

- Crops are 1024³ near the scroll centre, chosen by a fixed rule; no whole-scroll validation.
- `--overlap 76` was tested on 6 crops; we did not rerun a whole scroll with it.
- Alignment with sheet orientation is not ink: a surface can follow a sheet and still be the wrong
  winding. An ink test on PHerc0139 was inconclusive at 9.4 µm (no letters with the manual mesh either).
- All of this is about the stitched phase of `infer_volume`, not the per-tile model output.

</details>

<details><summary><b>Reproduce</b></summary>

`scripts/` has every script as sealed; `docs/` the pre-registrations and errata (in Portuguese, the
sealed originals; sha256 in `docs/SELO.txt`); `results/` the CSVs, analysis outputs and a table of
`offset_stats` for every crop. Scripts read data from `/mnt/dados/wsm/...` on my machine; change the
paths at the top of each file.

| question | pre-registration | runner | analysis | output |
|---|---|---|---|---|
| bench v2, 40 crops | `PREREG_WSM_BENCH_V2.md` | `bench_v2.py`, `mc_teste2.py` | `analisa_v2.py` | `resultados_v2.csv`, `analise_v2.txt` |
| branch-cut faces excluded | (exploratory) | `mc_teste3.py`, `roda_corte_qct.sh` | `analisa_v2.py` | `resultados_v2_semcorte.csv`, `corte_qct.log` |
| frustrated links, 16 new crops | `PREREG_WSM_FRUSTRADAS.md` | `bench_v3.py` | `analisa_v3.py` | `resultados_v3.csv`, `analise_v3.txt` |
| overlap 76 | `PREREG_WSM_REMEDIO.md` | `remedio.py` | `analisa_remedio.py` | `resultados_remedio.csv`, `analise_remedio.txt` |
| added checks, noise floor | `ERRATA_1_FRUSTRADAS_REMEDIO.md` | `remedio_piso.py` | `analisa_errata.py` | `analise_errata.txt` |
| hand-traced fibres | `PREREG_WSM_FIBRAS.md` (+ 2 errata dated in `SELO.txt`) | `fibras.py` | `analisa_fibras.py` | `fibras_*.csv`, `analise_fibras.txt` |
| main figure | | `figura.py` | | `figures/` | WSM runs: `infer_volume --volume-scale S --bbox ... --no-tifxyz
--phase-dtype float16`, checkpoint `scrollprize/winding_surface_model_v3` step 29000.

</details>

## Credits

- **sean**: Winding Surface Model v3 and `infer_volume`, including the stage-2 statistics this relies on.
- **KLAVIS**: the input normalisation fix in `infer_volume`.
- **Leonel Matías Wainer**: the idea of extracting surfaces from the phase with marching cubes.
- **Abd Elilah** and the fibre annotators: the hand-traced fibre store and the LEN measure.
- Claude (Anthropic) was used as a tool for analysis code, drafting and review. All runs were done on
  my machine and every number here comes from those runs.

Paulo Sergio Camillo · MIT licence
