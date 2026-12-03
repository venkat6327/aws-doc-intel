from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_list_get_and_delete_document(client: TestClient) -> None:
    # 1. Request upload URL
    create_res = client.post(
        "/api/v1/documents/upload-url",
        json={"file_name": "architecture.pdf", "file_size_bytes": 512000},
    )
    assert create_res.status_code == 201
    body = create_res.json()
    doc_id = body["document"]["id"]
    assert body["document"]["status"] == "PENDING"
    assert "upload_url" in body

    # 2. List documents
    list_res = client.get("/api/v1/documents")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1
    assert list_res.json()[0]["id"] == doc_id

    # 3. Get single document
    get_res = client.get(f"/api/v1/documents/{doc_id}")
    assert get_res.status_code == 200
    assert get_res.json()["file_name"] == "architecture.pdf"

    # 4. Delete document
    del_res = client.delete(f"/api/v1/documents/{doc_id}")
    assert del_res.status_code == 204

    # 5. Confirm 404 after deletion
    missing_res = client.get(f"/api/v1/documents/{doc_id}")
    assert missing_res.status_code == 404
    assert missing_res.json()["error"]["code"] == "NOT_FOUND"


def test_reject_non_pdf_upload(client: TestClient) -> None:
    response = client.post(
        "/api/v1/documents/upload-url",
        json={
            "file_name": "notes.txt",
            "file_size_bytes": 1024,
            "content_type": "text/plain",
        },
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"