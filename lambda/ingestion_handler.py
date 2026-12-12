import json


def handler(event, context):
    records = event.get("Records", [])
    return {"statusCode": 202, "body": json.dumps({"accepted_records": len(records), "message": "S3 event accepted for AutoLakeOps processing"})}
