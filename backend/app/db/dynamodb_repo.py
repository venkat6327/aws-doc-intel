from typing import Any
import boto3
from boto3.dynamodb.conditions import Key


class DynamoDBRepository:
    """Single-table DynamoDB repository for Users, Documents, Conversations, and Messages."""

    def __init__(self, table_name: str, region_name: str = "us-east-1") -> None:
        self._dynamodb = boto3.resource("dynamodb", region_name=region_name)
        self._table = self._dynamodb.Table(table_name)

    # ---------- USERS ----------

    def put_user(self, user_id: str, email: str, name: str, created_at: str) -> dict[str, Any]:
        item = {
            "PK": f"USER#{user_id}",
            "SK": "PROFILE",
            "entity_type": "USER",
            "user_id": user_id,
            "email": email,
            "name": name,
            "created_at": created_at,
        }
        self._table.put_item(Item=item)
        return item

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        response = self._table.get_item(Key={"PK": f"USER#{user_id}", "SK": "PROFILE"})
        return response.get("Item")

    # ---------- DOCUMENTS ----------

    def put_document(self, doc: dict[str, Any]) -> dict[str, Any]:
        item = {
            "PK": f"USER#{doc['user_id']}",
            "SK": f"DOC#{doc['id']}",
            "entity_type": "DOCUMENT",
            **doc,
        }
        self._table.put_item(Item=item)
        return item

    def get_document(self, user_id: str, document_id: str) -> dict[str, Any] | None:
        response = self._table.get_item(
            Key={"PK": f"USER#{user_id}", "SK": f"DOC#{document_id}"}
        )
        return response.get("Item")

    def list_documents(self, user_id: str) -> list[dict[str, Any]]:
        response = self._table.query(
            KeyConditionExpression=Key("PK").eq(f"USER#{user_id}")
            & Key("SK").begins_with("DOC#")
        )
        return response.get("Items", [])

    def update_document_status(
        self, user_id: str, document_id: str, status: str, page_count: int | None = None
    ) -> None:
        update_expr = "SET #st = :status"
        expr_names = {"#st": "status"}
        expr_values: dict[str, Any] = {":status": status}

        if page_count is not None:
            update_expr += ", page_count = :pages"
            expr_values[":pages"] = page_count

        self._table.update_item(
            Key={"PK": f"USER#{user_id}", "SK": f"DOC#{document_id}"},
            UpdateExpression=update_expr,
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_values,
        )

    def delete_document(self, user_id: str, document_id: str) -> None:
        self._table.delete_item(
            Key={"PK": f"USER#{user_id}", "SK": f"DOC#{document_id}"}
        )

    # ---------- CONVERSATIONS ----------

    def put_conversation(self, user_id: str, conv: dict[str, Any]) -> dict[str, Any]:
        item = {
            "PK": f"USER#{user_id}",
            "SK": f"CONV#{conv['document_id']}",
            "entity_type": "CONVERSATION",
            **conv,
        }
        self._table.put_item(Item=item)
        return item

    def list_conversations(self, user_id: str) -> list[dict[str, Any]]:
        response = self._table.query(
            KeyConditionExpression=Key("PK").eq(f"USER#{user_id}")
            & Key("SK").begins_with("CONV#")
        )
        return response.get("Items", [])

    # ---------- MESSAGES ----------

    def put_message(self, user_id: str, document_id: str, message: dict[str, Any]) -> dict[str, Any]:
        item = {
            "PK": f"CONV#{user_id}#{document_id}",
            "SK": f"MSG#{message['created_at']}#{message['id']}",
            "entity_type": "MESSAGE",
            **message,
        }
        self._table.put_item(Item=item)
        return item

    def list_messages(self, user_id: str, document_id: str) -> list[dict[str, Any]]:
        response = self._table.query(
            KeyConditionExpression=Key("PK").eq(f"CONV#{user_id}#{document_id}")
            & Key("SK").begins_with("MSG#"),
            ScanIndexForward=True,  # Oldest -> newest chronological order
        )
        return response.get("Items", [])