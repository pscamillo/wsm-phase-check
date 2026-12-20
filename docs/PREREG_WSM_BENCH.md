# PREREG — WSM v3 entre rolos (19/12/2026)
Pergunta: a superficie extraida da fase da WSM v3 se mantem inteira de forma parecida entre rolos?
Rolos/volumes/escala: tabela em bench_wsm.py (ROLOS), ~8-9.6 um efetivos.
Cubo: 1024^3 na escala usada; z = meio do volume; (y,x) = janela 1024x1024 com maior fracao de voxels !=0
no nivel 8x mais grosso (fatia do meio); empate -> mais perto do centro. Nenhuma escolha manual.
Extracao: extract_cube_sheet_surfaces(phase meia-res, band, fg=band>0, grid_step=1), sem filtros.
Metricas: n_pedacos; area mediana (cm2); FRACAO DA AREA em pedacos >= 0.06 cm2 (metrica principal);
cobertura da band (>0.5); voltas no cubo (faixa da fase). Comparacao descritiva, sem limiar de sucesso.
Exploratorio depois (fora deste selo): AUC folha-da-fase vs malha manual nos rolos com rotulo.
