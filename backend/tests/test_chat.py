from fastapi.testclient import TestClient


def test_ask_question_and_fetch_history(client: TestClient) -> None:
    # First create a document
    doc_res = client.post(
        "/api/v1/documents/upload-url",
        json={"file_name": "report.pdf", "file_size_bytes": 204800},
    )
    doc_id = doc_res.json()["document"]["id"]

    # Ask a question
    ask_res = client.post(
        f"/api/v1/conversations/{doc_id}/messages",
        json={"question": "What are the key takeaways?"},
    )
    assert ask_res.status_code == 201
    ask_body = ask_res.json()
    assert ask_body["user_message"]["role"] == "user"
    assert ask_body["assistant_message"]["role"] == "assistant"
    assert len(ask_body["assistant_message"]["citations"]) >= 1

    # Verify messages are persisted
    msgs_res = client.get(f"/api/v1/conversations/{doc_id}/messages")
    assert msgs_res.status_code == 200
    assert len(msgs_res.json()) == 2

    # Verify conversation appears in history
    conv_res = client.get("/api/v1/conversations")
    assert conv_res.status_code == 200
    assert len(conv_res.json()) == 1
    assert conv_res.json()[0]["document_id"] == doc_id


def test_ask_question_on_missing_document_returns_404(client: TestClient) -> None:
    response = client.post(
        "/api/v1/conversations/doc-does-not-exist/messages",
        json={"question": "Hello?"},
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"