import boto3


class BedrockClaudeClient:
    """Invokes Anthropic Claude on Amazon Bedrock using the unified Converse API."""

    def __init__(
        self,
        model_id: str = "anthropic.claude-3-5-haiku-20241022-v1:0",
        region_name: str = "us-east-1",
    ) -> None:
        self._model_id = model_id
        self._client = boto3.client("bedrock-runtime", region_name=region_name)

    def generate_answer(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 1024,
        temperature: float = 0.1,
    ) -> str:
        response = self._client.converse(
            modelId=self._model_id,
            system=[{"text": system_prompt}],
            messages=[
                {
                    "role": "user",
                    "content": [{"text": user_prompt}],
                }
            ],
            inferenceConfig={
                "maxTokens": max_tokens,
                "temperature": temperature,
            },
        )
        return response["output"]["message"]["content"][0]["text"]