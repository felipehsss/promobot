# =============================================================================
# collectors/amazon.py — Coletor da Amazon via PA-API 5.0
#
# Pré-requisitos:
#   1. Cadastro aprovado no Programa de Associados Amazon Brasil
#      https://associados.amazon.com.br
#   2. Criar credenciais em: Conta > Ferramentas > PA-API
#   3. Preencher no .env: AMAZON_ACCESS_KEY, AMAZON_SECRET_KEY, AMAZON_PARTNER_TAG
#
# O link gerado já carrega sua tag de afiliado automaticamente.
# Cada clique de compra gera comissão para você.
#
# Rate limit da PA-API: 1 req/segundo por padrão.
# Limite de keywords por coleta: recomendado máximo 10.
# =============================================================================

import asyncio
import httpx
import json
import hmac
import hashlib
import datetime
from app.collectors.base import BaseCollector
from app.config import settings


class AmazonCollector(BaseCollector):
    def __init__(self, interval: int = 1800, keywords: list[str] | None = None):
        super().__init__(interval=interval, name="Amazon")

        # Keywords para buscar promoções. Personalize conforme seu nicho.
        self.keywords = keywords or [
            "smartphone oferta",
            "notebook promoção",
            "headphone desconto",
            "tv 4k oferta",
            "kindle",
            "echo dot",
        ]

        self.access_key  = settings.amazon_access_key
        self.secret_key  = settings.amazon_secret_key
        self.partner_tag = settings.amazon_partner_tag
        self.host        = "webservices.amazon.com.br"
        self.region      = "us-east-1"

    def _sign_request(self, payload: dict) -> dict:
        """
        Assina a requisição usando AWS Signature Version 4.
        Necessário para autenticar com a PA-API.
        """
        now = datetime.datetime.utcnow()
        date_str    = now.strftime("%Y%m%d")
        datetime_str = now.strftime("%Y%m%dT%H%M%SZ")

        body = json.dumps(payload).encode("utf-8")
        body_hash = hashlib.sha256(body).hexdigest()

        canonical_headers = (
            f"content-encoding:amz-1.0\n"
            f"content-type:application/json; charset=utf-8\n"
            f"host:{self.host}\n"
            f"x-amz-date:{datetime_str}\n"
            f"x-amz-target:com.amazon.paapi5.v1.ProductAdvertisingAPIv1.SearchItems\n"
        )
        signed_headers = "content-encoding;content-type;host;x-amz-date;x-amz-target"

        canonical_request = "\n".join([
            "POST",
            "/paapi5/searchitems",
            "",
            canonical_headers,
            signed_headers,
            body_hash,
        ])

        credential_scope = f"{date_str}/{self.region}/ProductAdvertisingAPI/aws4_request"
        string_to_sign = "\n".join([
            "AWS4-HMAC-SHA256",
            datetime_str,
            credential_scope,
            hashlib.sha256(canonical_request.encode()).hexdigest(),
        ])

        def _hmac(key, msg):
            return hmac.new(key, msg.encode(), hashlib.sha256).digest()

        signing_key = _hmac(
            _hmac(
                _hmac(
                    _hmac(f"AWS4{self.secret_key}".encode(), date_str),
                    self.region,
                ),
                "ProductAdvertisingAPI",
            ),
            "aws4_request",
        )

        signature = hmac.new(signing_key, string_to_sign.encode(), hashlib.sha256).hexdigest()

        auth_header = (
            f"AWS4-HMAC-SHA256 Credential={self.access_key}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )

        return {
            "Content-Encoding":  "amz-1.0",
            "Content-Type":      "application/json; charset=utf-8",
            "Host":              self.host,
            "X-Amz-Date":        datetime_str,
            "X-Amz-Target":      "com.amazon.paapi5.v1.ProductAdvertisingAPIv1.SearchItems",
            "Authorization":     auth_header,
        }

    async def _search(self, keyword: str) -> list[dict]:
        """Busca itens na Amazon para uma keyword específica."""
        payload = {
            "PartnerTag":    self.partner_tag,
            "PartnerType":   "Associates",
            "Keywords":      keyword,
            "SearchIndex":   "All",
            "ItemCount":     10,
            "Resources": [
                "ItemInfo.Title",
                "Offers.Listings.Price",
                "Offers.Listings.SavingBasis",
                "Images.Primary.Large",
                "DetailPageURL",
            ],
        }

        headers = self._sign_request(payload)
        url     = f"https://{self.host}/paapi5/searchitems"

        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(url, headers=headers, json=payload)

        if resp.status_code != 200:
            print(f"[Amazon] Erro {resp.status_code} para keyword '{keyword}'")
            return []

        data  = resp.json()
        items = data.get("SearchResult", {}).get("Items", [])
        promos = []

        for item in items:
            try:
                title = item["ItemInfo"]["Title"]["DisplayValue"]
                url   = item["DetailPageURL"]

                # Verifica se tem oferta
                listings = item.get("Offers", {}).get("Listings", [])
                if not listings:
                    continue

                listing  = listings[0]
                price    = float(listing["Price"]["Amount"])
                savings  = listing.get("SavingBasis")

                if not savings:
                    continue  # Sem desconto, ignora

                original_price = float(savings["Amount"])
                discount_pct   = round((1 - price / original_price) * 100, 1)

                # Imagem
                image_url = None
                if "Images" in item:
                    image_url = item["Images"]["Primary"]["Large"]["URL"]

                promos.append({
                    "title":          title,
                    "url":            url,
                    "image_url":      image_url,
                    "original_price": original_price,
                    "sale_price":     price,
                    "discount_pct":   discount_pct,
                    "category":       "amazon",
                    "source_name":    "amazon",
                })
            except (KeyError, TypeError):
                continue

        return promos

    async def fetch(self) -> list[dict]:
        all_promos = []

        for keyword in self.keywords:
            promos = await self._search(keyword)
            all_promos.extend(promos)
            # Respeita o rate limit da PA-API (1 req/segundo)
            await asyncio.sleep(1.2)

        return all_promos
