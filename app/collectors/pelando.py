# =============================================================================
# collectors/pelando.py — Coletor de promoções do Pelando via RSS
#
# O Pelando expõe um feed RSS público. É a fonte mais simples de integrar
# e serve como prova de conceito para o MVP.
#
# Limitação: o RSS do Pelando não estrutura preço/desconto diretamente.
# O campo sale_price virá como 0.0 — a promoção será publicada mas sem
# filtro de preço. Para filtrar, use regras por categoria ou palavras-chave.
# =============================================================================

import httpx
import feedparser
from app.collectors.base import BaseCollector

PELANDO_RSS_URL = "https://www.pelando.com.br/api/rss/deals"


class PelandoCollector(BaseCollector):
    def __init__(self, interval: int = 600):
        super().__init__(interval=interval, name="Pelando")

    async def fetch(self) -> list[dict]:
        headers = {
            # User-Agent realista para evitar bloqueio
            "User-Agent": "Mozilla/5.0 (compatible; PromoBot/1.0; +https://seusite.com.br)"
        }

        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(PELANDO_RSS_URL, headers=headers)
            resp.raise_for_status()

        feed   = feedparser.parse(resp.text)
        promos = []

        for entry in feed.entries:
            # Tenta extrair imagem do campo media_thumbnail
            image_url = None
            if hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
                image_url = entry.media_thumbnail[0].get("url")

            promos.append({
                "title":       entry.get("title", "").strip(),
                "url":         entry.get("link",  "").strip(),
                "image_url":   image_url,
                "sale_price":  0.0,   # RSS não estrutura preço
                "category":    "geral",
                "source_name": "pelando",
            })

        return promos
