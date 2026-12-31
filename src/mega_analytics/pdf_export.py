"""Gerador de relatório estatístico em PDF (ReportLab) a partir dos dados reais auditados."""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _fmt(val: float | int | None, dec: int = 2) -> str:
    if val is None:
        return "-"
    if isinstance(val, int):
        return f"{val:,}".replace(",", ".")
    return f"{val:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def build_pdf_report(validation: dict[str, Any], stats: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title="Mega Analytics — Relatório Estatístico",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MegaTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#064E3B"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "MegaH2",
        parent=styles["Heading2"],
        fontSize=12.5,
        textColor=colors.HexColor("#047857"),
        spaceBefore=12,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "MegaBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=12.5,
        textColor=colors.HexColor("#1F2937"),
    )
    note_style = ParagraphStyle(
        "MegaNote",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#374151"),
        backColor=colors.HexColor("#ECFDF5"),
        borderPadding=6,
    )

    def _styled_table(data: list[list[Any]], col_widths=None) -> Table:
        tbl = Table(data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#064E3B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 8),
                    ("FONTSIZE", (0, 1), (-1, -1), 7.5),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F4F6")]),
                    ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#D1D5DB")),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ]
            )
        )
        return tbl

    meta = stats["metadata"]
    freq = stats["frequencies"]
    unif = freq["uniformity_test"]
    parity = stats["parity"]
    sums = stats["sums"]
    pt = stats["pairs_and_triples"]
    rep = stats["repetitions"]
    vir = stats["mega_da_virada"]

    story: list[Any] = []
    story.append(Paragraph("Mega Analytics — Relatório Estatístico Auditado", title_style))
    story.append(
        Paragraph(
            f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} | Fonte oficial: API das Loterias Caixa | "
            f"Concursos: #{meta['primeiro_concurso']} ({meta['primeira_data']}) até "
            f"#{meta['ultimo_concurso']} ({meta['ultima_data']})",
            body_style,
        )
    )
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            "<b>Nota Metodológica:</b> Padrões históricos descrevem apenas o passado e NÃO alteram probabilidades futuras. "
            "Em um sorteio justo sem reposição, cada combinação de 6 dezenas distintas possui exatamente a mesma chance: "
            "<b>1 em 50.063.860</b>.",
            note_style,
        )
    )

    # 1. Resumo de Integridade
    story.append(Paragraph("1. Integridade da Base e Visão Geral", h2_style))
    story.append(
        _styled_table(
            [
                ["Total Concursos", "Regulares", "Mega da Virada", "Ausentes", "Anomalias", "Status"],
                [
                    _fmt(meta["total_concursos"]),
                    _fmt(meta["total_regulares"]),
                    str(meta["total_mega_da_virada"]),
                    str(len(validation["missing_contests"])),
                    str(len(validation["anomalies"])),
                    "APROVADO" if validation["is_valid"] else "ALERTA",
                ],
            ]
        )
    )

    # 2. Frequências
    story.append(Paragraph("2. Frequência das Dezenas (Top 10 e Bottom 10)", h2_style))
    story.append(
        Paragraph(
            f"Esperado por dezena: {_fmt(unif['expected_per_ball'])} aparições (10,00%). "
            f"Teste qui-quadrado ajustado (sem reposição, fator 59/54): "
            f"χ² = {_fmt(unif['adjusted_chi2'])}, df = {unif['df']}, p = {_fmt(unif['p_value'], 4)}.",
            body_style,
        )
    )
    story.append(Spacer(1, 4))
    top_rows = [["Dezena", "Freq.", "%", "Desvio", "Z", "Últ. 50", "Últ. 100", "Últ. 500"]]
    for r in freq["top_10"]:
        top_rows.append(
            [
                f"{r['dezena']:02d}",
                str(r["frequencia"]),
                f"{_fmt(r['percentual_concursos'])}%",
                f"{'+' if r['desvio'] >= 0 else ''}{_fmt(r['desvio'])}",
                _fmt(r["z_score"]),
                str(r.get("ultimos_50", "-")),
                str(r.get("ultimos_100", "-")),
                str(r.get("ultimos_500", "-")),
            ]
        )
    story.append(_styled_table(top_rows))
    story.append(Spacer(1, 6))
    bot_rows = [["Dezena (Menores)", "Freq.", "%", "Desvio", "Z", "Últ. 50", "Últ. 100", "Últ. 500"]]
    for r in freq["bottom_10"]:
        bot_rows.append(
            [
                f"{r['dezena']:02d}",
                str(r["frequencia"]),
                f"{_fmt(r['percentual_concursos'])}%",
                _fmt(r["desvio"]),
                _fmt(r["z_score"]),
                str(r.get("ultimos_50", "-")),
                str(r.get("ultimos_100", "-")),
                str(r.get("ultimos_500", "-")),
            ]
        )
    story.append(_styled_table(bot_rows))

    # 3. Paridade & Soma
    story.append(Paragraph("3. Pares/Ímpares e Soma das Dezenas", h2_style))
    par_rows = [["Pares", "Ímpares", "Observado", "% Obs.", "% Teórico Exato", "Esperado", "Desvio"]]
    for r in parity["distribution"]:
        par_rows.append(
            [
                str(r["pares"]),
                str(r["impares"]),
                str(r["observado"]),
                f"{_fmt(r['percentual_observado'])}%",
                f"{_fmt(r['probabilidade_teorica_pct'])}%",
                _fmt(r["esperado"]),
                f"{'+' if r['desvio'] >= 0 else ''}{_fmt(r['desvio'])}",
            ]
        )
    story.append(_styled_table(par_rows))
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            f"<b>Soma:</b> mín {sums['min']}, Q1 {_fmt(sums['q1'], 1)}, mediana {_fmt(sums['median'], 1)}, "
            f"média {_fmt(sums['mean'])} (teórica {_fmt(sums['theoretical_mean'])}), "
            f"Q3 {_fmt(sums['q3'], 1)}, máx {sums['max']}, DP {_fmt(sums['std'])} (teórico {_fmt(sums['theoretical_std'])}). "
            f"<b>Repetições consecutivas:</b> média {_fmt(rep['mean_overlap_consecutive'], 4)} (teórica 0,6000); "
            f"combinações idênticas 6/6: {len(rep['combinacoes_identicas_na_historia'])}.",
            body_style,
        )
    )

    # 4. Duplas & Trincas (FDR)
    story.append(Paragraph("4. Duplas e Trincas (Correção Múltipla FDR-BH / Bonferroni)", h2_style))
    pairs = pt["pairs"]
    triples = pt["triples"]
    story.append(
        _styled_table(
            [
                ["Categoria", "Testadas", "Esperado", "p < 0,05 bruto", "Esp. Falsos Pos.", "FDR-BH (q<0,05)", "Bonferroni"],
                [
                    "Duplas",
                    _fmt(pairs["total_combinacoes_testadas"]),
                    _fmt(pairs["esperado_por_combinacao"]),
                    str(pairs["significativas_p_bruto_05"]),
                    _fmt(pairs["esperado_falsos_positivos_bruto_05"], 1),
                    str(pairs["significativas_fdr_bh_05"]),
                    str(pairs["significativas_bonferroni_05"]),
                ],
                [
                    "Trincas",
                    _fmt(triples["total_combinacoes_testadas"]),
                    _fmt(triples["esperado_por_combinacao"]),
                    str(triples["significativas_p_bruto_05"]),
                    _fmt(triples["esperado_falsos_positivos_bruto_05"], 1),
                    str(triples["significativas_fdr_bh_05"]),
                    str(triples["significativas_bonferroni_05"]),
                ],
            ]
        )
    )

    # 5. Mega da Virada
    story.append(Paragraph("5. Módulo Exclusivo — Mega da Virada (2009–2025)", h2_style))
    story.append(Paragraph(f"<i>{vir['small_sample_warning']}</i>", body_style))
    story.append(Spacer(1, 4))
    vir_rows = [["Edição", "Concurso", "Data", "Dezenas", "Soma", "P/I", "Ganhadores"]]
    for e in vir["editions"]:
        dz = " - ".join(f"{x:02d}" for x in e["dezenas"])
        vir_rows.append(
            [str(e["ano"]), f"#{e['concurso']}", e["data"], dz, str(e["soma"]), f"{e['pares']}/{e['impares']}", str(e["ganhadores_sena"])]
        )
    story.append(_styled_table(vir_rows))
    cmp = vir["comparison_vs_regular"]
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            f"<b>Virada vs Regular:</b> Soma média {_fmt(cmp['soma_media_virada'])} vs {_fmt(cmp['soma_media_regular'])} "
            f"(Mann-Whitney p = {_fmt(cmp['soma_mannwhitney_p'], 4)}) | "
            f"Pares médios {_fmt(cmp['pares_medio_virada'], 3)} vs {_fmt(cmp['pares_medio_regular'], 3)} "
            f"(p = {_fmt(cmp['pares_mannwhitney_p'], 4)}) | "
            f"Diferenças por dezena (Fisher FDR-BH): {cmp['dezenas_com_diferenca_fisher_fdr_05']}.",
            body_style,
        )
    )

    doc.build(story)
    return buf.getvalue()
