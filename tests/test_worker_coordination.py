"""Regression checks for duplicate queue delivery and cleanup/worker races."""

from datetime import datetime, timedelta, timezone

import pytest

from src.event_intake import import_event_queue, marker_document_id
from src.job_queue import _process_document
from src.metadata_store import DocumentBusyError, MetadataStore
from src.models import DocumentRecord, DocumentType, ProcessingStatus
from tests.test_event_intake import FakeObjectStorage, make_config


@pytest.mark.parametrize(
    "status",
    [
        ProcessingStatus.FAILED,
        ProcessingStatus.REVIEW_REQUIRED,
        ProcessingStatus.APPROVED,
        ProcessingStatus.PROCESSING,
    ],
)
def test_late_duplicate_worker_cannot_reopen_or_overwrite_a_record(
    tmp_path, monkeypatch, status
):
    config = make_config(tmp_path)
    store = MetadataStore(config)
    store.save(
        DocumentRecord(
            document_id="late-worker",
            document_name="invoice.txt",
            document_type=DocumentType.INVOICE,
            status=status,
        )
    )
    config.local_uploads_dir.mkdir()
    canonical = config.local_uploads_dir / "late-worker-invoice.txt"
    canonical.write_text("preserved original")
    source = tmp_path / "duplicate.txt"
    source.write_text("duplicate content")

    def forbidden_processor(config):
        pytest.fail("A duplicate must not initialize cloud clients or process again")

    monkeypatch.setattr("src.job_queue.DocumentProcessor", forbidden_processor)
    before = store.load("late-worker").model_dump()
    _process_document(
        config,
        source,
        "late-worker",
        "invoice.txt",
        DocumentType.INVOICE,
        None,
        None,
        None,
        None,
        None,
    )
    assert store.load("late-worker").model_dump() == before
    assert canonical.read_text() == "preserved original"
    assert source.read_text() == "duplicate content"


def test_removed_record_is_not_resurrected_by_delayed_worker(tmp_path):
    config = make_config(tmp_path)
    source = tmp_path / "delayed.txt"
    source.write_text("preserved")
    _process_document(
        config,
        source,
        "removed",
        "invoice.txt",
        DocumentType.INVOICE,
        None,
        None,
        None,
        None,
        None,
    )
    assert not MetadataStore(config).path_for("removed").exists()
    assert source.read_text() == "preserved"


def test_worker_startup_failure_is_saved_before_releasing_its_lease(
    tmp_path, monkeypatch
):
    config = make_config(tmp_path)
    store = MetadataStore(config)
    store.save(
        DocumentRecord(
            document_id="startup",
            document_name="file.txt",
            document_type=DocumentType.GENERAL,
        )
    )
    source = tmp_path / "source.txt"
    source.write_text("source")
    original_mark_failed = MetadataStore.mark_failed

    def mark_failed(self, *args, **kwargs):
        with pytest.raises(DocumentBusyError):
            with MetadataStore(config).document_lease("startup"):
                pass
        return original_mark_failed(self, *args, **kwargs)

    def broken_processor(config):
        raise RuntimeError("startup failure")

    monkeypatch.setattr(MetadataStore, "mark_failed", mark_failed)
    monkeypatch.setattr("src.job_queue.DocumentProcessor", broken_processor)
    _process_document(
        config,
        source,
        "startup",
        "file.txt",
        DocumentType.GENERAL,
        None,
        None,
        None,
        None,
        None,
    )
    assert store.load("startup").status == ProcessingStatus.FAILED


@pytest.mark.parametrize("operation", ["retention", "stale"])
def test_cleanup_holds_the_worker_lease_until_its_mutation_finishes(
    tmp_path, monkeypatch, operation
):
    config = make_config(tmp_path)
    store = MetadataStore(config)
    old = datetime.now(timezone.utc) - timedelta(days=40)
    store.save(
        DocumentRecord(
            document_id="cleanup",
            document_name="file.txt",
            document_type=DocumentType.GENERAL,
            status=(
                ProcessingStatus.PROCESSING
                if operation == "stale"
                else ProcessingStatus.FAILED
            ),
            uploaded_at=old,
        )
    )
    entered = []

    def assert_worker_excluded():
        with pytest.raises(DocumentBusyError):
            with MetadataStore(config).document_lease("cleanup"):
                pass
        entered.append(True)

    if operation == "retention":
        original = store._delete_report

        def delete_report(*args, **kwargs):
            assert_worker_excluded()
            return original(*args, **kwargs)

        monkeypatch.setattr(store, "_delete_report", delete_report)
        assert store.cleanup_expired_local_data(30).metadata_records == 1
    else:
        original = store.save

        def save(record):
            assert_worker_excluded()
            return original(record)

        monkeypatch.setattr(store, "save", save)
        assert store.fail_stale_processing(10) == 1
    assert entered == [True]


