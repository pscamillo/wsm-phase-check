# PREREG_WSM_FRUSTRADAS — o diagnóstico de sincronização do próprio infer_volume prevê onde a fase segue as folhas?

Data: 20/12/2026, antes de rodar qualquer cubo novo. Autor: Paulo Sergio Camillo (com Claude).
Encadeamento: PREREG_WSM_BENCH_V2.md (resultado selado 19/12 23:14), PREREG_WSM_FIBRAS.md
(+ 2 erratas), análises exploratórias de 20/12 (corte radial, revisão crítica).

## 1. Origem (exploratório, já visto)

O estágio 2 do `infer_volume` grava em `phase_sync.json` → `offset_stats` quantas ligações
entre tiles vizinhos foram descartadas por sinal incoerente (`frustrated_omitted`), entre
outras estatísticas. Nos 32 cubos cegos do bench v2, olhados DEPOIS dos dados, a fração
`frustrated_omitted / edges` teve Spearman −0,89 com o termômetro Q sem as faces do corte
radial. Como foi achado olhando os dados, precisa de confirmação em cubos novos.

## 2. Cubos (regra fixa)

- Rolos, volumes, escalas, checkpoint e comando do WSM: os mesmos do bench v2
  (`bench_v2.py`: `faixa_papiro`, `janela`, `wsm`; villa 4aedfb2, sem umbilico).
- 2 cubos novos por rolo, centrados em z = z0 + f·(z1 − z0), f ∈ {0,40; 0,60} (16 cubos).
- Primário: cubos cuja sobreposição em z com algum cubo do v2 do mesmo rolo é < 50%.
  Os outros ficam no secundário e são listados.
- Cubo cujo WSM ou medida falhar fica fora e é listado.

## 3. Medidas (código selado: bench_v3.py, mc_teste3.py, analisa_v3.py)

- `frac_frustradas` = `frustrated_omitted / edges` do `phase_sync.json`.
- Termômetro Q e CT **sem as faces a menos de 24 voxels do plano do corte radial**
  (`mc_teste3.py`, `cosQ_frac09_sem_corte`, `cosCT_frac09_sem_corte`). Em cubos sem
  umbilico estimado, igual ao termômetro normal.

## 4. Previsões

- **H1**: Spearman(frac_frustradas, Q sem corte) ≤ −0,60.
- **H2** (sem modelo do lado da régua): Spearman(frac_frustradas, CT sem corte) ≤ −0,50.
- **H3**: o 490B tem a maior mediana de frac_frustradas entre os 8 rolos.

Reportado sem critério: correlação com o Q de todas as faces, resíduos, tiles travados.

## 5. Interpretação fixada antes

- H1 e H2 passam: a estatística que o `infer_volume` já grava serve de checagem sem rótulo
  e sem custo de onde a fase global é confiável; entra na submissão como resultado selado.
- H1 passa e H2 falha: concorda com o termômetro do próprio modelo, mas não com o CT;
  declarado como possível autoconcordância.
- H1 falha: o −0,89 do v2 foi sorte ou sobreajuste; fica como nota exploratória.
- H3 é secundária e não muda as conclusões acima.
