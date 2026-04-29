# =============================================================================
# engine/rule_engine.py — Motor de avaliação de regras
#
# Como funciona:
#   1. Cada cliente tem regras salvas em JSON no banco
#   2. O motor lê esse JSON e avalia cada regra contra a promoção
#   3. Com logic="AND": todas as regras precisam passar
#   4. Com logic="OR":  basta uma regra passar
#
# Para adicionar um novo operador: adicione uma entrada em OPERATORS.
# Não é necessário alterar nenhum outro arquivo.
# =============================================================================

import json
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class PromotionData:
    """
    Representação de uma promoção para avaliação de regras.
    Campos disponíveis para uso nas regras dos clientes.
    """
    title:          str
    url:            str
    sale_price:     float
    original_price: float        = 0.0
    discount_pct:   float        = 0.0
    category:       str          = "geral"
    image_url:      str          = ""
    source_name:    str          = ""
    expires_at:     Optional[Any] = None


# Operadores disponíveis para as regras.
# Cada operador recebe (valor_da_promoção, valor_da_regra) e retorna bool.
OPERATORS: dict = {
    # Numéricos
    ">=":           lambda a, b: float(a) >= float(b),
    "<=":           lambda a, b: float(a) <= float(b),
    ">":            lambda a, b: float(a) > float(b),
    "<":            lambda a, b: float(a) < float(b),
    "==":           lambda a, b: str(a).lower() == str(b).lower(),
    "!=":           lambda a, b: str(a).lower() != str(b).lower(),

    # Listas — valor_da_regra deve ser uma lista
    "in":           lambda a, b: str(a).lower() in [str(x).lower() for x in b],
    "not_in":       lambda a, b: str(a).lower() not in [str(x).lower() for x in b],

    # Strings — busca por palavras-chave no título/categoria
    "contains_any": lambda a, b: any(k.lower() in str(a).lower() for k in b),
    "contains_all": lambda a, b: all(k.lower() in str(a).lower() for k in b),
    "not_contains": lambda a, b: not any(k.lower() in str(a).lower() for k in b),
}


def evaluate_rule(promo: PromotionData, rule: dict) -> bool:
    """
    Avalia uma regra individual.

    Estrutura da regra:
    {
        "field":    "discount_pct",   ← campo do PromotionData
        "operator": ">=",             ← operador do dicionário OPERATORS
        "value":    30                ← valor de comparação
    }
    """
    field_name = rule.get("field")
    operator   = rule.get("operator")
    value      = rule.get("value")

    # Obtém o valor do campo na promoção
    promo_value = getattr(promo, field_name, None)
    if promo_value is None:
        return False

    # Busca a função do operador
    fn = OPERATORS.get(operator)
    if fn is None:
        raise ValueError(f"Operador desconhecido: '{operator}'. Disponíveis: {list(OPERATORS.keys())}")

    try:
        return fn(promo_value, value)
    except (ValueError, TypeError) as e:
        print(f"[RuleEngine] Erro ao avaliar regra {rule}: {e}")
        return False


def evaluate_ruleset(promo: PromotionData, rules_json: str, logic: str = "AND") -> bool:
    """
    Avalia o conjunto completo de regras de um cliente.

    Args:
        promo:      objeto PromotionData com os dados da promoção
        rules_json: string JSON com lista de regras
        logic:      "AND" (todas passam) ou "OR" (pelo menos uma passa)

    Returns:
        True se a promoção deve ser publicada para este cliente
    """
    try:
        rules = json.loads(rules_json)
    except json.JSONDecodeError as e:
        print(f"[RuleEngine] rules_json inválido: {e}")
        return False

    if not rules:
        # Sem regras configuradas → publica tudo
        return True

    results = [evaluate_rule(promo, r) for r in rules]

    if logic == "AND":
        return all(results)
    elif logic == "OR":
        return any(results)

    return False
