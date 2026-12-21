#!/usr/bin/env python3
"""Analise do PREREG_WSM_REMEDIO2 (selada antes dos dados). Uso: python analisa_remedio2.py"""
import csv
import os
import statistics as st

from scipy.stats import spearmanr

R = list(csv.DictReader(open("resultados_remedio2.csv")))
V = {(r["cubo"], r["braco"]): r for r in R}
cubos = list(dict.fromkeys(r["cubo"] for r in R))
grupo = {r["cubo"]: r["grupo"] for r in R}
ok = [c for c in cubos if (c, "base") in V and (c, "ov76") in V]
dq = lambda c: float(V[(c, "ov76")]["Q_sc"]) - float(V[(c, "base")]["Q_sc"])
dct = lambda c: float(V[(c, "ov76")]["CT_sc"]) - float(V[(c, "base")]["CT_sc"])

print(f"{'cubo':18s} {'grupo':9s} frustradas (38 -> 76)            Q_sc (38 -> 76)     dQ      dCT")
for c in cubos:
    b, o = V.get((c, "base")), V.get((c, "ov76"))
    if not (b and o):
        print(f"{c:18s} {grupo[c]:9s} INCOMPLETO")
        continue
    print(f"{c:18s} {grupo[c]:9s} {b['frustradas']}/{b['arestas']} {100*float(b['frac_frustradas']):5.1f}% -> "
          f"{o['frustradas']}/{o['arestas']} {100*float(o['frac_frustradas']):5.1f}%   "
          f"{float(b['Q_sc']):.3f} -> {float(o['Q_sc']):.3f}   {dq(c):+.3f}  {dct(c):+.3f}")

al = [c for c in ok if grupo[c] == "alarme"]
pe = [c for c in ok if grupo[c] == "perdido"]
co = [c for c in ok if grupo[c] == "controle"]
n_al = sum(1 for c in cubos if grupo[c] == "alarme")
n_pe = sum(1 for c in cubos if grupo[c] == "perdido")
n_co = sum(1 for c in cubos if grupo[c] == "controle")

g = sum(dq(c) >= 0.03 for c in al)
s1 = "PASSA" if len(al) == n_al and g >= 4 else ("FALHA" if len(al) == n_al else "INCOMPLETO")
print(f"\nS1 Q sem corte sobe >= 0,03 em {g}/{len(al)} do alarme (previsao >= 4 de 5) -> {s1}")
piora = [c for c in co if dq(c) < -0.02]
s2 = "INCOMPLETO" if len(co) < n_co else ("PASSA" if not piora else "FALHA " + str(piora))
print(f"S2 nenhum controle cai mais de 0,02 -> {s2}")
if len(al) == n_al and len(pe) == n_pe and pe:
    ma, mp = st.median(dq(c) for c in al), st.median(dq(c) for c in pe)
    print(f"S3 mediana dQ perdidos {mp:+.3f} < alarme {ma:+.3f} -> {'PASSA' if mp < ma else 'FALHA'}")
else:
    print("S3 -> INCOMPLETO")

print("\n== exploratorio (sem criterio)")
todos = []
for r in (list(csv.DictReader(open("resultados_remedio.csv"))) if os.path.exists("resultados_remedio.csv") else []):
    if r["braco"] == "ov76":
        b = next(x for x in csv.DictReader(open("resultados_remedio.csv")) if x["cubo"] == r["cubo"] and x["braco"] == "base")
        todos.append((r["cubo"], float(b["frac_frustradas"]), float(r["frac_frustradas"]),
                      float(r["Q_sc"]) - float(b["Q_sc"]), float(r["Q_sc"])))
for c in ok:
    todos.append((c, float(V[(c, "base")]["frac_frustradas"]), float(V[(c, "ov76")]["frac_frustradas"]), dq(c),
                  float(V[(c, "ov76")]["Q_sc"])))
print(f"cubos em overlap 76: {len(todos)}")
for c, f38, f76, d, q76 in sorted(todos, key=lambda t: -t[2]):
    print(f"  {c:18s} frustr 76 {100*f76:5.1f}%  Q76 {q76:.3f}  {'ruim' if q76 < 0.85 else 'bom'}")
# menor limiar L tal que todo cubo com frustr76 >= L tem Q76 < 0,85
cand = sorted({t[2] for t in todos})
L = next((x for x in cand if all(t[4] < 0.85 for t in todos if t[2] >= x)), None)
print(f"menor fracao (overlap 76) a partir da qual todos tem Q < 0,85: {None if L is None else f'{100*L:.1f}%'}")
print(f"cubos com frustr76 >= 5%: {sum(t[2] >= 0.05 for t in todos)}, desses ruins: "
      f"{sum(t[2] >= 0.05 and t[4] < 0.85 for t in todos)}")
if len(todos) >= 5:
    rho, p = spearmanr([t[1] for t in todos], [t[3] for t in todos])
    print(f"Spearman(frustradas no 38, ganho de Q) em {len(todos)} cubos = {rho:.3f} (p={p:.2g})")
print("PRONTO")
