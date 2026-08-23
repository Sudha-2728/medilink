"""S3-compatible object storage (MinIO in dev, S3 in prod). Every object key is
tenant-prefixed — never store raw documents in a shared path across tenants, per
the master prompt's explicit "do not" list."""

import boto3
from botocore.client import Config as BotoConfig

from app.core.config import settings

_client = None


def get_s3_client():
    global _client
    if _client is None:
        _client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
            config=BotoConfig(signature_version="s3v4"),
        )
    return _client


def ensure_bucket() -> None:
    client = get_s3_client()
    existing = client.list_buckets().get("Buckets", [])
    if not any(b["Name"] == settings.s3_bucket for b in existing):
        client.create_bucket(Bucket=settings.s3_bucket)


def build_storage_key(tenant_id: str, patient_id: str, document_id: str, version: int, filename: str) -> str:
    """tenant_id leads every key — this is the tenant-prefixed path the master
    prompt requires, so one tenant's documents can never collide with or be listed
    alongside another's even if bucket-level access were ever misconfigured."""
    return f"{tenant_id}/{patient_id}/{document_id}/v{version}/{filename}"


def upload_bytes(storage_key: str, data: bytes, content_type: str) -> None:
    ensure_bucket()
    get_s3_client().put_object(Bucket=settings.s3_bucket, Key=storage_key, Body=data, ContentType=content_type)


def download_bytes(storage_key: str) -> bytes:
    obj = get_s3_client().get_object(Bucket=settings.s3_bucket, Key=storage_key)
    return obj["Body"].read()
