import json
import os
import time
import boto3
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import unquote_plus
from botocore.exceptions import ClientError

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])

def parse_event(event):
    objects = []

    for record in event["Records"]:
        obj = record["s3"]["object"]

        objects.append({
            "bucket": record["s3"]["bucket"]["name"],
            "key": unquote_plus(obj["key"]),
            "version": obj.get("versionId"),
            "etag": obj.get("eTag"),
            "size": obj["size"],
            "event_time": record["eventTime"]
        })

    return objects

def check_idempotency(obj):
    identifier = obj["version"] or obj["etag"]

    idem_key = (
        f'{obj["bucket"]}/{obj["key"]}#{identifier}'
    )

    try:
        table.put_item(
            Item={
                "PK": f"IDEMP#{idem_key}",
                "processedAt": datetime.now(
                    timezone.utc
                ).isoformat(),
                "ttl": int(time.time()) + 3 * 86400
            },
            ConditionExpression="attribute_not_exists(PK)"
        )

        return True

    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":

            print(json.dumps({
                "level": "INFO",
                "msg": "duplicate, skipped",
                "key": idem_key
            }))

            return False

        raise

def process_file(obj):
    params = {
        "Bucket": obj["bucket"],
        "Key": obj["key"]
    }

    if obj["version"]:
        params["VersionId"] = obj["version"]

    response = s3.get_object(**params)
    data = json.loads(response["Body"].read())

    counts = Counter(
        item["category"] for item in data
    )

    if not check_idempotency(obj):
        return

    now = datetime.now(timezone.utc).isoformat()

    for category, count in counts.items():
        table.update_item(
            Key={"PK": "STAT#category_count"},
            UpdateExpression="ADD #c :count SET updatedAt = :now",
            ExpressionAttributeNames={
                "#c": category
            },
            ExpressionAttributeValues={
                ":count": count,
                ":now": now
            }
        )

    print(json.dumps({
        "level": "INFO",
        "msg": "file processed",
        "key": obj["key"],
        "counts": dict(counts)
    }))

def lambda_handler(event, context):
    print(json.dumps(event))

    for obj in parse_event(event):
        process_file(obj)

    return {"status": "success"}