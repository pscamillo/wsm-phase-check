#!/bin/bash
# Q e CT sem as faces perto do corte, so nos cubos do v2 com umbilico; depois refaz a analise selada
# (analisa_v2.py, sem mudar nada) num CSV com esses valores trocados. EXPLORATORIO.
cd ~/challenges/vesuvius/wsm_bench
PY=~/challenges/vesuvius/wsm2/.venv/bin/python
mkdir -p corte_qct
for D in /mnt/dados/wsm/bench2/*/; do
  N=$(basename "$D")
  [ -f "corte_q/${N}_resumo.json" ] || continue
  grep -q '"tem_umbilico": true' "corte_q/${N}_resumo.json" || continue
  [ -f "corte_qct/${N}_resumo.json" ] && continue
  echo "== $N $(date +%H:%M)"
  $PY mc_teste3.py "$D/fields.zarr" --q --st "$D/st_J.npy" --umb "$D/phase_sync.json" --out "corte_qct/$N" 2>&1 | grep -v -i warning | tail -n 1 | cut -c1-60
done
$PY - <<'PY'
import csv, json, os
R = list(csv.DictReader(open("resultados_v2.csv")))
n = 0
for r in R:
    f = f"corte_qct/{r['id']}_resumo.json"
    if os.path.exists(f):
        j = json.load(open(f))
        print(f"{r['id']:17s} Q {float(r['mc_cosQ_frac09']):.3f} -> {j['cosQ_frac09_sem_corte']:.3f} | "
              f"CT {float(r['mc_cosCT_frac09']):.3f} -> {j['cosCT_frac09_sem_corte']:.3f}  (CT recalc. todas faces {j['cosCT_frac09']:.3f})")
        r["mc_cosQ_frac09"], r["mc_cosCT_frac09"] = j["cosQ_frac09_sem_corte"], j["cosCT_frac09_sem_corte"]; n += 1
w = csv.DictWriter(open("resultados_v2_semcorte.csv", "w", newline=""), list(R[0])); w.writeheader(); w.writerows(R)
print(f"\n{n} cubos trocados -> resultados_v2_semcorte.csv")
PY
echo; echo "===== ANALISE SELADA, RODADA SEM AS FACES DO CORTE (exploratorio) ====="
$PY analisa_v2.py resultados_v2_semcorte.csv
