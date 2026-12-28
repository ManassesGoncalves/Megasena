"""Pipeline CLI para importar, validar e gerar o primeiro relatório estatístico completo."""

from __future__ import annotations

import asyncio
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from mega_analytics.config import DB_PATH, REPORTS_DIR
from mega_analytics.database import (
    fetch_all_contests,
    get_connection,
    init_db,
    save_validation_log,
)
from mega_analytics.ingestion import sync_all_contests
from mega_analytics.stats_engine import run_full_statistical_analysis
from mega_analytics.validator import validate_database


def _fmt_num(val: float | int, dec: int = 2) -> str:
    if isinstance(val, int):
        return f"{val:,}".replace(",", ".")
    return f"{val:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render_markdown_report(validation: dict[str, Any], stats: dict[str, Any]) -> str:
    meta = stats["metadata"]
    freq = stats["frequencies"]
    unif = freq["uniformity_test"]
    delays = stats["delays"]
    parity = stats["parity"]
    ranges = stats["ranges"]
    sums = stats["sums"]
    seq = stats["sequences"]
    pt = stats["pairs_and_triples"]
    rep = stats["repetitions"]
    pos = stats["positions"]
    indep = stats["temporal_independence"]
    periods = stats["periods"]
    vir = stats["mega_da_virada"]

    lines: list[str] = []
    a = lines.append

    a("# Mega Analytics — Primeiro Relatório Estatístico Auditado")
    a("")
    a(f"- **Gerado em:** {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    a("- **Fonte primária:** API oficial das Loterias Caixa (`servicebus2.caixa.gov.br/portaldeloterias/api/megasena`)")
    a(f"- **Total de concursos analisados:** {_fmt_num(meta['total_concursos'])} (#{meta['primeiro_concurso']} em {meta['primeira_data']} até #{meta['ultimo_concurso']} em {meta['ultima_data']})")
    a(f"- **Concursos regulares:** {_fmt_num(meta['total_regulares'])} | **Mega da Virada:** {meta['total_mega_da_virada']} edições")
    a(f"- **Combinações possíveis C(60,6):** {_fmt_num(meta['combinacoes_possiveis'])} ({meta['probabilidade_aposta_simples']})")
    a("")
    a("> **Nota Metodológica:** Padrões históricos descrevem o passado e NÃO alteram probabilidades futuras. Em um sorteio justo sem reposição, toda combinação de 6 dezenas distintas tem exatamente a mesma chance (1 em 50.063.860).")
    a("")

    # 1. Auditoria
    a("## 1. Validação de Integridade da Base")
    a("")
    a(f"- **Status geral:** {'APROVADO' if validation['is_valid'] else 'ALERTAS ENCONTRADOS'}")
    a(f"- **Concursos ausentes:** {len(validation['missing_contests'])}")
    a(f"- **Anomalias de integridade:** {len(validation['anomalies'])}")
    a(f"- **Edições da Mega da Virada identificadas:** {validation['virada_summary']['count']}")
    a(f"- **Anos faltantes (Virada):** {validation['virada_summary']['missing_years']}")
    a(f"- **Anos duplicados (Virada):** {validation['virada_summary']['duplicate_years']}")
    a(f"- **Concursos com arrecadação zerada (histórico antigo):** {validation['contests_with_zero_revenue']}")
    if validation["anomalies"]:
        a("")
        a("**Detalhes das anomalias:**")
        for anom in validation["anomalies"][:20]:
            a(f"- `{anom}`")
    if validation["virada_summary"]["borderline_or_heuristic"]:
        a("")
        a("**Registros de auditoria de concursos especiais (regras compostas / exceções):**")
        for b in validation["virada_summary"]["borderline_or_heuristic"]:
            nota = b.get("note", "revisar")
            a(f"- Concurso #{b['numero']} ({b['data_apuracao']}) | indicador={b['indicador']} | pico={b['rev_ratio']}x | nota=`{nota}` | motivo={b.get('reasons')}")
    a("")

    # 2. Frequências
    a("## 2. Frequência das Dezenas (Histórico Completo)")
    a("")
    a(f"- **Esperado por dezena:** {_fmt_num(unif['expected_per_ball'], 2)} aparições (10,00% dos concursos)")
    a(f"- **Teste qui-quadrado de uniformidade (ajustado p/ sorteio sem reposição, fator 59/54):** χ² = {_fmt_num(unif['adjusted_chi2'], 2)} (df = {unif['df']}), **p = {_fmt_num(unif['p_value'], 4)}**")
    a(f"- **Interpretação:** {'Compatível com uniformidade (p ≥ 0,05).' if unif['is_uniform_at_05'] else 'Desvio estatisticamente detectado em α=0,05.'}")
    a("")
    a("### 10 dezenas mais sorteadas")
    a("")
    a("| Dezena | Freq. | % Concursos | Desvio | Z-score | IC95% | Últ. 50 | Últ. 100 | Últ. 200 | Últ. 500 |")
    a("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in freq["top_10"]:
        a(
            f"| {r['dezena']:02d} | {r['frequencia']} | {_fmt_num(r['percentual_concursos'], 2)}% "
            f"| {'+' if r['desvio'] >= 0 else ''}{_fmt_num(r['desvio'], 2)} | {_fmt_num(r['z_score'], 2)} "
            f"| [{_fmt_num(r['ic95_inf_pct'], 1)}–{_fmt_num(r['ic95_sup_pct'], 1)}]% "
            f"| {r.get('ultimos_50', '-')} | {r.get('ultimos_100', '-')} | {r.get('ultimos_200', '-')} | {r.get('ultimos_500', '-')} |"
        )
    a("")
    a("### 10 dezenas menos sorteadas")
    a("")
    a("| Dezena | Freq. | % Concursos | Desvio | Z-score | IC95% | Últ. 50 | Últ. 100 | Últ. 200 | Últ. 500 |")
    a("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in freq["bottom_10"]:
        a(
            f"| {r['dezena']:02d} | {r['frequencia']} | {_fmt_num(r['percentual_concursos'], 2)}% "
            f"| {'+' if r['desvio'] >= 0 else ''}{_fmt_num(r['desvio'], 2)} | {_fmt_num(r['z_score'], 2)} "
            f"| [{_fmt_num(r['ic95_inf_pct'], 1)}–{_fmt_num(r['ic95_sup_pct'], 1)}]% "
            f"| {r.get('ultimos_50', '-')} | {r.get('ultimos_100', '-')} | {r.get('ultimos_200', '-')} | {r.get('ultimos_500', '-')} |"
        )
    a("")

    # 3. Atrasos
    a("## 3. Maiores Atrasos Atuais")
    a("")
    a(f"> {delays['warning']}")
    a("")
    a("| Dezena | Atraso Atual | Maior Histórico | Intervalo Médio | Teórico |")
    a("|---:|---:|---:|---:|---:|")
    for r in delays["top_10_delayed"]:
        a(
            f"| {r['dezena']:02d} | {r['atraso_atual']} | {r['maior_atraso_historico']} "
            f"| {_fmt_num(r['intervalo_medio'], 2)} | {_fmt_num(r['intervalo_teorico_esperado'], 2)} |"
        )
    a("")

    # 4. Paridade
    a("## 4. Distribuição Pares e Ímpares")
    a("")
    a("| Pares | Ímpares | Observado | % Obs. | % Teórico Exato | Esperado | Desvio |")
    a("|---:|---:|---:|---:|---:|---:|---:|")
    for r in parity["distribution"]:
        a(
            f"| {r['pares']} | {r['impares']} | {r['observado']} | {_fmt_num(r['percentual_observado'], 2)}% "
            f"| {_fmt_num(r['probabilidade_teorica_pct'], 2)}% | {_fmt_num(r['esperado'], 2)} "
            f"| {'+' if r['desvio'] >= 0 else ''}{_fmt_num(r['desvio'], 2)} |"
        )
    if parity["chi2_test"]:
        ct = parity["chi2_test"]
        a(f"\nTeste χ²: stat = {_fmt_num(ct['chi2'], 2)}, df = {ct['df']}, **p = {_fmt_num(ct['p_value'], 4)}**")
    a("")

    # 5. Faixas
    a("## 5. Distribuição por Faixas (01–10 até 51–60)")
    a("")
    a("| Faixa | Bolas Obs. | % Bolas | Esperado | Desvio |")
    a("|:---|---:|---:|---:|---:|")
    for r in ranges["decade_bands"]:
        a(f"| {r['faixa']} | {_fmt_num(r['observado'])} | {_fmt_num(r['percentual_bolas'], 2)}% | {_fmt_num(r['esperado'], 2)} | {'+' if r['desvio'] >= 0 else ''}{_fmt_num(r['desvio'], 2)} |")
    a("")
    a("**Perfis mais frequentes por faixa:**")
    a("")
    a("| Perfil | Observado | % Obs. | % Teórico | Esperado |")
    a("|:---|---:|---:|---:|---:|")
    for p in ranges["profiles"][:8]:
        a(f"| {p['perfil']} | {p['observado']} | {_fmt_num(p['percentual_observado'], 2)}% | {_fmt_num(p['probabilidade_teorica_pct'], 2)}% | {_fmt_num(p['esperado'], 2)} |")
    a("")

    # 6. Soma
    a("## 6. Soma das Seis Dezenas")
    a("")
    a(f"- **Observado:** mín = {sums['min']}, Q1 = {_fmt_num(sums['q1'], 1)}, mediana = {_fmt_num(sums['median'], 1)}, média = {_fmt_num(sums['mean'], 2)}, Q3 = {_fmt_num(sums['q3'], 1)}, máx = {sums['max']}, DP = {_fmt_num(sums['std'], 2)}, moda = {sums['mode']} ({sums['mode_count']}x)")
    a(f"- **Teórico exato:** média = {_fmt_num(sums['theoretical_mean'], 2)}, DP = {_fmt_num(sums['theoretical_std'], 2)}")
    a(f"- **Assimetria / Curtose excessiva:** {_fmt_num(sums['skewness'], 4)} / {_fmt_num(sums['excess_kurtosis'], 4)}")
    if sums["ks_test_vs_exact_combinatorial"]:
        ks = sums["ks_test_vs_exact_combinatorial"]
        a(f"- **Teste KS vs distribuição combinatória exata:** D = {_fmt_num(ks['d_statistic'], 4)}, p (conservador) = {_fmt_num(ks['p_value_asymptotic_conservative'], 4)}")
    a("")

    # 7. Sequências
    a("## 7. Sequências Consecutivas e Intervalos")
    a("")
    a(f"- **Média de pares consecutivos/sorteio:** observado = {_fmt_num(seq['mean_consecutive_pairs_observed'], 4)} | teórico exato = {_fmt_num(seq['mean_consecutive_pairs_theoretical'], 4)}")
    a(f"- **Concursos com ≥ 1 par consecutivo:** {seq['draws_with_at_least_one_consecutive_pair']} ({_fmt_num(seq['draws_with_at_least_one_consecutive_pair_pct'], 2)}%)")
    a(f"- **Concursos com trinca (ou mais) consecutiva:** {seq['draws_with_triple_or_more_consecutive']}")
    a(f"- **Intervalo interno médio entre dezenas ordenadas:** {_fmt_num(seq['mean_internal_gap'], 2)} (mediana {_fmt_num(seq['median_internal_gap'], 1)}, máx {seq['max_internal_gap']})")
    a("")

    # 8. Duplas e Trincas
    a("## 8. Duplas e Trincas (com Correção para Múltiplas Comparações)")
    a("")
    pairs = pt["pairs"]
    triples = pt["triples"]
    a(f"- **Duplas testadas:** {_fmt_num(pairs['total_combinacoes_testadas'])} | esperado/dupla = {_fmt_num(pairs['esperado_por_combinacao'], 2)} | p < 0,05 bruto: **{pairs['significativas_p_bruto_05']}** (esperado por acaso: {pairs['esperado_falsos_positivos_bruto_05']}) | **FDR-BH (q < 0,05): {pairs['significativas_fdr_bh_05']}** | **Bonferroni: {pairs['significativas_bonferroni_05']}**")
    a(f"- **Trincas testadas:** {_fmt_num(triples['total_combinacoes_testadas'])} | esperado/trinca = {_fmt_num(triples['esperado_por_combinacao'], 2)} | p < 0,05 bruto: **{triples['significativas_p_bruto_05']}** (esperado por acaso: {triples['esperado_falsos_positivos_bruto_05']}) | **FDR-BH (q < 0,05): {triples['significativas_fdr_bh_05']}** | **Bonferroni: {triples['significativas_bonferroni_05']}**")
    a("")
    a("**Top 10 duplas mais frequentes:**")
    a("")
    a("| Dupla | Obs. | Esp. | p bruto | q FDR-BH | Sig. FDR? |")
    a("|:---|---:|---:|---:|---:|:---:|")
    for r in pairs["top"][:10]:
        d_str = f"{r['combinacao'][0]:02d}-{r['combinacao'][1]:02d}"
        a(f"| {d_str} | {r['observado']} | {_fmt_num(r['esperado'], 2)} | {_fmt_num(r['p_valor_bruto'], 4)} | {_fmt_num(r['q_valor_fdr_bh'], 4)} | {'Sim' if r['significativo_fdr_05'] else 'Não'} |")
    a("")
    a("**Top 10 trincas mais frequentes:**")
    a("")
    a("| Trinca | Obs. | Esp. | p bruto | q FDR-BH | Sig. FDR? |")
    a("|:---|---:|---:|---:|---:|:---:|")
    for r in triples["top"][:10]:
        t_str = "-".join(f"{x:02d}" for x in r["combinacao"])
        a(f"| {t_str} | {r['observado']} | {_fmt_num(r['esperado'], 2)} | {_fmt_num(r['p_valor_bruto'], 4)} | {_fmt_num(r['q_valor_fdr_bh'], 4)} | {'Sim' if r['significativo_fdr_05'] else 'Não'} |")
    a("")

    # 9. Repetições
    a("## 9. Repetições entre Concursos Consecutivos e Similares")
    a("")
    a(f"- **Média de dezenas repetidas entre concursos consecutivos:** observado = {_fmt_num(rep['mean_overlap_consecutive'], 4)} | teórico = 0,6000")
    a(f"- **Combinações idênticas (6/6) na história:** {len(rep['combinacoes_identicas_na_historia'])}")
    a(f"- **Pares de concursos com 5 dezenas em comum:** {rep['pares_de_concursos_com_5_dezenas_em_comum']}")
    a("")
    a("| Repetidas | Obs. | % Obs. | % Teórico | Esp. |")
    a("|---:|---:|---:|---:|---:|")
    for r in rep["distribution"]:
        a(f"| {r['repetidas']} | {r['observado']} | {_fmt_num(r['percentual_observado'], 2)}% | {_fmt_num(r['probabilidade_teorica_pct'], 3)}% | {_fmt_num(r['esperado'], 2)} |")
    a("")

    # 10. Posições e independência
    a("## 10. Posições Ordenadas e Independência Temporal")
    a("")
    a("| Posição | Média Obs. | Média Teórica | Mediana | DP | Mín | Máx |")
    a("|---:|---:|---:|---:|---:|---:|---:|")
    for r in pos["positions"]:
        a(f"| d{r['posicao']} | {_fmt_num(r['media_observada'], 2)} | {_fmt_num(r['media_teorica'], 2)} | {_fmt_num(r['mediana'], 1)} | {_fmt_num(r['desvio_padrao'], 2)} | {r['min']:02d} | {r['max']:02d} |")
    a("")
    a(f"- **Autocorrelação soma (lag 1):** r = {_fmt_num(indep['autocorrelacao_soma_lag1'], 4)} (p = {_fmt_num(indep['p_valor_soma_lag1'], 4)})")
    a(f"- **Autocorrelação pares (lag 1):** r = {_fmt_num(indep['autocorrelacao_pares_lag1'], 4)} (p = {_fmt_num(indep['p_valor_pares_lag1'], 4)})")
    rt = indep["runs_test_soma_vs_183"]
    a(f"- **Runs test (soma > 183):** {rt['runs_observados']} runs obs. vs {_fmt_num(rt['runs_esperados'], 1)} esp., z = {_fmt_num(rt['z_score'], 2)}, p = {_fmt_num(rt['p_value'], 4)}")
    a("")

    # 11. Períodos históricos
    a("## 11. Comparação por Períodos (Blocos de 500 Concursos)")
    a("")
    a("| Período | Concursos | N | Soma Média | Pares Médio | χ² Uniform. | p-valor |")
    a("|:---|:---|---:|---:|---:|---:|---:|")
    for p in periods:
        a(f"| {p['inicio_data'][:4]}–{p['fim_data'][:4]} | #{p['inicio_concurso']}–#{p['fim_concurso']} | {p['n_concursos']} | {_fmt_num(p['soma_media'], 2)} | {_fmt_num(p['pares_medio'], 3)} | {_fmt_num(p['chi2_ajustado_uniformidade'], 2)} | {_fmt_num(p['p_valor_uniformidade'], 4)} |")
    a("")

    # 12. Mega da Virada
    a("## 12. Módulo Exclusivo — Mega da Virada")
    a("")
    a(f"> **Aviso de amostra:** {vir['small_sample_warning']}")
    a("")
    a("### Todas as edições identificadas")
    a("")
    a("| Edição | Concurso | Data | Dezenas | Soma | P/I | Ganhadores Sena |")
    a("|---:|---:|:---|:---|---:|:---:|---:|")
    for ed in vir["editions"]:
        dz = " - ".join(f"{x:02d}" for x in ed["dezenas"])
        a(f"| {ed['ano']} | #{ed['concurso']} | {ed['data']} | {dz} | {ed['soma']} | {ed['pares']}/{ed['impares']} | {ed['ganhadores_sena']} |")
    a("")
    top_v = ", ".join(f"**{x['dezena']:02d}** ({x['frequencia']}x)" for x in vir["most_frequent_balls"][:10])
    never_v = ", ".join(f"{x:02d}" for x in vir["never_drawn_balls"])
    a(f"- **Dezenas mais frequentes (esp. = {_fmt_num(vir['expected_frequency_per_ball'], 2)}x):** {top_v}")
    a(f"- **Dezenas nunca sorteadas ({len(vir['never_drawn_balls'])} vs ~{_fmt_num(vir['expected_never_drawn_theoretical'], 1)} esperadas por acaso):** {never_v}")
    vu = vir["uniformity_test"]
    a(f"- **Uniformidade (χ² ajustado):** {_fmt_num(vu['adjusted_chi2'], 2)} (p = {_fmt_num(vu['p_value'], 4)})")
    cmp = vir["comparison_vs_regular"]
    a("")
    a("### Comparação: Mega da Virada vs Regular")
    a("")
    a(f"- **Soma média:** Virada = {_fmt_num(cmp['soma_media_virada'], 2)} vs Regular = {_fmt_num(cmp['soma_media_regular'], 2)} (Mann-Whitney p = {_fmt_num(cmp['soma_mannwhitney_p'], 4)})")
    a(f"- **Média de pares:** Virada = {_fmt_num(cmp['pares_medio_virada'], 3)} vs Regular = {_fmt_num(cmp['pares_medio_regular'], 3)} (Mann-Whitney p = {_fmt_num(cmp['pares_mannwhitney_p'], 4)})")
    a(f"- **Diferença por dezena (Fisher exato, 60 testes):** p < 0,05 bruto = {cmp['dezenas_com_diferenca_fisher_bruto_05']} | **FDR-BH = {cmp['dezenas_com_diferenca_fisher_fdr_05']}** (menor q = {_fmt_num(cmp['menor_q_valor_fdr_dezenas'], 4)})")
    a("")
    return "\n".join(lines)


def export_csvs(stats: dict[str, Any], reports_dir: Path = REPORTS_DIR) -> None:
    reports_dir.mkdir(parents=True, exist_ok=True)
    # Frequências das dezenas
    freq_path = reports_dir / "frequencias_dezenas.csv"
    rows = stats["frequencies"]["all_balls"]
    if rows:
        with freq_path.open("w", newline="", encoding="utf-8-sig") as fp:
            writer = csv.DictWriter(fp, fieldnames=list(rows[0].keys()), delimiter=";")
            writer.writeheader()
            writer.writerows(rows)

    # Mega da Virada
    vir_path = reports_dir / "mega_da_virada.csv"
    editions = stats["mega_da_virada"]["editions"]
    if editions:
        flat = [
            {
                "ano": e["ano"],
                "concurso": e["concurso"],
                "data": e["data"],
                "d1": e["dezenas"][0],
                "d2": e["dezenas"][1],
                "d3": e["dezenas"][2],
                "d4": e["dezenas"][3],
                "d5": e["dezenas"][4],
                "d6": e["dezenas"][5],
                "soma": e["soma"],
                "pares": e["pares"],
                "impares": e["impares"],
                "ganhadores_sena": e["ganhadores_sena"],
                "valor_arrecadado": e["valor_arrecadado"],
            }
            for e in editions
        ]
        with vir_path.open("w", newline="", encoding="utf-8-sig") as fp:
            writer = csv.DictWriter(fp, fieldnames=list(flat[0].keys()), delimiter=";")
            writer.writeheader()
            writer.writerows(flat)


def run_pipeline(sync_remote: bool = True, db_path: Path = DB_PATH, reports_dir: Path = REPORTS_DIR) -> dict[str, Any]:
    init_db(db_path)
    sync_result: dict[str, Any] | None = None
    if sync_remote:
        def _progress(done: int, total: int, errs: int) -> None:
            print(f"[SYNC] {done}/{total} concursos baixados | erros={errs}", flush=True)

        sync_result = asyncio.run(sync_all_contests(db_path=db_path, progress_cb=_progress))
        print(f"[SYNC] Concluído: {sync_result}", flush=True)

    with get_connection(db_path) as conn:
        validation = validate_database(conn, apply_virada_classification=True)
        save_validation_log(conn, validation)
        all_contests = fetch_all_contests(conn)

    stats = run_full_statistical_analysis(all_contests)

    reports_dir.mkdir(parents=True, exist_ok=True)
    md = render_markdown_report(validation, stats)
    (reports_dir / "primeiro_relatorio_estatistico.md").write_text(md, encoding="utf-8")
    (reports_dir / "relatorio_estatistico.json").write_text(
        json.dumps({"validation": validation, "statistics": stats}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    export_csvs(stats, reports_dir)

    return {"sync": sync_result, "validation": validation, "metadata": stats["metadata"]}


if __name__ == "__main__":
    result = run_pipeline(sync_remote=True)
    print(json.dumps(result["metadata"], ensure_ascii=False, indent=2))
    print(f"Base válida: {result['validation']['is_valid']}")
    print(f"Concursos ausentes: {len(result['validation']['missing_contests'])}")
    print(f"Anomalias: {len(result['validation']['anomalies'])}")
    print(f"Edições Mega da Virada: {result['validation']['virada_summary']['count']}")
