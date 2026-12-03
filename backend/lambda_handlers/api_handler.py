import json
import os


def handler(event, context):
    """Bootstrap API Gateway Lambda handler to verify live deployment in Phase 5."""
    path = event.get("path", "/")
    method = event.get("httpMethod", "GET")

    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(
            {
                "status": "ok",
                "message": "DocIntel AI API Lambda is live!",
                "environment": os.getenv("ENVIRONMENT", "dev"),
                "method": method,
                "path": path,
            }
        ),
    }