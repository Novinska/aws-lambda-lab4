#!/bin/bash

set -e

export AWS_DEFAULT_REGION=eu-north-1
export AWS_PROFILE="${AWS_PROFILE:-test_student}"

BUCKET="lab4-ingest-bucket"
FUNCTION="Lab4CategoryProcessor"
TABLE="Lab4Categories"
QUEUE="Lab4FailedEvents"

read -r -p "Delete laboratory AWS resources? [y/N]: " CONFIRM
[[ "$CONFIRM" == "y" ]] || exit 0

# Remove S3 event notifications
aws s3api put-bucket-notification-configuration \
    --bucket "$BUCKET" \
    --notification-configuration '{}'

# Delete Lambda
aws lambda delete-function \
    --function-name "$FUNCTION"

# Delete CloudWatch alarms
aws cloudwatch delete-alarms \
    --alarm-names Lab4LambdaErrors Lab4FailedEventsAlarm

# Delete SQS queue
QUEUE_URL=$(aws sqs get-queue-url \
    --queue-name "$QUEUE" \
    --query QueueUrl \
    --output text)

aws sqs delete-queue \
    --queue-url "$QUEUE_URL"

# Delete DynamoDB table
aws dynamodb delete-table \
    --table-name "$TABLE"

# Empty and delete S3 bucket
aws s3 rm "s3://$BUCKET" --recursive
aws s3 rb "s3://$BUCKET"

# Delete CloudWatch logs
aws logs delete-log-group \
    --log-group-name "/aws/lambda/$FUNCTION"

echo "Main laboratory resources deleted."