import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.chat_service import chat_service
from app.services.document_service import document_service


@pytest.fixture(autouse=True)
def reset_in_memory_stores() -> None:
    """Guarantees a clean state before every test function runs."""
    document_service._documents.clear()
    chat_service._conversations.clear()
    chat_service._messages.clear()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)