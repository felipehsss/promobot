# =============================================================================
# engine/dedup.py — Controle de duplicatas via Redis
#
# Lógica:
#   Antes de processar uma promoção, verificamos se seu dedup_hash
#   já existe no Redis. Se sim, descartamos. Se não, marcamos como
#   "visto" com TTL de 24h e deixamos passar.
#
#   O hash é SHA-256 de (título normalizado + URL normalizado),
#   gerado pelo coletor antes de enfileirar.
# =============================================================================

import redis as redis_lib
from app.config import settings

rdb = redis_lib.from_url(settings.redis_url, decode_responses=True)

# Tempo que uma promoção fica marcada como "já processada" (segundos)
DEDUP_TTL = 86_400  # 24 horas


def is_duplicate(dedup_hash: str) -> bool:
    """Retorna True se esta promoção já foi processada nas últimas 24h."""
    return rdb.exists(f"dedup:{dedup_hash}") == 1


def mark_seen(dedup_hash: str):
    """Marca a promoção como processada. Expira automaticamente após DEDUP_TTL."""
    rdb.setex(f"dedup:{dedup_hash}", DEDUP_TTL, "1")
