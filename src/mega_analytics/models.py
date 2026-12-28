"""Modelos Pydantic para validação estrita dos dados da Mega-Sena."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

from mega_analytics.config import BALL_MAX, BALL_MIN, DRAW_SIZE


class PrizeTier(BaseModel):
    faixa: int
    descricao_faixa: str
    numero_ganhadores: int = Field(ge=0)
    valor_premio: float = Field(ge=0.0)


class ContestRecord(BaseModel):
    """Registro validado de um concurso oficial da Mega-Sena."""

    numero: int = Field(ge=1)
    data_apuracao: date
    dezenas: list[int]  # Ordenadas crescentemente
    dezenas_ordem_sorteio: list[int]
    tipo_jogo: str = "MEGA_SENA"
    indicador_concurso_especial: int = 0
    acumulado: bool = False
    local_sorteio: str = ""
    municipio_uf_sorteio: str = ""
    numero_concurso_anterior: int | None = None
    numero_concurso_proximo: int | None = None
    numero_concurso_final_0_5: int | None = None
    valor_arrecadado: float = 0.0
    valor_acumulado_proximo: float = 0.0
    valor_estimado_proximo: float = 0.0
    valor_acumulado_especial: float = 0.0
    ganhadores_sena: int = 0
    premio_sena: float = 0.0
    ganhadores_quina: int = 0
    premio_quina: float = 0.0
    ganhadores_quadra: int = 0
    premio_quadra: float = 0.0
    is_mega_da_virada: bool = False
    virada_year: int | None = None
    virada_reason: str | None = None
    source: str = "caixa_api"
    raw_payload: dict[str, Any] = Field(default_factory=dict)
    fetched_at: datetime | None = None

    @field_validator("dezenas", "dezenas_ordem_sorteio")
    @classmethod
    def validate_balls(cls, v: list[int]) -> list[int]:
        if len(v) != DRAW_SIZE:
            raise ValueError(f"Esperadas exatamente {DRAW_SIZE} dezenas, recebidas {len(v)}.")
        if any(not (BALL_MIN <= n <= BALL_MAX) for n in v):
            raise ValueError(f"Todas as dezenas devem estar entre {BALL_MIN:02d} e {BALL_MAX:02d}.")
        if len(set(v)) != DRAW_SIZE:
            raise ValueError(f"As dezenas devem ser distintas: {v}.")
        return v

    @model_validator(mode="after")
    def validate_consistency(self) -> "ContestRecord":
        if sorted(self.dezenas_ordem_sorteio) != self.dezenas:
            raise ValueError(
                f"Concurso {self.numero}: listaDezenas {self.dezenas} diverge de "
                f"sorted(dezenasSorteadasOrdemSorteio) {sorted(self.dezenas_ordem_sorteio)}."
            )
        if self.dezenas != sorted(self.dezenas):
            raise ValueError(f"Concurso {self.numero}: campo dezenas deve estar ordenado.")
        return self

    @classmethod
    def from_caixa_json(
        cls,
        payload: dict[str, Any],
        fetched_at: datetime | None = None,
    ) -> "ContestRecord":
        numero = int(payload["numero"])
        raw_date = str(payload.get("dataApuracao") or "").strip()
        if not raw_date:
            raise ValueError(f"Concurso {numero}: dataApuracao ausente.")
        parsed_date = datetime.strptime(raw_date, "%d/%m/%Y").date()

        lista_dezenas = [int(x) for x in payload.get("listaDezenas") or []]
        ordem_sorteio = [int(x) for x in payload.get("dezenasSorteadasOrdemSorteio") or []]
        if not ordem_sorteio and lista_dezenas:
            # Caso raro de campo histórico ausente: preserva sinalizando na validação externa
            ordem_sorteio = list(lista_dezenas)

        tiers: dict[int, dict[str, Any]] = {}
        for item in payload.get("listaRateioPremio") or []:
            faixa = int(item.get("faixa", 0))
            if faixa in (1, 2, 3):
                tiers[faixa] = item

        def _tier_val(faixa: int, key: str, cast: type = float) -> Any:
            val = tiers.get(faixa, {}).get(key, 0)
            return cast(val or 0)

        return cls(
            numero=numero,
            data_apuracao=parsed_date,
            dezenas=lista_dezenas,
            dezenas_ordem_sorteio=ordem_sorteio,
            tipo_jogo=str(payload.get("tipoJogo") or ""),
            indicador_concurso_especial=int(payload.get("indicadorConcursoEspecial") or 0),
            acumulado=bool(payload.get("acumulado", False)),
            local_sorteio=str(payload.get("localSorteio") or "").strip(),
            municipio_uf_sorteio=str(payload.get("nomeMunicipioUFSorteio") or "").strip(),
            numero_concurso_anterior=(
                int(payload["numeroConcursoAnterior"])
                if payload.get("numeroConcursoAnterior") is not None
                else None
            ),
            numero_concurso_proximo=(
                int(payload["numeroConcursoProximo"])
                if payload.get("numeroConcursoProximo") is not None
                else None
            ),
            numero_concurso_final_0_5=(
                int(payload["numeroConcursoFinal_0_5"])
                if payload.get("numeroConcursoFinal_0_5") is not None
                else None
            ),
            valor_arrecadado=float(payload.get("valorArrecadado") or 0.0),
            valor_acumulado_proximo=float(payload.get("valorAcumuladoProximoConcurso") or 0.0),
            valor_estimado_proximo=float(payload.get("valorEstimadoProximoConcurso") or 0.0),
            valor_acumulado_especial=float(payload.get("valorAcumuladoConcursoEspecial") or 0.0),
            ganhadores_sena=_tier_val(1, "numeroDeGanhadores", int),
            premio_sena=_tier_val(1, "valorPremio", float),
            ganhadores_quina=_tier_val(2, "numeroDeGanhadores", int),
            premio_quina=_tier_val(2, "valorPremio", float),
            ganhadores_quadra=_tier_val(3, "numeroDeGanhadores", int),
            premio_quadra=_tier_val(3, "valorPremio", float),
            source="caixa_api",
            raw_payload=payload,
            fetched_at=fetched_at,
        )
