# Mega Analytics — Primeiro Relatório Estatístico Auditado

- **Gerado em:** 28/12/2026 18:47:53
- **Fonte primária:** API oficial das Loterias Caixa (`servicebus2.caixa.gov.br/portaldeloterias/api/megasena`)
- **Total de concursos analisados:** 3.099 (#1 em 1996-03-11 até #3099 em 2026-12-15)
- **Concursos regulares:** 3.082 | **Mega da Virada:** 17 edições
- **Combinações possíveis C(60,6):** 50.063.860 (1 em 50.063.860)

> **Nota Metodológica:** Padrões históricos descrevem o passado e NÃO alteram probabilidades futuras. Em um sorteio justo sem reposição, toda combinação de 6 dezenas distintas tem exatamente a mesma chance (1 em 50.063.860).

## 1. Validação de Integridade da Base

- **Status geral:** APROVADO
- **Concursos ausentes:** 0
- **Anomalias de integridade:** 0
- **Edições da Mega da Virada identificadas:** 17
- **Anos faltantes (Virada):** []
- **Anos duplicados (Virada):** {}
- **Concursos com arrecadação zerada (histórico antigo):** 1069

**Registros de auditoria de concursos especiais (regras compostas / exceções):**
- Concurso #1140 (2009-12-31) | indicador=1 | pico=21.56x | nota=`classificada_sem_flag_2_via_data_e_arrecadacao` | motivo=['data_31_12', 'pico_arrecadacao=21.6x', 'nao_acumulado']
- Concurso #1245 (2010-12-31) | indicador=1 | pico=13.88x | nota=`classificada_sem_flag_2_via_data_e_arrecadacao` | motivo=['data_31_12', 'pico_arrecadacao=13.9x', 'nao_acumulado']
- Concurso #1350 (2011-12-31) | indicador=1 | pico=17.81x | nota=`classificada_sem_flag_2_via_data_e_arrecadacao` | motivo=['data_31_12', 'pico_arrecadacao=17.8x', 'nao_acumulado']
- Concurso #1455 (2012-12-31) | indicador=1 | pico=13.05x | nota=`classificada_sem_flag_2_via_data_e_arrecadacao` | motivo=['data_31_12', 'pico_arrecadacao=13.1x', 'nao_acumulado']
- Concurso #1560 (2013-12-31) | indicador=1 | pico=14.4x | nota=`classificada_sem_flag_2_via_data_e_arrecadacao` | motivo=['data_31_12', 'pico_arrecadacao=14.4x', 'nao_acumulado']
- Concurso #1665 (2014-12-31) | indicador=1 | pico=22.82x | nota=`classificada_sem_flag_2_via_data_e_arrecadacao` | motivo=['data_31_12', 'pico_arrecadacao=22.8x', 'nao_acumulado']
- Concurso #1775 (2015-12-31) | indicador=1 | pico=6.64x | nota=`classificada_sem_flag_2_via_data_e_arrecadacao` | motivo=['data_31_12', 'pico_arrecadacao=6.6x', 'nao_acumulado']
- Concurso #1890 (2016-12-31) | indicador=1 | pico=18.41x | nota=`classificada_sem_flag_2_via_data_e_arrecadacao` | motivo=['data_31_12', 'pico_arrecadacao=18.4x', 'nao_acumulado']
- Concurso #3010 (2026-05-24) | indicador=2 | pico=9.89x | nota=`concurso_especial_nao_virada_fora_de_31_12_ou_01_01` | motivo=['indicador_concurso_especial=2', 'fora_janela_virada']

## 2. Frequência das Dezenas (Histórico Completo)

- **Esperado por dezena:** 309,90 aparições (10,00% dos concursos)
- **Teste qui-quadrado de uniformidade (ajustado p/ sorteio sem reposição, fator 59/54):** χ² = 93,62 (df = 59), **p = 0,0028**
- **Interpretação:** Desvio estatisticamente detectado em α=0,05.

### 10 dezenas mais sorteadas

| Dezena | Freq. | % Concursos | Desvio | Z-score | IC95% | Últ. 50 | Últ. 100 | Últ. 200 | Últ. 500 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 365 | 11,78% | +55,10 | 3,30 | [10,7–13,0]% | 9 | 12 | 25 | 63 |
| 53 | 352 | 11,36% | +42,10 | 2,52 | [10,3–12,5]% | 5 | 10 | 21 | 51 |
| 05 | 337 | 10,87% | +27,10 | 1,62 | [9,8–12,0]% | 5 | 13 | 18 | 49 |
| 37 | 336 | 10,84% | +26,10 | 1,56 | [9,8–12,0]% | 7 | 10 | 25 | 54 |
| 27 | 334 | 10,78% | +24,10 | 1,44 | [9,7–11,9]% | 6 | 15 | 30 | 65 |
| 33 | 333 | 10,74% | +23,10 | 1,38 | [9,7–11,9]% | 6 | 13 | 24 | 52 |
| 30 | 332 | 10,71% | +22,10 | 1,32 | [9,7–11,9]% | 8 | 17 | 27 | 56 |
| 17 | 331 | 10,68% | +21,10 | 1,26 | [9,6–11,8]% | 7 | 15 | 25 | 58 |
| 38 | 331 | 10,68% | +21,10 | 1,26 | [9,6–11,8]% | 8 | 10 | 22 | 56 |
| 43 | 329 | 10,62% | +19,10 | 1,14 | [9,6–11,8]% | 8 | 15 | 22 | 58 |

### 10 dezenas menos sorteadas

| Dezena | Freq. | % Concursos | Desvio | Z-score | IC95% | Últ. 50 | Últ. 100 | Últ. 200 | Últ. 500 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26 | 250 | 8,07% | -59,90 | -3,59 | [7,2–9,1]% | 0 | 3 | 12 | 33 |
| 21 | 262 | 8,45% | -47,90 | -2,87 | [7,5–9,5]% | 4 | 11 | 21 | 42 |
| 55 | 265 | 8,55% | -44,90 | -2,69 | [7,6–9,6]% | 3 | 8 | 15 | 44 |
| 15 | 276 | 8,91% | -33,90 | -2,03 | [8,0–10,0]% | 2 | 4 | 18 | 48 |
| 22 | 281 | 9,07% | -28,90 | -1,73 | [8,1–10,1]% | 6 | 14 | 22 | 47 |
| 03 | 285 | 9,20% | -24,90 | -1,49 | [8,2–10,3]% | 3 | 6 | 17 | 43 |
| 12 | 286 | 9,23% | -23,90 | -1,43 | [8,3–10,3]% | 3 | 6 | 12 | 33 |
| 31 | 287 | 9,26% | -22,90 | -1,37 | [8,3–10,3]% | 3 | 8 | 18 | 45 |
| 07 | 289 | 9,33% | -20,90 | -1,25 | [8,4–10,4]% | 4 | 8 | 18 | 46 |
| 48 | 290 | 9,36% | -19,90 | -1,19 | [8,4–10,4]% | 8 | 13 | 21 | 50 |

## 3. Maiores Atrasos Atuais

> Atraso histórico NÃO aumenta a probabilidade futura de uma dezena. Em sorteios independentes, cada dezena mantém probabilidade exata de 6/60 = 10% por concurso.

| Dezena | Atraso Atual | Maior Histórico | Intervalo Médio | Teórico |
|---:|---:|---:|---:|---:|
| 26 | 52 | 88 | 11,07 | 9,00 |
| 56 | 41 | 67 | 8,56 | 9,00 |
| 15 | 39 | 65 | 10,09 | 9,00 |
| 45 | 28 | 62 | 9,17 | 9,00 |
| 52 | 28 | 57 | 8,97 | 9,00 |
| 55 | 24 | 72 | 10,61 | 9,00 |
| 02 | 22 | 61 | 8,97 | 9,00 |
| 07 | 21 | 65 | 9,67 | 9,00 |
| 05 | 20 | 46 | 8,16 | 9,00 |
| 41 | 20 | 60 | 8,77 | 9,00 |

## 4. Distribuição Pares e Ímpares

| Pares | Ímpares | Observado | % Obs. | % Teórico Exato | Esperado | Desvio |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 6 | 40 | 1,29% | 1,19% | 36,76 | +3,24 |
| 1 | 5 | 272 | 8,78% | 8,54% | 264,64 | +7,36 |
| 2 | 4 | 745 | 24,04% | 23,81% | 737,93 | +7,07 |
| 3 | 3 | 956 | 30,85% | 32,93% | 1.020,35 | -64,35 |
| 4 | 2 | 754 | 24,33% | 23,81% | 737,93 | +16,07 |
| 5 | 1 | 294 | 9,49% | 8,54% | 264,64 | +29,36 |
| 6 | 0 | 38 | 1,23% | 1,19% | 36,76 | +1,24 |

Teste χ²: stat = 8,27, df = 6, **p = 0,2192**

## 5. Distribuição por Faixas (01–10 até 51–60)

| Faixa | Bolas Obs. | % Bolas | Esperado | Desvio |
|:---|---:|---:|---:|---:|
| 01-10 | 3.134 | 16,86% | 3.099,00 | +35,00 |
| 11-20 | 3.057 | 16,44% | 3.099,00 | -42,00 |
| 21-30 | 3.030 | 16,30% | 3.099,00 | -69,00 |
| 31-40 | 3.179 | 17,10% | 3.099,00 | +80,00 |
| 41-50 | 3.121 | 16,79% | 3.099,00 | +22,00 |
| 51-60 | 3.073 | 16,53% | 3.099,00 | -26,00 |

**Perfis mais frequentes por faixa:**

| Perfil | Observado | % Obs. | % Teórico | Esperado |
|:---|---:|---:|---:|---:|
| 2-2-1-1-0-0 | 1116 | 36,01% | 36,40% | 1.128,14 |
| 2-1-1-1-1-0 | 849 | 27,40% | 26,97% | 835,66 |
| 3-1-1-1-0-0 | 482 | 15,55% | 14,38% | 445,69 |
| 3-2-1-0-0-0 | 379 | 12,23% | 12,94% | 401,12 |
| 2-2-2-0-0-0 | 110 | 3,55% | 3,64% | 112,81 |
| 4-1-1-0-0-0 | 71 | 2,29% | 2,52% | 78,00 |
| 1-1-1-1-1-1 | 60 | 1,94% | 2,00% | 61,90 |
| 4-2-0-0-0-0 | 19 | 0,61% | 0,57% | 17,55 |

## 6. Soma das Seis Dezenas

- **Observado:** mín = 63, Q1 = 155,0, mediana = 184,0, média = 183,07, Q3 = 211,0, máx = 331, DP = 39,97, moda = 182 (43x)
- **Teórico exato:** média = 183,00, DP = 40,58
- **Assimetria / Curtose excessiva:** 0,0049 / -0,1650
- **Teste KS vs distribuição combinatória exata:** D = 0,0191, p (conservador) = 0,2036

## 7. Sequências Consecutivas e Intervalos

- **Média de pares consecutivos/sorteio:** observado = 0,4934 | teórico exato = 0,5000
- **Concursos com ≥ 1 par consecutivo:** 1302 (42,01%)
- **Concursos com trinca (ou mais) consecutiva:** 98
- **Intervalo interno médio entre dezenas ordenadas:** 8,72 (mediana 7,0, máx 44)

## 8. Duplas e Trincas (com Correção para Múltiplas Comparações)

- **Duplas testadas:** 1.770 | esperado/dupla = 26,26 | p < 0,05 bruto: **107** (esperado por acaso: 88.5) | **FDR-BH (q < 0,05): 0** | **Bonferroni: 0**
- **Trincas testadas:** 34.220 | esperado/trinca = 1,81 | p < 0,05 bruto: **1336** (esperado por acaso: 1711.0) | **FDR-BH (q < 0,05): 0** | **Bonferroni: 0**

**Top 10 duplas mais frequentes:**

| Dupla | Obs. | Esp. | p bruto | q FDR-BH | Sig. FDR? |
|:---|---:|---:|---:|---:|:---:|
| 36-53 | 43 | 26,26 | 0,0022 | 0,6076 | Não |
| 05-27 | 43 | 26,26 | 0,0022 | 0,6076 | Não |
| 23-53 | 42 | 26,26 | 0,0042 | 0,6179 | Não |
| 38-53 | 42 | 26,26 | 0,0042 | 0,6179 | Não |
| 04-52 | 42 | 26,26 | 0,0042 | 0,6179 | Não |
| 41-58 | 41 | 26,26 | 0,0077 | 0,6591 | Não |
| 05-11 | 41 | 26,26 | 0,0077 | 0,6591 | Não |
| 10-33 | 40 | 26,26 | 0,0105 | 0,6591 | Não |
| 41-53 | 40 | 26,26 | 0,0105 | 0,6591 | Não |
| 06-28 | 40 | 26,26 | 0,0105 | 0,6591 | Não |

**Top 10 trincas mais frequentes:**

| Trinca | Obs. | Esp. | p bruto | q FDR-BH | Sig. FDR? |
|:---|---:|---:|---:|---:|:---:|
| 05-24-25 | 8 | 1,81 | 0,0006 | 0,8799 | Não |
| 29-38-50 | 8 | 1,81 | 0,0006 | 0,8799 | Não |
| 04-28-30 | 8 | 1,81 | 0,0006 | 0,8799 | Não |
| 06-11-40 | 8 | 1,81 | 0,0006 | 0,8799 | Não |
| 04-27-52 | 8 | 1,81 | 0,0006 | 0,8799 | Não |
| 04-17-52 | 8 | 1,81 | 0,0006 | 0,8799 | Não |
| 29-32-38 | 8 | 1,81 | 0,0006 | 0,8799 | Não |
| 09-41-49 | 8 | 1,81 | 0,0006 | 0,8799 | Não |
| 36-53-55 | 8 | 1,81 | 0,0006 | 0,8799 | Não |
| 24-25-42 | 8 | 1,81 | 0,0006 | 0,8799 | Não |

## 9. Repetições entre Concursos Consecutivos e Similares

- **Média de dezenas repetidas entre concursos consecutivos:** observado = 0,5810 | teórico = 0,6000
- **Combinações idênticas (6/6) na história:** 0
- **Pares de concursos com 5 dezenas em comum:** 26

| Repetidas | Obs. | % Obs. | % Teórico | Esp. |
|---:|---:|---:|---:|---:|
| 0 | 1609 | 51,94% | 51,588% | 1.598,21 |
| 1 | 1208 | 38,99% | 37,902% | 1.174,20 |
| 2 | 254 | 8,20% | 9,475% | 293,55 |
| 3 | 25 | 0,81% | 0,991% | 30,70 |
| 4 | 1 | 0,03% | 0,043% | 1,33 |
| 5 | 1 | 0,03% | 0,001% | 0,02 |
| 6 | 0 | 0,00% | 0,000% | 0,00 |

## 10. Posições Ordenadas e Independência Temporal

| Posição | Média Obs. | Média Teórica | Mediana | DP | Mín | Máx |
|---:|---:|---:|---:|---:|---:|---:|
| d1 | 8,60 | 8,71 | 7,0 | 6,96 | 01 | 50 |
| d2 | 17,36 | 17,43 | 16,0 | 9,12 | 02 | 51 |
| d3 | 26,30 | 26,14 | 26,0 | 9,99 | 03 | 56 |
| d4 | 35,04 | 34,86 | 35,0 | 9,80 | 07 | 58 |
| d5 | 43,56 | 43,57 | 45,0 | 8,99 | 11 | 59 |
| d6 | 52,21 | 52,29 | 54,0 | 6,97 | 22 | 60 |

- **Autocorrelação soma (lag 1):** r = -0,0227 (p = 0,2066)
- **Autocorrelação pares (lag 1):** r = -0,0123 (p = 0,4951)
- **Runs test (soma > 183):** 1574 runs obs. vs 1.540,9 esp., z = 1,19, p = 0,2329

## 11. Comparação por Períodos (Blocos de 500 Concursos)

| Período | Concursos | N | Soma Média | Pares Médio | χ² Uniform. | p-valor |
|:---|:---|---:|---:|---:|---:|---:|
| 1996–2003 | #1–#500 | 500 | 185,13 | 3,002 | 69,36 | 0,1677 |
| 2003–2008 | #501–#1000 | 500 | 184,81 | 2,938 | 48,03 | 0,8456 |
| 2008–2013 | #1001–#1500 | 500 | 180,38 | 3,072 | 73,12 | 0,1023 |
| 2013–2017 | #1501–#2000 | 500 | 181,00 | 3,036 | 56,29 | 0,5760 |
| 2018–2022 | #2001–#2500 | 500 | 184,02 | 3,028 | 88,94 | 0,0071 |
| 2022–2026 | #2501–#3000 | 500 | 183,68 | 3,010 | 56,03 | 0,5858 |
| 2026–2026 | #3001–#3099 | 99 | 180,01 | 3,040 | 67,92 | 0,1995 |

## 12. Módulo Exclusivo — Mega da Virada

> **Aviso de amostra:** AMOSTRA PEQUENA (N = 17 edições). Com apenas 17 sorteios, a variabilidade aleatória é enorme: espera-se teoricamente cerca de 10.0 dezenas nunca sorteadas por puro acaso. Nenhuma recorrência nessa amostra constitui vantagem probabilística.

### Todas as edições identificadas

| Edição | Concurso | Data | Dezenas | Soma | P/I | Ganhadores Sena |
|---:|---:|:---|:---|---:|:---:|---:|
| 2009 | #1140 | 2009-12-31 | 10 - 27 - 40 - 46 - 49 - 58 | 230 | 4/2 | 2 |
| 2010 | #1245 | 2010-12-31 | 02 - 10 - 34 - 37 - 43 - 50 | 176 | 4/2 | 4 |
| 2011 | #1350 | 2011-12-31 | 03 - 04 - 29 - 36 - 45 - 55 | 172 | 2/4 | 5 |
| 2012 | #1455 | 2012-12-31 | 14 - 32 - 33 - 36 - 41 - 52 | 208 | 4/2 | 3 |
| 2013 | #1560 | 2013-12-31 | 20 - 30 - 36 - 38 - 47 - 53 | 224 | 4/2 | 4 |
| 2014 | #1665 | 2014-12-31 | 01 - 05 - 11 - 16 - 20 - 56 | 109 | 3/3 | 4 |
| 2015 | #1775 | 2015-12-31 | 02 - 18 - 31 - 42 - 51 - 56 | 200 | 4/2 | 6 |
| 2016 | #1890 | 2016-12-31 | 05 - 11 - 22 - 24 - 51 - 53 | 166 | 2/4 | 6 |
| 2017 | #2000 | 2017-12-31 | 03 - 06 - 10 - 17 - 34 - 37 | 107 | 3/3 | 17 |
| 2018 | #2110 | 2018-12-31 | 05 - 10 - 12 - 18 - 25 - 33 | 103 | 3/3 | 52 |
| 2019 | #2220 | 2019-12-31 | 03 - 35 - 38 - 40 - 57 - 58 | 231 | 3/3 | 4 |
| 2020 | #2330 | 2020-12-31 | 17 - 20 - 22 - 35 - 41 - 42 | 177 | 3/3 | 2 |
| 2021 | #2440 | 2021-12-31 | 12 - 15 - 23 - 32 - 33 - 46 | 161 | 3/3 | 2 |
| 2022 | #2550 | 2022-12-31 | 04 - 05 - 10 - 34 - 58 - 59 | 170 | 4/2 | 5 |
| 2023 | #2670 | 2023-12-31 | 21 - 24 - 33 - 41 - 48 - 56 | 223 | 3/3 | 5 |
| 2024 | #2810 | 2024-12-31 | 01 - 17 - 19 - 29 - 50 - 57 | 173 | 1/5 | 8 |
| 2025 | #2955 | 2026-01-01 | 09 - 13 - 21 - 32 - 33 - 59 | 167 | 1/5 | 6 |

- **Dezenas mais frequentes (esp. = 1,70x):** **10** (5x), **33** (5x), **05** (4x), **03** (3x), **17** (3x), **20** (3x), **32** (3x), **34** (3x), **36** (3x), **41** (3x)
- **Dezenas nunca sorteadas (8 vs ~10,0 esperadas por acaso):** 07, 08, 26, 28, 39, 44, 54, 60
- **Uniformidade (χ² ajustado):** 49,23 (p = 0,8138)

### Comparação: Mega da Virada vs Regular

- **Soma média:** Virada = 176,29 vs Regular = 183,11 (Mann-Whitney p = 0,6286)
- **Média de pares:** Virada = 3,000 vs Regular = 3,015 (Mann-Whitney p = 0,8965)
- **Diferença por dezena (Fisher exato, 60 testes):** p < 0,05 bruto = 2 | **FDR-BH = 0** (menor q = 1,0000)
