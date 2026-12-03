import json
import boto3


class BedrockEmbeddingsClient:
    """Generates normalized text embeddings using Amazon Bedrock Titan Text Embeddings V2."""

    def __init__(
        self,
        model_id: str = "amazon.titan-embed-text-v2:0",
        region_name: str = "us-east-1",
        dimensions: int = 1024,
    ) -> None:
        self._model_id = model_id
        self._dimensions = dimensions
        self._client = boto3.client("bedrock-runtime", region_name=region_name)

    def embed_text(self, text: str) -> list[float]:
        payload = {
            "inputText": text,
            "dimensions": self._dimensions,
            "normalize": True,
        }
        response = self._client.invoke_model(
            modelId=self._model_id,
            body=json.dumps(payload),
            contentType="application/json",
            accept="application/json",
        )
        body = json.loads(response["body"].read())
        return body["embedding"]

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_text(t) for t in texts]