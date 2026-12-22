import uuid
from unittest.mock import Mock
from datetime import timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import ai
from app.database import engine
from app.models import User, Lead, Project, VisitRequest, Conversation
from app.conversation import process_simulator_message


def send(db, text, event):
    tenant = db.scalar(select(User.developer_id).limit(1))
    return process_simulator_message(db, tenant, '+919999000003', event, text, event)[0]


def model(monkeypatch, proposals):
    provider = Mock()
    provider.interpret.side_effect = proposals
    provider.compose.return_value = {'fragments': ['main', 'faq_visit']}
    monkeypatch.setattr(ai, 'get_provider', lambda: provider)
    return provider


def test_complete_enquiry_budget_change_and_exact_bhk(monkeypatch):
    model(monkeypatch, [dict(location='Powai', configuration='2 BHK', budgetInr=20000000),
                        dict(budgetInr=15000000), dict(configuration='3 BHK', budgetInr=30000000)])
    with Session(engine) as db:
        first = send(db, 'Two bedrooms in Powai, twenty million rupees', 'one')
        assert first['intent'] == 'PROPERTY_MATCH'
        assert '₹1.82 Cr' in first['reply']
        second = send(db, 'Actually my limit is fifteen million', 'two')
        assert second['intent'] == 'NO_APPROVED_MATCH'
        assert db.scalar(select(Lead)).preferences['budgetInr'] == 15000000
        third = send(db, 'Three bedrooms instead, thirty million', 'three')
        assert third['intent'] == 'NO_APPROVED_MATCH'
        assert '₹' not in third['reply']


def test_untrusted_composition_cannot_quote_price(monkeypatch):
    provider = model(monkeypatch, [dict(location='Powai', configuration='3 BHK', budgetInr=30000000)])
    provider.compose.return_value = {'fragments': ['main', '3 BHK only ₹1 Cr']}
    with Session(engine) as db:
        assert '₹' not in send(db, '3 bhk', 'one')['reply']


def test_invalid_model_patch_hands_off_without_write(monkeypatch):
    model(monkeypatch, [dict(budgetInr=-1)])
    with Session(engine) as db:
        result = send(db, 'anything', 'one')
        assert result['ownershipState'] == 'HUMAN_PENDING'
        assert not db.scalar(select(Lead)).preferences


def test_visit_requires_advisor_and_claim(monkeypatch, client, admin_headers):
    model(monkeypatch, [dict(intent='visit')])
    with Session(engine) as db:
        result = send(db, 'I want a site visit', 'one')
        request = db.scalar(select(VisitRequest))
        request_id = str(request.id)
        project_id = str(db.scalar(select(Project.id)))
    from app.models import utc_now
    start = utc_now() + timedelta(days=2)
    body = dict(projectId=project_id, startsAt=start.isoformat(), endsAt=(start+timedelta(hours=1)).isoformat())
    path = f'/api/v1/visit-requests/{request_id}/confirm'
    assert client.post(path, json=body, headers=admin_headers).status_code == 403
    advisor = {'Authorization': 'Bearer test-advisor-token'}
    assert client.post(path, json=body, headers=advisor).status_code == 409
    assert client.post(f"/api/v1/conversations/{result['conversationId']}/claim", json={'expectedVersion': result['conversationVersion']}, headers=advisor).status_code == 200
    first = client.post(path, json=body, headers=advisor)
    assert first.status_code == 200
    assert client.post(path, json=body, headers=advisor).json() == first.json()


def test_openai_adapter_uses_mock_http(monkeypatch):
    import httpx
    monkeypatch.setattr(ai.settings, 'ai_api_key', 'synthetic-key')
    post = Mock(return_value=httpx.Response(200, request=httpx.Request('POST', 'https://example.test'),
                json={'choices': [{'message': {'content': '{"budgetInr": 20000000}'}}]}))
    monkeypatch.setattr(httpx, 'post', post)
    assert ai.OpenAIProvider().interpret('20 million', {}, ['Powai']) == {'budgetInr': 20000000}
    assert post.call_args.kwargs['timeout'] == 15
