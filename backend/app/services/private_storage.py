"""Keep immutable company assets private in filesystem or S3-compatible storage."""
from functools import lru_cache
import os
import re
from urllib.parse import urlsplit

from fastapi import HTTPException

from app.config import settings


MAX_OBJECT_SIZE = 32 * 1024 * 1024
AREAS = {"job-photos": "jpg", "branding": "png"}


@lru_cache(maxsize=1)
def remote_store():
    bucket = os.getenv("OVELAH_OBJECT_BUCKET")
    if not bucket:
        return None
    import boto3
    from botocore.config import Config

    endpoint = os.getenv("OVELAH_OBJECT_ENDPOINT") or None
    if endpoint:
        url = urlsplit(endpoint)
        if (url.scheme not in ({"https"} if settings.production else {"http", "https"})
                or not url.hostname or url.username or url.password or url.query
                or url.fragment or url.path not in {"", "/"}):
            raise RuntimeError("OVELAH_OBJECT_ENDPOINT must be a valid storage origin.")
    return bucket, boto3.client(
        "s3", endpoint_url=endpoint, region_name=os.getenv("AWS_REGION", "us-east-1"),
        config=Config(connect_timeout=4, read_timeout=12, retries={"max_attempts": 2},
                      s3={"addressing_style": "path"}),
    )


def object_name(area, company, key):
    if (not isinstance(company, int) or company < 1 or not isinstance(key, str)
            or not re.fullmatch(r"[0-9a-f]{48}\." + AREAS[area], key)):
        return None
    return f"{area}/{company}/{key}"


def verify_bucket():
    remote = remote_store()
    if remote is None:
        raise ValueError("Configure a private object bucket before copying files.")
    from botocore.exceptions import BotoCoreError, ClientError

    bucket, client = remote
    try:
        client.head_bucket(Bucket=bucket)
    except (BotoCoreError, ClientError):
        raise HTTPException(503, "Private storage is unavailable.") from None


def read(root, area, company, key):
    name = object_name(area, company, key)
    if not name:
        return None
    remote = remote_store()
    if remote is None:
        try:
            with (root / str(company) / key).open("rb") as stream:
                data = stream.read(MAX_OBJECT_SIZE + 1)
        except FileNotFoundError:
            return None
    else:
        from botocore.exceptions import BotoCoreError, ClientError

        bucket, s3 = remote
        try:
            response = s3.get_object(Bucket=bucket, Key=name)
            with response["Body"] as stream:
                if response["ContentLength"] > MAX_OBJECT_SIZE:
                    raise HTTPException(503, "Stored file exceeds the allowed size.")
                data = stream.read(MAX_OBJECT_SIZE + 1)
                if len(data) != response["ContentLength"]:
                    raise HTTPException(503, "Stored file is incomplete.")
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in {"NoSuchKey", "404"}:
                return None
            raise HTTPException(503, "Private storage is unavailable.") from None
        except BotoCoreError:
            raise HTTPException(503, "Private storage is unavailable.") from None
    if len(data) > MAX_OBJECT_SIZE:
        raise HTTPException(503, "Stored file exceeds the allowed size.")
    return data


def write(root, area, company, key, data):
    name = object_name(area, company, key)
    if not name or len(data) > MAX_OBJECT_SIZE:
        raise HTTPException(422, "Invalid private file.")
    remote = remote_store()
    if remote is None:
        directory = root / str(company)
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / key
        with path.open("xb") as stream:
            try:
                stream.write(data)
            except OSError:
                stream.close()
                path.unlink(missing_ok=True)
                raise
        return
    from botocore.exceptions import BotoCoreError, ClientError

    bucket, s3 = remote
    try:
        s3.put_object(Bucket=bucket, Key=name, Body=data, IfNoneMatch="*",
                      ContentType="image/png" if area == "branding" else "image/jpeg")
    except (BotoCoreError, ClientError):
        raise HTTPException(503, "Private storage is unavailable.") from None
