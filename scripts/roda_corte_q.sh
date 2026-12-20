#!/bin/bash
# Termometro Q com e sem as faces perto do corte radial, nos cubos do bench v2 (exploratorio).
cd ~/challenges/vesuvius/wsm_bench
PY=~/challenges/vesuvius/wsm2/.venv/bin/python
mkdir -p corte_q
for D in /mnt/dados/wsm/bench2/*/; do
  N=$(basename "$D")
  [ -f "$D/phase_sync.json" ] && [ -d "$D/fields.zarr" ] || continue
  [ -f "corte_q/${N}_resumo.json" ] && continue
  echo "== $N $(date +%H:%M)"
  $PY mc_teste3.py "$D/fields.zarr" --q --umb "$D/phase_sync.json" --out "corte_q/$N" 2>&1 | grep -v -i warning | tail -n 1 | cut -c1-80
done
$PY - <<'PY'
import json, glob, os
print("\ncubo              umb  perto%  cosQ todos  sem corte  perto do corte")
for f in sorted(glob.glob("corte_q/*_resumo.json")):
    r = json.load(open(f)); n = os.path.basename(f)[:-12]
    print(f"{n:17s} {'sim' if r.get('tem_umbilico') else 'nao':4s} {100*r['frac_area_perto_corte']:5.1f}   {r['cosQ_frac09']:.3f}      {r['cosQ_frac09_sem_corte']:.3f}      {r['cosQ_frac09_perto_corte'] if r['cosQ_frac09_perto_corte'] is not None else '-'}")
PY
