"""Consumes document.uploaded from Kafka/Redpanda and runs the extraction pipeline
— this is the async boundary the master prompt requires: no synchronous request
ever blocks on OCR/LLM work. Runs as a background thread started at app startup,
since this platform has no separate worker-deployment infra yet."""

import json
import logging
import threading
import uuid
from datetime import datetime, timezone

from kafka import KafkaConsumer
from kafka.errors import KafkaError

from app.core.config import settings
from app.core.db import SessionLocal, set_request_tenant
from app.models.extraction_job import ExtractionJob
from app.pipeline.graph import build_pipeline
from app.providers.factory import get_provider_for_tenant

logger = logging.getLogger(__name__)

_stop_event = threading.Event()


def _handle_event(event: dict) -> None:
    tenant_id = event["tenant_id"]
    document_id = event["document_id"]
    patient_id = event["patient_id"]
    document_type = event.get("document_type", "")

    db = SessionLocal()
    try:
        set_request_tenant(db, tenant_id)
        job = ExtractionJob(
            id=uuid.uuid4(),
            tenant_id=uuid.UUID(tenant_id),
            document_id=uuid.UUID(document_id),
            patient_id=uuid.UUID(patient_id),
            document_type=document_type,
            status="pending",
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        try:
            provider = get_provider_for_tenant(tenant_id)
            pipeline = build_pipeline(db, provider, settings.default_confidence_threshold)
            final_state = pipeline.invoke(
                {
                    "job_id": str(job.id),
                    "tenant_id": tenant_id,
                    "document_id": document_id,
                    "patient_id": patient_id,
                    "document_type": document_type,
                }
            )
            job.status = final_state.get("status", "completed")
            job.confidence_threshold_used = final_state.get("confidence_threshold")
            job.extracted_fact_ids = {"ids": final_state.get("written_fact_ids", [])}
            job.completed_at = datetime.now(timezone.utc)
        except Exception as e:
            logger.exception("Extraction pipeline failed for document %s", document_id)
            job.status = "failed"
            job.error = str(e)
            job.completed_at = datetime.now(timezone.utc)

        db.commit()
    finally:
        db.close()


def consume_forever() -> None:
    while not _stop_event.is_set():
        try:
            consumer = KafkaConsumer(
                settings.kafka_document_uploaded_topic,
                bootstrap_servers=settings.kafka_bootstrap_servers,
                group_id=settings.kafka_consumer_group,
                value_deserializer=lambda v: json.loads(v.decode("utf-8")),
                auto_offset_reset="earliest",
                consumer_timeout_ms=2000,
            )
            for message in consumer:
                if _stop_event.is_set():
                    break
                try:
                    _handle_event(message.value)
                except Exception:
                    logger.exception("Failed to handle document.uploaded event: %s", message.value)
            consumer.close()
        except KafkaError:
            logger.warning("Kafka unavailable for ai-orchestration-service consumer, retrying", exc_info=True)
            _stop_event.wait(5)


def start_background_consumer() -> threading.Thread:
    thread = threading.Thread(target=consume_forever, daemon=True, name="document-uploaded-consumer")
    thread.start()
    return thread


def stop_background_consumer() -> None:
    _stop_event.set()
