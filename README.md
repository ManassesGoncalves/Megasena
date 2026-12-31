# Mega Analytics — Inteligência Estatística e Probabilística da Mega-Sena

Sistema completo, auditado e reproduzível de análise matemática, estatística e probabilística da **Mega-Sena** (desde 1996) e da **Mega da Virada** (desde 2009), com dados oficiais da API das Loterias Caixa.

> **Aviso Estatístico:** Padrões históricos descrevem o passado e NÃO alteram probabilidades futuras. Em um sorteio justo sem reposição, toda combinação de 6 dezenas distintas possui exatamente a mesma chance: **1 em 50.063.860**.

## Arquitetura Completa

```text
mega-analytics/
├── pyproject.toml
├── data/
│   ├── mega_analytics.db                  # SQLite (WAL, 3.099 concursos, auditoria e histórico)
│   └── raw/caixa_contests_raw.jsonl       # Payloads JSON originais da Caixa
├── src/mega_analytics/
│   ├── config.py                          # Constantes e URL oficial
│   ├── models.py                          # Validação estrita Pydantic v2
│   ├── database.py                        # Persistência SQLite (pronta para PostgreSQL)
│   ├── ingestion.py                       # Sync assíncrono httpx c/ retry, backoff e resume
│   ├── validator.py                       # Integridade histórica e classificação Mega da Virada
│   ├── combinatorics.py                   # Fórmulas exatas C(60,6), DP soma, paridade, consecutivos
│   ├── stats_engine.py                    # Motor estatístico c/ χ² ajustado e FDR-BH/Bonferroni
│   ├── advanced_stats.py                  # Matriz 60×60 de coocorrência e PCA/K-Means
│   ├── simulation.py                      # Simulador Monte Carlo vetorizado e reproduzível
│   ├── generator.py                       # Gerador (Aleatório / Exploratório) e Comparador
│   ├── pdf_export.py                      # Exportação real de relatório executivo em PDF
│   ├── report.py                          # Pipeline CLI e gerador de MD/JSON/CSV
│   └── api.py                             # API REST FastAPI
├── frontend/                              # Dashboard React + TypeScript + Vite + Plotly
├── scripts/
│   ├── sync_and_report.py                 # Importar + validar + gerar relatório CLI
│   └── start_app.ps1                      # Inicia Backend + Frontend juntos no Windows
├── tests/                                 # Testes unitários, matemáticos e de integração
└── reports/
    ├── primeiro_relatorio_estatistico.md
    ├── relatorio_validacao_matematica.md
    ├── relatorio_estatistico.json
    ├── frequencias_dezenas.csv
    └── mega_da_virada.csv
```

## Como Executar no Windows (PowerShell)

### Opção rápida (Backend + Frontend juntos)
```powershell
.\scripts\start_app.ps1
```

Ou, dentro da pasta `frontend`, onde `npm run dev` inicia ambos:
```powershell
npm run dev
```

Para iniciar somente o frontend (quando a API já estiver em execução):
```powershell
npm run dev:frontend
```

- **Dashboard:** `http://localhost:5173`
- **API Docs (Swagger):** `http://127.0.0.1:8000/docs`

### Executar testes automatizados
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### Atualizar base histórica direto da Caixa (CLI)
```powershell
.\.venv\Scripts\python.exe scripts\sync_and_report.py
```

### Executar manualmente em dois terminais
```powershell
# Terminal 1 — API FastAPI
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m uvicorn mega_analytics.api:app --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend React + Plotly
cd frontend
npm run dev
```

## Deploy na Vercel

O projeto usa dois serviços Vercel:

- `app`: API FastAPI, publicada em `/api/*`
- `frontend`: aplicação Vite/React, publicada na raiz do domínio

Execute `vercel dev` na raiz do repositório para iniciar ambos os serviços localmente.

## Funcionalidades Disponíveis no Dashboard

1. **Visão Geral** — KPIs, integridade da base, uniformidade, soma média, botão de sincronização Caixa, tabela dos últimos concursos.
2. **Frequências & Atrasos** — gráfico interativo com janelas móveis (50/100/200/500/Completo), rankings top/bottom, atraso atual vs teórico.
3. **Padrões & Somas** — paridade vs teoria exata, faixas 01–10 até 51–60, histograma da soma vs curva combinatória exata (DP), consecutivos, repetições, posições ordenadas e períodos de 500 concursos.
4. **Coocorrência & Clusters** — heatmap 60×60 de desvios, duplas/trincas com correção FDR-BH/Bonferroni e clusters exploratórios PCA/K-Means.
5. **Mega da Virada** — painel 100% isolado com as 17 edições (2009–2025), aviso explícito de amostra pequena, nunca sorteadas vs esperado e testes Mann-Whitney/Fisher.
6. **Simulador Monte Carlo** — 10.000 até 1.000.000 de sorteios sintéticos com semente reproduzível comparados ao real e à teoria.
7. **Gerador & Comparador** — Modo A (Aleatório) e Modo B (Exploratório com filtros), cobertura exata, download CSV e comparador de qualquer combinação contra todo o histórico.
8. **Histórico & Relatórios** — registro auditável de execuções/sincronizações + exportação real em **PDF** e **CSV**.
