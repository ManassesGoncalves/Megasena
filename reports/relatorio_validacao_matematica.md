# Relatório de Validação Matemática — Mega Analytics

Este documento registra as fórmulas exatas e os testes cruzados independentes implementados e verificados via `pytest`.

## 1. Espaço Amostral e Probabilidade Simples

- Fórmula principal (`math.comb(60, 6)`): **50.063.860**
- Fórmula independente (`60! / (6! × 54!)`): **50.063.860**
- Probabilidade de uma aposta simples: **1 / 50.063.860** (≈ 0,0000019974%)

## 2. Distribuição Exata de Pares e Ímpares

Fórmula hipergeométrica exata: $P(k \text{ pares}) = \frac{\binom{30}{k}\binom{30}{6-k}}{\binom{60}{6}}$

| Pares | Ímpares | Combinações | Probabilidade Exata |
|---:|---:|---:|---:|
| 0 | 6 | 593.775 | 1,1860% |
| 1 | 5 | 4.275.180 | **8,5395%** |
| 2 | 4 | 11.921.175 | 23,8119% |
| 3 | 3 | 16.483.600 | 32,9251% |
| 4 | 2 | 11.921.175 | 23,8119% |
| 5 | 1 | 4.275.180 | **8,5395%** |
| 6 | 0 | 593.775 | 1,1860% |
| **Total** | | **50.063.860** | **100,0000%** |

> *Observação de auditoria:* A tabela preliminar fornecida no rascunho indicava `8,53%` para 1P/5I e 5P/1I; o valor exato arredondado para 2 casas é **`8,54%`**.

## 3. Soma das 6 Dezenas (Validação Cruzada DP vs Fórmula Fechada)

- Programação dinâmica exata sobre `1..60` (somas de 21 a 345):
  - Total de combinações somadas: **50.063.860**
  - Média (DP): **183,0000** vs fórmula fechada `6 × 61 / 2 = 183,0000`
  - Variância (DP): **1.647,0000** vs fórmula fechada com correção de população finita `6 × (3599/12) × (54/59) = 1.647,0000`
  - Desvio-padrão exato: **40,5832**

## 4. Pares Consecutivos, Duplas, Trincas e Repetições

- **Pares consecutivos esperados por sorteio:** DP exata = **0,5000** vs linearidade da esperança `59 × C(58,4)/C(60,6) = 0,5000`
- **Coocorrência de dupla:** `1 / 118` (≈ 0,8475%)
- **Coocorrência de trinca:** `1 / 1.711` (≈ 0,0584%)
- **Repetições médias entre 2 sorteios independentes:** `0,6000`
- **Intervalo médio esperado entre aparições da mesma dezena:** `(1 − 0,1)/0,1 = 9,00` concursos pulados (diferença média = 10,00 concursos)
- **Esperança da j-ésima dezena ordenada (`d1..d6`):** `j × 61 / 7` (`8,71 | 17,43 | 26,14 | 34,86 | 43,57 | 52,29`)

## 5. Calibração do Teste de Uniformidade (Sem Reposição)

Como 6 bolas são extraídas **sem reposição**, a estatística qui-quadrado ingênua é contraída por covariância negativa entre bolas do mesmo concurso. O fator de correção exato `(60 − 1) / (60 − 6) = 59/54` restaura a distribuição assintótica `χ²(df=59)` — **confirmado via teste KS Monte Carlo** em `tests/test_stats_engine.py`.

## 6. Controle de Falsas Descobertas (Múltiplas Comparações)

- `1.770` duplas testadas simultaneamente → ~88,5 falsos positivos esperados sob `p < 0,05` sem correção.
- `34.220` trincas testadas simultaneamente → ~1.711 falsos positivos esperados sob `p < 0,05` sem correção.
- Aplicamos **Benjamini-Hochberg (FDR)** e **Bonferroni** em todas as baterias de duplas, trincas e comparação Fisher (Virada vs Regular).
