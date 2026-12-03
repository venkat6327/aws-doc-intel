import os
import boto3
import pytest
from moto import mock_aws

from app.db.dynamodb_repo import DynamoDBRepository

TABLE_NAME = "test-doc-intel-table"


@pytest.fixture
def aws_credentials() -> None:
    """Dummy credentials so boto3 never attempts to contact real AWS during tests."""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


@pytest.fixture
def repo(aws_credentials: None):
    """Creates a mocked single-table DynamoDB instance in memory for each test."""
    with mock_aws():
        client = boto3.client("dynamodb", region_name="us-east-1")
        client.create_table(
            TableName=TABLE_NAME,
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        yield DynamoDBRepository(table_name=TABLE_NAME, region_name="us-east-1")


def test_put_and_get_user(repo: DynamoDBRepository) -> None:
    repo.put_user(
        user_id="user-1",
        email="alex@example.com",
        name="Alex",
        created_at="2026-12-03T10:00:00Z",
    )
    user = repo.get_user("user-1")
    assert user is not None
    assert user["email"] == "alex@example.com"
    assert repo.get_user("non-existent") is None


def test_document_lifecycle_and_tenant_isolation(repo: DynamoDBRepository) -> None:
    # User 1 uploads a document
    repo.put_document(
        {
            "id": "doc-1",
            "user_id": "user-1",
            "file_name": "aws_guide.pdf",
            "file_size_bytes": 102400,
            "page_count": 1,
            "status": "PENDING",
            "uploaded_at": "2026-12-03T10:05:00Z",
        }
    )

    # User 2 must NOT see User 1's document
    assert repo.list_documents("user-2") == []
    assert repo.get_document("user-2", "doc-1") is None

    # Update status from PENDING -> READY with extracted page count
    repo.update_document_status("user-1", "doc-1", status="READY", page_count=14)
    updated = repo.get_document("user-1", "doc-1")
    assert updated is not None
    assert updated["status"] == "READY"
    assert updated["page_count"] == 14

    # Delete and verify removal
    repo.delete_document("user-1", "doc-1")
    assert repo.get_document("user-1", "doc-1") is None


def test_conversations_and_chronological_messages(repo: DynamoDBRepository) -> None:
    repo.put_conversation(
        user_id="user-1",
        conv={
            "id": "conv-doc-1",
            "document_id": "doc-1",
            "document_name": "aws_guide.pdf",
            "title": "What is Serverless?",
            "updated_at": "2026-12-03T10:10:00Z",
        },
    )

    # Insert two messages out of order to prove Sort Key (SK) orders them chronologically
    repo.put_message(
        user_id="user-1",
        document_id="doc-1",
        message={
            "id": "msg-2",
            "conversation_id": "conv-doc-1",
            "role": "assistant",
            "content": "Serverless means no server management.",
            "created_at": "2026-12-03T10:10:05Z",
        },
    )
    repo.put_message(
        user_id="user-1",
        document_id="doc-1",
        message={
            "id": "msg-1",
            "conversation_id": "conv-doc-1",
            "role": "user",
            "content": "What is serverless?",
            "created_at": "2026-12-03T10:10:01Z",
        },
    )

    conversations = repo.list_conversations("user-1")
    assert len(conversations) == 1
    assert conversations[0]["document_id"] == "doc-1"

    messages = repo.list_messages("user-1", "doc-1")
    assert len(messages) == 2
    assert messages[0]["id"] == "msg-1"  # Earlier timestamp comes first
    assert messages[1]["id"] == "msg-2"