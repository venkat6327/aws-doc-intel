from fastapi.testclient import TestClient
from starlette.requests import Request
import pytest

from app.core.auth import get_current_user_id
from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError


def test_extracts_cognito_sub_from_api_gateway_event() -> None:
    scope = {
        "type": "http",
        "headers": [],
        "aws.event": {
            "requestContext": {
                "authorizer": {
                    "claims": {"sub": "cognito-uuid-1234", "email": "user@example.com"}
                }
            }
        },
    }
    request = Request(scope)
    assert get_current_user_id(request, x_dev_user_id=None) == "cognito-uuid-1234"


def test_rejects_unauthenticated_request_in_non_local_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "prod")
    get_settings.cache_clear()
    try:
        scope = {"type": "http", "headers": []}
        request = Request(scope)
        with pytest.raises(UnauthorizedError):
            get_current_user_id(request, x_dev_user_id=None)
    finally:
        get_settings.cache_clear()


def test_api_enforces_multi_tenant_isolation(client: TestClient) -> None:
    # User A creates a document
    create_res = client.post(
        "/api/v1/documents/upload-url",
        headers={"X-Dev-User-Id": "user-a"},
        json={"file_name": "secret.pdf", "file_size_bytes": 5000},
    )
    assert create_res.status_code == 201
    doc_id = create_res.json()["document"]["id"]

    # User B tries to read User A's document -> 404 Not Found
    res_b = client.get(
        f"/api/v1/documents/{doc_id}",
        headers={"X-Dev-User-Id": "user-b"},
    )
    assert res_b.status_code == 404