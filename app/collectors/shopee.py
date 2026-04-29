# =============================================================================
# collectors/shopee.py — Coletor da Shopee (Fase 3 — placeholder)
#
# ⚠️  ATENÇÃO: A Shopee não possui API pública oficial.
# A integração exigirá scraping via Playwright (browser headless),
# com risco moderado de bloqueio por IP.
#
# Estratégias para Fase 3:
#   - Playwright com rotação de User-Agent
#   - Proxy residencial (ex: Bright Data, Oxylabs)
#   - Delay aleatório entre requisições (3–8 segundos)
#   - Respeitar robots.txt e termos de uso
#
# Este arquivo é um placeholder para estruturar a integração futura.
# =============================================================================

from app.collectors.base import BaseCollector


class ShopeeCollector(BaseCollector):
    def __init__(self, interval: int = 1800):
        super().__init__(interval=interval, name="Shopee")

    async def fetch(self) -> list[dict]:
        """
        TODO (Fase 3): Implementar scraping via Playwright.

        Exemplo de estrutura esperada:
        return [
            {
                "title":          "Nome do produto",
                "url":            "https://shopee.com.br/produto",
                "image_url":      "https://...",
                "original_price": 199.90,
                "sale_price":     99.90,
                "discount_pct":   50.0,
                "category":       "eletronicos",
                "source_name":    "shopee",
            }
        ]
        """
        print("[Shopee] Coletor ainda não implementado (Fase 3).")
        return []
