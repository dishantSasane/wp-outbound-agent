import io
import json

import pytest

from app.config import settings
from app.transports import MetaCloudTransport


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None

    def read(self):
        return json.dumps({"messages": [{"id": "wamid.sent"}]}).encode()


def test_meta_transport_fails_closed_without_credentials(monkeypatch):
    monkeypatch.setattr(settings, "meta_access_token", None)
    monkeypatch.setattr(settings, "meta_phone_number_id", None)
    with pytest.raises(RuntimeError, match="META_CLOUD_NOT_CONFIGURED"):
        MetaCloudTransport().send_text("919876543210", "Hello")


def test_meta_transport_validates_provider_response(monkeypatch):
    captured = {}
    monkeypatch.setattr(settings, "meta_access_token", "test-access-token")
    monkeypatch.setattr(settings, "meta_phone_number_id", "123456")

    def opener(request, timeout):
        captured["url"] = request.full_url
        captured["authorization"] = request.headers["Authorization"]
        captured["body"] = json.loads(request.data)
        captured["timeout"] = timeout
        return FakeResponse()

    result = MetaCloudTransport(opener).send_text("919876543210", "Hello")
    assert result.provider_message_id == "wamid.sent"
    assert captured["url"].endswith("/123456/messages")
    assert captured["authorization"] == "Bearer test-access-token"
    assert captured["body"]["messaging_product"] == "whatsapp"
    assert captured["timeout"] == 10
