from fastapi import Header, Request
from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError


def get_current_user_id(
    request: Request,
    x_dev_user_id: str | None = Header(default=None),
) -> str:
    """
    Extracts the verified Cognito 'sub' from API Gateway's Lambda event context.
    In local development only, falls back to X-Dev-User-Id or 'user-1'.
    """
    aws_event = request.scope.get("aws.event", {})
    claims = (
        aws_event.get("requestContext", {})
        .get("authorizer", {})
        .get("claims", {})
    )
    sub = claims.get("sub")
    if sub:
        return str(sub)

    settings = get_settings()
    if settings.environment == "local":
        return x_dev_user_id or "user-1"

    raise UnauthorizedError("Missing or invalid Cognito authentication token.")