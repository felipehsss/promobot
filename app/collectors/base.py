# =============================================================================
# collectors/base.py — Classe base para todos os coletores
#
# Todo coletor herda desta classe e só precisa implementar fetch().
# O loop de execução, normalização e enfileiramento são automáticos.
#
# Para criar um novo coletor:
#   1. Crie um arquivo em collectors/
#   2. Herde de BaseCollector
#   3. Implemente o método fetch() retornando lista de dicts
#   4. Registre no collector_worker.py
# =============================================================================

import asyncio
import hashlib
from abc import ABC, abstractmethod
from app.engine.queue import enqueue


class BaseCollector(ABC):
    """
    Classe base abstrata para coletores de promoções.

    Args:
        interval: intervalo em segundos entre cada coleta
        name:     nome do coletor (usado nos logs)
    """

    def __init__(self, interval: int = 600, name: str = ""):
        self.interval = interval
        self.name = name or self.__class__.__name__

    @abstractmethod
    async def fetch(self) -> list[dict]:
        """
        Método a ser implementado por cada coletor.
        Deve retornar uma lista de dicts com os campos da promoção.

        Campos mínimos obrigatórios:
            title (str), url (str), sale_price (float)

        Campos opcionais mas recomendados:
            original_price (float), discount_pct (float),
            category (str), image_url (str), expires_at (str ISO)
        """
        ...

    def normalize(self, raw: dict) -> dict:
        """
        Garante campos mínimos e gera o dedup_hash.
        Chamado automaticamente pelo loop run().
        """
        # Garante campos padrão
        raw.setdefault("original_price", 0.0)
        raw.setdefault("discount_pct", 0.0)
        raw.setdefault("category", "geral")
        raw.setdefault("image_url", "")
        raw.setdefault("source_name", self.name.lower())

        # Calcula discount_pct se não veio mas temos os preços
        if raw["discount_pct"] == 0 and raw["original_price"] > 0:
            raw["discount_pct"] = round(
                (1 - raw["sale_price"] / raw["original_price"]) * 100, 1
            )

        # Gera hash de deduplicação
        title = raw.get("title", "").lower().strip()
        url   = raw.get("url",   "").lower().strip()
        raw["dedup_hash"] = hashlib.sha256(
            f"{title}{url}".encode()
        ).hexdigest()

        return raw

    async def run(self):
        """Loop principal: executa fetch() em intervalos regulares."""
        while True:
            print(f"[{self.name}] Iniciando coleta...")
            try:
                promos = await self.fetch()
                for p in promos:
                    enqueue(self.normalize(p))
                print(f"[{self.name}] {len(promos)} promoções enfileiradas.")
            except Exception as e:
                print(f"[{self.name}] Erro na coleta: {e}")
            print(f"[{self.name}] Próxima coleta em {self.interval}s.")
            await asyncio.sleep(self.interval)
