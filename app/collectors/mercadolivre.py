# =============================================================================
# collectors/mercadolivre.py — Coletor do Mercado Livre via API oficial (Fase 2)
#
# Pré-requisitos:
#   1. Criar app em: https://developers.mercadolivre.com.br
#   2. Obter CLIENT_ID e CLIENT_SECRET
#   3. Adicionar ao .env: ML_CLIENT_ID, ML_CLIENT_SECRET
#
# A API do ML é pública para buscas — não exige OAuth para leitura.
# Para links de afiliado, cadastre-se no programa:
#   https://www.mercadolivre.com.br/afiliados
# =============================================================================

import httpx
from app.collectors.base import BaseCollector

ML_SEARCH_URL = "https://api.mercadolibre.com/sites/MLB/search"


class MercadoLivreCollector(BaseCollector):
    def __init__(self, interval: int = 900, keywords: list[str] | None = None):
        super().__init__(interval=interval, name="MercadoLivre")

        self.keywords = keywords or [
            "smartphone",
            "notebook",
            "headphone",
            "smart tv",
        ]

        # Desconto mínimo para enfileirar (filtragem inicial antes das regras)
        self.min_discount_pct = 15.0

    async def _search(self, keyword: str) -> list[dict]:
        params = {
            "q":       keyword,
            "sort":    "relevance",
            "limit":   20,
            # Filtra apenas itens com desconto original
            "has_discount": "true",
        }

        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(ML_SEARCH_URL, params=params)
            resp.raise_for_status()

        data   = resp.json()
        items  = data.get("results", [])
        promos = []

        for item in items:
            try:
                original = item.get("original_price")
                price    = item.get("price", 0)

                if not original or original <= price:
                    continue

                discount_pct = round((1 - price / original) * 100, 1)

                if discount_pct < self.min_discount_pct:
                    continue

                # Imagem
                image_url = item.get("thumbnail", "").replace("I.jpg", "O.jpg")

                promos.append({
                    "title":          item.get("title", ""),
                    "url":            item.get("permalink", ""),
                    "image_url":      image_url,
                    "original_price": original,
                    "sale_price":     price,
                    "discount_pct":   discount_pct,
                    "category":       item.get("category_id", "geral"),
                    "source_name":    "mercadolivre",
                })
            except (KeyError, TypeError, ZeroDivisionError):
                continue

        return promos

    async def fetch(self) -> list[dict]:
        import asyncio
        all_promos = []

        for keyword in self.keywords:
            promos = await self._search(keyword)
            all_promos.extend(promos)
            await asyncio.sleep(0.5)  # respeita rate limit

        return all_promos
