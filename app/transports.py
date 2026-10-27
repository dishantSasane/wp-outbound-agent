from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Protocol
from urllib.request import Request, urlopen

from app.config import settings


@dataclass(frozen=True)
class DeliveryAcceptance:
    provider_message_id: str
    status: str


class OutboundTransport(Protocol):
    def send_text(self, recipient: str, text: str) -> DeliveryAcceptance: ...


class MetaCloudTransport:
    """Narrow Meta Graph API adapter; policy and consent stay in the service layer."""

    def __init__(self, opener=urlopen):
        self._opener = opener

    @property
    def is_configured(self) -> bool:
        return bool(settings.meta_access_token and settings.meta_phone_number_id)

    def send_text(self, recipient: str, text: str) -> DeliveryAcceptance:
        if not self.is_configured:
            raise RuntimeError("META_CLOUD_NOT_CONFIGURED")
        body = json.dumps(
            {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": recipient,
                "type": "text",
                "text": {"preview_url": False, "body": text},
            }
        ).encode()
        request = Request(
            f"https://graph.facebook.com/{settings.meta_graph_api_version}/{settings.meta_phone_number_id}/messages",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {settings.meta_access_token}",
                "Content-Type": "application/json",
            },
        )
        with self._opener(request, timeout=10) as response:
            payload = json.loads(response.read())
        messages = payload.get("messages")
        if not isinstance(messages, list) or not messages or not isinstance(messages[0].get("id"), str):
            raise RuntimeError("META_CLOUD_INVALID_RESPONSE")
        return DeliveryAcceptance(messages[0]["id"], "ACCEPTED")