def test_parallel_importer_keeps_marker_and_does_not_download(tmp_path, monkeypatch):
    config = make_config(tmp_path)
    marker = {"event_id": "one", "object_name": "incoming/doc.txt"}
    storage = FakeObjectStorage(
        {"event-queue/one.json": marker}, {"incoming/doc.txt": b"source"}
    )
    store = MetadataStore(config)

    def forbidden_download(*args, **kwargs):
        pytest.fail("A concurrent importer must not touch the staging source")

    monkeypatch.setattr(storage, "download_file", forbidden_download)
    with store.document_lease(f"intake-{marker_document_id(marker)}"):
        result = import_event_queue(config, object_storage=storage, store=store)
    assert result.skipped == 1
    assert result.failed == 0
    assert storage.markers == {"event-queue/one.json": marker}


def test_recovered_marker_uses_a_distinct_staging_source(tmp_path, monkeypatch):
    config = make_config(tmp_path)
    marker = {"event_id": "one", "object_name": "incoming/doc.txt"}
    storage = FakeObjectStorage(
        {"event-queue/one.json": marker}, {"incoming/doc.txt": b"source"}
    )
    submitted = []
    monkeypatch.setattr(
        "src.event_intake.submit_document_processing",
        lambda **kwargs: submitted.append(kwargs) or True,
    )
    assert import_event_queue(config, object_storage=storage).imported == 1
    first_source = submitted[0]["source_path"]
    storage.markers["event-queue/one.json"] = marker
    storage.objects["incoming/doc.txt"] = b"new download"
    assert import_event_queue(config, object_storage=storage).imported == 1
    assert submitted[1]["source_path"] != first_source
    assert first_source.read_bytes() == b"source"


def test_replayed_event_does_not_resurrect_a_discarded_document(tmp_path, monkeypatch):
    config = make_config(tmp_path)
    marker = {"event_id": "discarded", "object_name": "incoming/doc.txt"}
    storage = FakeObjectStorage(
        {"event-queue/discarded.json": marker}, {"incoming/doc.txt": b"source"}
    )
    store = MetadataStore(config)
    document_id = marker_document_id(marker)
    store.deleted_root.mkdir()
    (store.deleted_root / f"{document_id}.json").write_text("{}")

    def forbidden_download(*args, **kwargs):
        pytest.fail("A discarded document must not be downloaded again")

    monkeypatch.setattr(storage, "download_file", forbidden_download)
    result = import_event_queue(config, object_storage=storage, store=store)
    assert result.skipped == 1
    assert not store.path_for(document_id).exists()
    assert storage.deleted == ["event-queue/discarded.json"]


def test_discard_during_download_cannot_be_undone_by_importer(tmp_path, monkeypatch):
    config = make_config(tmp_path)
    marker = {"event_id": "discarded-in-flight", "object_name": "incoming/doc.txt"}
    storage = FakeObjectStorage(
        {"event-queue/discarded.json": marker}, {"incoming/doc.txt": b"source"}
    )
    store = MetadataStore(config)
    document_id = marker_document_id(marker)
    original_download = storage.download_file
    staged = []

    def download(*args, **kwargs):
        path = original_download(*args, **kwargs)
        staged.append(path)
        store.deleted_root.mkdir()
        (store.deleted_root / f"{document_id}.json").write_text("{}")
        return path

    monkeypatch.setattr(storage, "download_file", download)
    result = import_event_queue(config, object_storage=storage, store=store)
    assert result.skipped == 1
    assert not store.path_for(document_id).exists()
    assert staged and not staged[0].exists()
