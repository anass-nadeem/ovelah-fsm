from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from fastapi import HTTPException

from app.services import private_storage as storage


class StorageTests(TestCase):
    def test_local_scope_and_immutable_key(self):
        key = "a" * 48 + ".jpg"
        with TemporaryDirectory() as temporary, patch.object(storage, "remote_store", return_value=None):
            root = Path(temporary)
            storage.write(root, "job-photos", 1, key, b"sample")
            self.assertEqual(storage.read(root, "job-photos", 1, key), b"sample")
            self.assertIsNone(storage.read(root, "job-photos", 2, key))
            self.assertIsNone(storage.read(root, "job-photos", 1, "../" + key))
            with self.assertRaises(FileExistsError):
                storage.write(root, "job-photos", 1, key, b"replacement")
            self.assertEqual(storage.read(root, "job-photos", 1, key), b"sample")

    def test_s3_request_contract_and_short_read(self):
        class ClientError(Exception):
            pass

        errors = SimpleNamespace(BotoCoreError=OSError, ClientError=ClientError)
        key = "b" * 48 + ".png"
        client = Mock()
        with patch.dict("sys.modules", {"botocore.exceptions": errors}), patch.object(
            storage, "remote_store", return_value=("private", client)
        ):
            storage.write(None, "branding", 2, key, b"sample")
            client.put_object.assert_called_once_with(Bucket="private", Key="branding/2/" + key,
                Body=b"sample", IfNoneMatch="*", ContentType="image/png")
            client.get_object.return_value = {"ContentLength": 6, "Body": BytesIO(b"sample")}
            self.assertEqual(storage.read(None, "branding", 2, key), b"sample")
            client.get_object.assert_called_once_with(Bucket="private", Key="branding/2/" + key)
            client.get_object.return_value = {"ContentLength": 7, "Body": BytesIO(b"sample")}
            with self.assertRaises(HTTPException) as failure:
                storage.read(None, "branding", 2, key)
            self.assertEqual(failure.exception.status_code, 503)
