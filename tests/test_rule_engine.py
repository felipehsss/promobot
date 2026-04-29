# =============================================================================
# tests/test_rule_engine.py — Testes do motor de regras
#
# Execute com: pytest tests/test_rule_engine.py -v
# =============================================================================

import json
import pytest
from app.engine.rule_engine import PromotionData, evaluate_rule, evaluate_ruleset


# --- Fixtures ---

@pytest.fixture
def promo_eletronico():
    return PromotionData(
        title="Samsung Galaxy S24 256GB",
        url="https://amzn.to/abc123",
        sale_price=2199.00,
        original_price=3499.00,
        discount_pct=37.1,
        category="eletronicos",
    )

@pytest.fixture
def promo_moda():
    return PromotionData(
        title="Tênis Nike Air Max Branco",
        url="https://loja.com/tenis",
        sale_price=299.90,
        original_price=599.90,
        discount_pct=50.0,
        category="moda",
    )


# --- Testes de operadores individuais ---

def test_desconto_minimo_passa(promo_eletronico):
    rule = {"field": "discount_pct", "operator": ">=", "value": 30}
    assert evaluate_rule(promo_eletronico, rule) is True

def test_desconto_minimo_falha(promo_eletronico):
    rule = {"field": "discount_pct", "operator": ">=", "value": 50}
    assert evaluate_rule(promo_eletronico, rule) is False

def test_preco_maximo_passa(promo_eletronico):
    rule = {"field": "sale_price", "operator": "<=", "value": 2500}
    assert evaluate_rule(promo_eletronico, rule) is True

def test_preco_maximo_falha(promo_eletronico):
    rule = {"field": "sale_price", "operator": "<=", "value": 1000}
    assert evaluate_rule(promo_eletronico, rule) is False

def test_categoria_in_passa(promo_eletronico):
    rule = {"field": "category", "operator": "in", "value": ["eletronicos", "games"]}
    assert evaluate_rule(promo_eletronico, rule) is True

def test_categoria_in_falha(promo_eletronico):
    rule = {"field": "category", "operator": "in", "value": ["moda", "games"]}
    assert evaluate_rule(promo_eletronico, rule) is False

def test_keyword_contains_any_passa(promo_eletronico):
    rule = {"field": "title", "operator": "contains_any", "value": ["Samsung", "Apple"]}
    assert evaluate_rule(promo_eletronico, rule) is True

def test_keyword_contains_any_falha(promo_eletronico):
    rule = {"field": "title", "operator": "contains_any", "value": ["Apple", "Sony"]}
    assert evaluate_rule(promo_eletronico, rule) is False

def test_not_contains(promo_eletronico):
    rule = {"field": "title", "operator": "not_contains", "value": ["Xiaomi"]}
    assert evaluate_rule(promo_eletronico, rule) is True

def test_operador_desconhecido_lanca_excecao(promo_eletronico):
    rule = {"field": "discount_pct", "operator": "INEXISTENTE", "value": 30}
    with pytest.raises(ValueError):
        evaluate_rule(promo_eletronico, rule)


# --- Testes de ruleset AND/OR ---

def test_ruleset_and_todas_passam(promo_eletronico):
    rules = json.dumps([
        {"field": "discount_pct", "operator": ">=", "value": 30},
        {"field": "sale_price",   "operator": "<=", "value": 2500},
        {"field": "category",     "operator": "in", "value": ["eletronicos"]},
    ])
    assert evaluate_ruleset(promo_eletronico, rules, "AND") is True

def test_ruleset_and_uma_falha(promo_eletronico):
    rules = json.dumps([
        {"field": "discount_pct", "operator": ">=", "value": 30},
        {"field": "sale_price",   "operator": "<=", "value": 1000},  # falha
    ])
    assert evaluate_ruleset(promo_eletronico, rules, "AND") is False

def test_ruleset_or_uma_passa(promo_eletronico):
    rules = json.dumps([
        {"field": "sale_price",   "operator": "<=", "value": 100},   # falha
        {"field": "discount_pct", "operator": ">=", "value": 30},    # passa
    ])
    assert evaluate_ruleset(promo_eletronico, rules, "OR") is True

def test_ruleset_or_todas_falham(promo_eletronico):
    rules = json.dumps([
        {"field": "sale_price",   "operator": "<=", "value": 100},
        {"field": "discount_pct", "operator": ">=", "value": 80},
    ])
    assert evaluate_ruleset(promo_eletronico, rules, "OR") is False

def test_ruleset_vazio_publica_tudo(promo_eletronico):
    """Sem regras configuradas, a promoção sempre passa."""
    assert evaluate_ruleset(promo_eletronico, "[]", "AND") is True

def test_ruleset_json_invalido(promo_eletronico):
    """JSON inválido retorna False sem explodir."""
    assert evaluate_ruleset(promo_eletronico, "nao_e_json", "AND") is False

def test_categorias_diferentes(promo_eletronico, promo_moda):
    """Mesma regra de categoria filtra corretamente tipos diferentes."""
    rule_json = json.dumps([
        {"field": "category", "operator": "in", "value": ["eletronicos"]}
    ])
    assert evaluate_ruleset(promo_eletronico, rule_json) is True
    assert evaluate_ruleset(promo_moda,       rule_json) is False
