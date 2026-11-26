import os
import json
import unittest
from unittest.mock import patch
from botocore.exceptions import ClientError
os.environ["TABLE_NAME"] = "Lab4Categories"
os.environ["AWS_DEFAULT_REGION"] = "eu-north-1"
os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
import lambda_function

class TestLambda(unittest.TestCase):

    def test_parse_event(self):
        with open("event.json") as file:
            event = json.load(file)

        objects = lambda_function.parse_event(event)

        self.assertEqual(len(objects), 1)
        self.assertEqual(
            objects[0]["key"],
            "incoming/data.json"
        )
        self.assertEqual(objects[0]["size"], 105)

    @patch("lambda_function.table")
    def test_new_event(self, mock_table):
        obj = {
            "bucket": "lab4-ingest-bucket",
            "key": "incoming/data.json",
            "version": None,
            "etag": "test-etag"
        }

        self.assertTrue(
            lambda_function.check_idempotency(obj)
        )

        mock_table.put_item.assert_called_once()

    @patch("lambda_function.table")
    def test_duplicate_event(self, mock_table):
        mock_table.put_item.side_effect = ClientError(
            {
                "Error": {
                    "Code": "ConditionalCheckFailedException"
                }
            },
            "PutItem"
        )

        obj = {
            "bucket": "lab4-ingest-bucket",
            "key": "incoming/data.json",
            "version": None,
            "etag": "test-etag"
        }

        self.assertFalse(
            lambda_function.check_idempotency(obj)
        )


if __name__ == "__main__":
    unittest.main()