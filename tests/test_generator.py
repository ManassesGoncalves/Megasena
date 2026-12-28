"""Testes do gerador de combinações e comparador histórico."""

import math

import pytest

from mega_analytics.generator import GeneratorRequest, describe_combination, generate_games


def test_random_mode_distinct_and_reproducible():
    req = GeneratorRequest(mode="random", quantity=10, seed=99)
    r1 = generate_games(req)
    r2 = generate_games(req)

    assert r1["generated_quantity"] == 10
    assert [g["dezenas"] for g in r1["games"]] == [g["dezenas"] for g in r2["games"]]
    assert len({tuple(g["dezenas"]) for g in r1["games"]}) == 10
    assert math.isclose(r1["coverage"]["prob_sena_exata"], 10 / 50_063_860, rel_tol=1e-15)
    assert "NÃO aumentam" in r1["warning"]


def test_exploratory_mode_respects_all_filters():
    req = GeneratorRequest(
        mode="exploratory",
        quantity=15,
        seed=7,
        allowed_evens=[3],
        sum_min=160,
        sum_max=200,
        max_consecutive_pairs=0,
        max_per_decade=2,
        include_numbers=[10],
        exclude_numbers=[1, 2, 3, 60],
    )
    res = generate_games(req)
    assert res["generated_quantity"] == 15
    for g in res["games"]:
        dz = g["dezenas"]
        assert 10 in dz
        assert all(x not in dz for x in (1, 2, 3, 60))
        assert g["pares"] == 3
        assert 160 <= g["soma"] <= 200
        assert g["pares_consecutivos"] == 0
        assert max(g["distribuicao_faixas"].values()) <= 2


def test_generator_rejects_conflicting_constraints():
    with pytest.raises(ValueError):
        generate_games(GeneratorRequest(include_numbers=[5], exclude_numbers=[5]))
    with pytest.raises(ValueError):
        generate_games(GeneratorRequest(sum_min=250, sum_max=150))


def test_describe_combination_checks_history():
    fake_contests = [
        {"numero": 1, "data_apuracao": "1996-03-11", "d1": 4, "d2": 5, "d3": 30, "d4": 33, "d5": 41, "d6": 52, "is_mega_da_virada": 0, "virada_year": None},
        {"numero": 1140, "data_apuracao": "2009-12-31", "d1": 10, "d2": 27, "d3": 40, "d4": 46, "d5": 49, "d6": 58, "is_mega_da_virada": 1, "virada_year": 2009},
    ]
    res = describe_combination([4, 5, 30, 33, 41, 52], all_contests=fake_contests)
    assert res["historico"]["ja_saiu_sena"] is True
    assert res["historico"]["contagem_acertos"]["6"] == 1
    assert res["soma"] == 165
    assert res["pares"] == 3
