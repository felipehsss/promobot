# =============================================================================
# publishers/base.py — Classe base para todos os publishers
#
# Todo publisher herda desta classe e implementa send().
# O rate limiting e logging são centralizados no publisher_worker.py.
# =============================================================================

from abc import ABC, abstractmethod


class BasePublisher(ABC):
    """Classe base para publishers de mensagens."""

    @abstractmethod
    async def send(self, channel_id: str, token: str, promo: dict) -> str:
        """
        Envia a promoção para um canal.

        Args:
            channel_id: ID do canal/grupo na plataforma
            token:      token de autenticação (bot token, API key, etc.)
            promo:      dict com dados da promoção

        Returns:
            "sent" em caso de sucesso
            "failed" em caso de erro
        """
        ...

    def format_price(self, value: float) -> str:
        """Formata preço no padrão brasileiro."""
        return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
