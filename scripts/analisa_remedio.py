#!/usr/bin/env python3
"""Analise do PREREG_WSM_REMEDIO (selada antes dos dados). Uso: python analisa_remedio.py"""
import csv
R = list(csv.DictReader(open("resultados_remedio.csv")))
V = {(r["cubo"], r["braco"]): r for r in R}
cubos = list(dict.fromkeys(r["cubo"] for r in R))
print(f"{'cubo':16s} grupo braco  frustr%   Q_sc   CT_sc")
for c in cubos:
    for b in ("base", "ov76", "sgp"):
        r = V.get((c, b))
        if r:
            print(f"{c:16s} {r['grupo']:4s} {b:5s} {100*float(r['frac_frustradas']):6.2f}  {float(r['Q_sc']):.3f}  {float(r['CT_sc']):.3f}")
for b in ("ov76", "sgp"):
    ruins = [c for c in cubos if V.get((c, "base"), {}).get("grupo") == "ruim" and (c, b) in V]
    bons = [c for c in cubos if V.get((c, "base"), {}).get("grupo") == "bom" and (c, b) in V]
    dq = lambda c: float(V[(c, b)]["Q_sc"]) - float(V[(c, "base")]["Q_sc"])
    ganho = sum(dq(c) >= 0.03 for c in ruins)
    piora = [c for c in bons if dq(c) < -0.02]
    print(f"\n== braco {b}: ruins medidos {len(ruins)}, bons {len(bons)}")
    print(f"R1 Q sem corte sobe >= 0,03 em {ganho}/{len(ruins)} ruins (previsao >= 3 de 4) -> "
          f"{'PASSA' if len(ruins) == 4 and ganho >= 3 else ('FALHA' if len(ruins) == 4 else 'INCOMPLETO')}")
    print(f"R2 nenhum bom cai mais de 0,02: {'PASSA' if bons and not piora else ('FALHA ' + str(piora) if bons else 'INCOMPLETO')}")
    if b == "ov76":
        fr = sum(float(V[(c, b)]['frac_frustradas']) < float(V[(c, 'base')]['frac_frustradas']) for c in ruins)
        print(f"R3 frustradas caem em {fr}/{len(ruins)} ruins (previsao >= 3 de 4) -> {'PASSA' if len(ruins) == 4 and fr >= 3 else 'FALHA/INCOMPLETO'}")
    for c in ruins + bons:
        print(f"   {c:16s} dQ {dq(c):+.3f}  dCT {float(V[(c, b)]['CT_sc']) - float(V[(c, 'base')]['CT_sc']):+.3f}")
