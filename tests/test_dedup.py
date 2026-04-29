# =============================================================================
# tests/test_dedup.py — Testes do sistema de deduplicação
#
# Execute com: pytest tests/test_dedup.py -v
# Requer Redis rodando localmente (ou mockar)
# =============================================================================

import pytest
from unittest.mock import patch, MagicMock


@patch("app.engine.dedup.rdb")
def test_nova_promocao_nao_duplicada(mock_rdb):
    """Hash novo não deve ser marcado como duplicata."""
    mock_rdb.exists.return_value = 0
    from app.engine.dedup import is_duplicate
    assert is_duplicate("hash_novo_123") is False


@patch("app.engine.dedup.rdb")
def test_promocao_ja_vista_e_duplicata(mock_rdb):
    """Hash já registrado deve ser identificado como duplicata."""
    mock_rdb.exists.return_value = 1
    from app.engine.dedup import is_duplicate
    assert is_duplicate("hash_existente_456") is True


@patch("app.engine.dedup.rdb")
def test_mark_seen_chama_setex(mock_rdb):
    """mark_seen deve chamar setex com TTL correto."""
    from app.engine.dedup import mark_seen, DEDUP_TTL
    mark_seen("hash_abc")
    mock_rdb.setex.assert_called_once_with("dedup:hash_abc", DEDUP_TTL, "1")


@patch("app.engine.dedup.rdb")
def test_fluxo_completo_dedup(mock_rdb):
    """Simula o fluxo completo: primeira vez passa, segunda vez bloqueia."""
    from app.engine.dedup import is_duplicate, mark_seen

    # Primeira vez: não é duplicata
    mock_rdb.exists.return_value = 0
    assert is_duplicate("hash_xyz") is False

    # Marca como visto
    mark_seen("hash_xyz")

    # Segunda vez: é duplicata
    mock_rdb.exists.return_value = 1
    assert is_duplicate("hash_xyz") is True
