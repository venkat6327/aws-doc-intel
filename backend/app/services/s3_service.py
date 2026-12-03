import boto3


class S3Service:
    """Handles scoped S3 presigned URLs and object I/O for PDFs and vector indexes."""

    def __init__(self, bucket_name: str, region_name: str = "us-east-1") -> None:
        self._bucket_name = bucket_name
        self._client = boto3.client("s3", region_name=region_name)

    @staticmethod
    def build_pdf_key(user_id: str, document_id: str) -> str:
        """Consistent, tenant-isolated S3 key matching our S3->SQS notification filter."""
        return f"users/{user_id}/docs/{document_id}.pdf"

    @staticmethod
    def build_index_prefix(user_id: str, document_id: str) -> str:
        return f"users/{user_id}/indexes/{document_id}"

    def generate_presigned_upload_url(
        self,
        user_id: str,
        document_id: str,
        expires_in: int = 300,
    ) -> str:
        key = self.build_pdf_key(user_id, document_id)
        return self._client.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": self._bucket_name,
                "Key": key,
                "ContentType": "application/pdf",
            },
            ExpiresIn=expires_in,
        )

    def generate_presigned_download_url(
        self,
        user_id: str,
        document_id: str,
        expires_in: int = 900,
    ) -> str:
        key = self.build_pdf_key(user_id, document_id)
        return self._client.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": self._bucket_name, "Key": key},
            ExpiresIn=expires_in,
        )

    def download_bytes(self, key: str) -> bytes:
        response = self._client.get_object(Bucket=self._bucket_name, Key=key)
        return response["Body"].read()

    def upload_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
        self._client.put_object(
            Bucket=self._bucket_name,
            Key=key,
            Body=data,
            ContentType=content_type,
        )