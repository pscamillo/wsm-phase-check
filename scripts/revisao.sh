#!/bin/bash
# Checagens pedidas pela revisao (exploratorio, so leitura + CPU). Saida em revisao.log
cd ~/challenges/vesuvius/wsm_bench
PY=~/challenges/vesuvius/wsm2/.venv/bin/python
echo "===== 1) offset_stats do estagio 2 (phase_sync.json) ====="
$PY - <<'PY'
import json, glob, os
print(f"{'cubo':26s} umb  arestas  cortadas  frustradas  res_med  res_p95  travados")
for f in sorted(glob.glob("/mnt/dados/wsm/*/*/phase_sync.json")):
    d = os.path.dirname(f); n = d.split("/")[-2] + "/" + d.split("/")[-1]
    s = json.load(open(f)); o = s.get("offset_stats") or {}
    print(f"{n:26s} {'sim' if s.get('umbilicus_curve') else 'nao':4s} {o.get('edges',0):7d}  {o.get('branch_cut_omitted',0):8d}  "
          f"{o.get('frustrated_omitted',0):10d}  {o.get('edge_residual_median_abs',float('nan')):7.3f}  "
          f"{o.get('edge_residual_p95_abs',float('nan')):7.3f}  {o.get('ridge_locked_tiles','-')}")
PY
echo; echo "===== 2) corte nos cubos z50 do bench v1 ====="
$PY verifica_corte.py /mnt/dados/wsm/bench 2>&1 | grep -v -i warning
echo; echo "===== 3) Q/CT sem as faces do corte: z50 (bench v1) e cubos das fibras ====="
mkdir -p corte_z50 corte_fib
for D in /mnt/dados/wsm/bench/*/ /mnt/dados/wsm/fibras/*/; do
  [ -f "$D/phase_sync.json" ] && [ -f "$D/st_J.npy" ] && [ -d "$D/fields.zarr" ] || continue
  N=$(basename "$D"); case "$D" in */bench/*) O=corte_z50;; *) O=corte_fib;; esac
  [ -f "$O/${N}_resumo.json" ] && continue
  echo "== $O/$N $(date +%H:%M)"
  $PY mc_teste3.py "$D/fields.zarr" --q --st "$D/st_J.npy" --umb "$D/phase_sync.json" --out "$O/$N" 2>&1 | grep -v -i warning | tail -n 1 | cut -c1-40
done
$PY - <<'PY'
import csv, json, os
import numpy as np
from scipy.stats import spearmanr
print("\n--- z50 (bench v1): Q todas -> sem corte | CT todas -> sem corte")
for f in sorted(os.listdir("corte_z50")):
    if f.endswith("_resumo.json"):
        j = json.load(open("corte_z50/" + f))
        print(f"{f[:-12]:14s} umb {'sim' if j['tem_umbilico'] else 'nao'}  Q {j['cosQ_frac09']:.3f} -> {j['cosQ_frac09_sem_corte']:.3f}"
              f" | CT {j.get('cosCT_frac09', float('nan')):.3f} -> {j.get('cosCT_frac09_sem_corte', float('nan')):.3f}")
# reanalise selada com z50 tambem sem corte
R = list(csv.DictReader(open("resultados_v2_semcorte.csv")))
for r in R:
    if r["fatia"] == "z50" and os.path.exists(f"corte_z50/{r['rolo']}_resumo.json"):
        j = json.load(open(f"corte_z50/{r['rolo']}_resumo.json"))
        r["mc_cosQ_frac09"], r["mc_cosCT_frac09"] = j["cosQ_frac09_sem_corte"], j["cosCT_frac09_sem_corte"]
w = csv.DictWriter(open("resultados_v2_semcorte_z50.csv", "w", newline=""), list(R[0])); w.writeheader(); w.writerows(R)
# fibras: o F3 sobrevive ao corte?
C = list(csv.DictReader(open("fibras_cubos.csv")))
q0, q1, L, inc = [], [], [], []
print("\n--- cubos das fibras: Q todas -> sem corte, LEN")
for c in C:
    f = f"corte_fib/{c['cubo_id']}_resumo.json"
    if not os.path.exists(f):
        continue
    j = json.load(open(f))
    q0.append(j["cosQ_frac09"]); q1.append(j["cosQ_frac09_sem_corte"]); L.append(float(c["LEN_medio"]))
    inc.append(not c["rolo"].endswith("0139"))
    print(f"{c['cubo_id']:16s} umb {'sim' if j['tem_umbilico'] else 'nao'}  Q {q0[-1]:.3f} -> {q1[-1]:.3f}  LEN {L[-1]:.3f}")
q0, q1, L, inc = map(np.array, (q0, q1, L, inc))
for nome, m in (("12 cubos do F3 (sem 0139)", inc), ("16 cubos", np.ones(len(L), bool))):
    print(f"{nome}: Spearman(Q todas, LEN) = {spearmanr(q0[m], L[m]).statistic:.3f} | Spearman(Q sem corte, LEN) = {spearmanr(q1[m], L[m]).statistic:.3f}")
m = inc & ~np.char.startswith(np.array([c['cubo_id'] for c in C if os.path.exists(f"corte_fib/{c['cubo_id']}_resumo.json")]), "PHercParis4")
print(f"9 cubos (sem 0139 e sem Paris4): Spearman(Q sem corte, LEN) = {spearmanr(q1[m], L[m]).statistic:.3f}")
PY
echo; echo "===== 4) analise selada, v2 + z50 sem corte (exploratorio) ====="
$PY analisa_v2.py resultados_v2_semcorte_z50.csv | sed -n '/SECUNDARIO/,$p'
echo PRONTO
