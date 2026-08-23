"""Publishes to the event bus so ai-orchestration-service (Phase C) can pick up
newly uploaded documents asynchronously — per the master prompt's rule that all
OCR/LLM-triggering work is async via the bus, never a synchronous call chain.
Publish failures are logged and swallowed rather than failing the upload request:
losing the trigger event is recoverable (a backfill/reconciliation job can re-scan
for un-processed documents), whereas failing an already-stored upload is not."""

import json
import logging

from kafka import KafkaProducer
from kafka.errors import KafkaError

from app.core.config import settings

logger = logging.getLogger(__name__)

_producer = None


def _get_producer() -> KafkaProducer:
    global _producer
    if _producer is None:
        _producer = KafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            request_timeout_ms=3000,
        )
    return _producer


def publish_document_uploaded(tenant_id: str, patient_id: str, document_id: str, storage_key: str, document_type: str) -> None:
    event = {
        "event_type": "document.uploaded",
        "tenant_id": tenant_id,
        "patient_id": patient_id,
        "document_id": document_id,
        "storage_key": storage_key,
        "document_type": document_type,
    }
    try:
        producer = _get_producer()
        producer.send(settings.kafka_document_uploaded_topic, event)
        producer.flush(timeout=3)
    except KafkaError:
        logger.warning("Failed to publish document.uploaded event for %s — will not block the upload", document_id, exc_info=True)
