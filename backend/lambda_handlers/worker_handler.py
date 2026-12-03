import json
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    """Bootstrap SQS Worker Lambda handler; full PDF/Bedrock pipeline added in Phase 6."""
    records = event.get("Records", [])
    logger.info(json.dumps({"event": "sqs_batch_received", "count": len(records)}))

    for record in records:
        body = record.get("body", "{}")
        logger.info(json.dumps({"event": "processing_record", "body": body}))

    return {"processed": len(records)}