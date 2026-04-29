# =============================================================================
# workers/collector_worker.py — Worker que executa os coletores em paralelo
#
# Cada coletor roda em sua própria corrotina assíncrona.
# Se um coletor falhar, os outros continuam rodando normalmente.
#
# Para adicionar uma nova fonte:
#   1. Crie o coletor em collectors/
#   2. Importe e adicione à lista `collectors` abaixo
# =============================================================================

import asyncio
from app.db.session import init_db
from app.collectors.pelando import PelandoCollector
from app.collectors.amazon import AmazonCollector
from app.collectors.mercadolivre import MercadoLivreCollector
from app.collectors.shopee import ShopeeCollector  # placeholder Fase 3


async def run():
    init_db()
    print("[CollectorWorker] Iniciando coletores...")

    collectors = [
        # MVP
        PelandoCollector(interval=600),       # a cada 10 minutos
        AmazonCollector(interval=1800),       # a cada 30 minutos

        # Fase 2
        MercadoLivreCollector(interval=900),  # a cada 15 minutos

        # Fase 3 — descomente quando implementado
        # ShopeeCollector(interval=1800),
    ]

    # Roda todos os coletores simultaneamente
    await asyncio.gather(*[c.run() for c in collectors])


if __name__ == "__main__":
    asyncio.run(run())
