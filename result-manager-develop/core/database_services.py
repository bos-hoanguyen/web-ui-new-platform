import asyncio
from datetime import datetime
from threading import Lock
from typing import Any, Dict, List, Optional
from bson import ObjectId
from db.mongodb import db_client
from models import schemas


class LiveResultStreamManager:
    """In-memory pub/sub manager for realtime SSE updates."""

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue] = set()
        self._lock = Lock()

    def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=200)
        with self._lock:
            self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        with self._lock:
            self._subscribers.discard(queue)

    def publish(self, event: str, data: Dict[str, Any]) -> None:
        message = {"event": event, "data": data}
        with self._lock:
            subscribers = list(self._subscribers)

        for queue in subscribers:
            try:
                queue.put_nowait(message)
            except asyncio.QueueFull:
                # Drop old updates for slow consumers to keep producers non-blocking.
                continue


live_result_stream = LiveResultStreamManager()


class DatabaseServices:
    """
    Service class to handle all database interactions for test sessions and results.
    """

    @staticmethod
    def _serialize_document(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Convert MongoDB document into a JSON-safe dict."""
        if doc is None:
            return None

        serialized = dict(doc)
        if "_id" in serialized:
            serialized["id"] = str(serialized.pop("_id"))
        return serialized

    @staticmethod
    def create_test_run(test_run: schemas.TestRun) -> Dict[str, Any]:
        """Create and persist a new test run document.
        For /result-manager/test-runs/register endpoint.
        """
        db = db_client.get_database()
        if db is None:
            raise RuntimeError("Database connection is not established")

        now = datetime.utcnow()
        test_run_document = test_run.model_dump(exclude_none=True)
        test_run_document.setdefault("status", schemas.TestRunStatus.PENDING.value)
        test_run_document.setdefault("selected_test_cases", {})
        test_run_document["created_at"] = now
        test_run_document["updated_at"] = now

        result = db.test_run.insert_one(test_run_document)
        created = db.test_run.find_one({"_id": result.inserted_id})
        created_serialized = DatabaseServices._serialize_document(created)

        if created_serialized is not None:
            live_result_stream.publish("test_run_created", created_serialized)

        return created_serialized or {}

    @staticmethod
    def delete_test_run(test_run_id: str) -> bool:
        """Delete a test run document by its ID."""
        db = db_client.get_database()
        if db is None:
            raise Exception("Database connection is not established")

        try:
            test_run_oid = ObjectId(test_run_id)
        except Exception:
            raise ValueError("Invalid test_run_id format")

        result = db.test_run.delete_one({"_id": test_run_oid})
        if result.deleted_count > 0:
            live_result_stream.publish("test_run_deleted", {"id": test_run_id})
        return result.deleted_count > 0

    @staticmethod
    def list_all_test_runs() -> List[Dict[str, Any]]:
        """List all test run documents."""
        db = db_client.get_database()
        if db is None:
            raise Exception("Database connection is not established")

        test_runs: List[Dict[str, Any]] = []
        for doc in db.test_run.find().sort("created_at", -1):
            serialized = DatabaseServices._serialize_document(doc)
            if serialized is not None:
                test_runs.append(serialized)
        return test_runs

    @staticmethod
    def get_test_run(test_run_id: str) -> Optional[Dict[str, Any]]:
        """Get a single test run document by its ID."""
        db = db_client.get_database()
        if db is None:
            raise Exception("Database connection is not established")

        try:
            test_run_oid = ObjectId(test_run_id)
        except Exception:
            raise ValueError("Invalid test_run_id format")

        doc = db.test_run.find_one({"_id": test_run_oid})
        return DatabaseServices._serialize_document(doc)

    @staticmethod
    def update_test_run(test_run_id: str, status_in: schemas.TestRunStatus) -> Dict[str, Any]:
        """Update only the status field of a test run document by its ID."""
        db = db_client.get_database()
        if db is None:
            raise RuntimeError("Database connection is not established")

        try:
            test_run_oid = ObjectId(test_run_id)
        except Exception:
            raise ValueError("Invalid test_run_id format")

        existing_doc = db.test_run.find_one({"_id": test_run_oid})
        if existing_doc is None:
            raise LookupError(f"Test run {test_run_id} not found")

        payload = {
            "status": status_in.value,
            "updated_at": datetime.utcnow(),
        }
        result = db.test_run.update_one({"_id": test_run_oid}, {"$set": payload})

        if result.matched_count == 0:
            raise LookupError(f"Test run {test_run_id} not found")

        updated_doc = DatabaseServices.get_test_run(test_run_id)
        if updated_doc is None:
            raise LookupError(f"Test run {test_run_id} not found")

        live_result_stream.publish("test_run_updated", updated_doc)
        return updated_doc

    @staticmethod
    def abort_test_run(test_run_id: str) -> Dict[str, Any]:
        """Finalize the run and bulk-abort every unfinished selected test case."""
        db = db_client.get_database()
        if db is None:
            raise RuntimeError("Database connection is not established")

        try:
            test_run_oid = ObjectId(test_run_id)
        except Exception:
            raise ValueError("Invalid test_run_id format")

        existing_doc = db.test_run.find_one({"_id": test_run_oid})
        if existing_doc is None:
            raise LookupError(f"Test run {test_run_id} not found")

        existing_cases = existing_doc.get("selected_test_cases", {})
        updated_cases: Dict[str, Dict[str, Any]] = {}

        for test_case_id, case_payload in existing_cases.items():
            normalized_payload = dict(case_payload or {})
            case_status = normalized_payload.get("status")
            if case_status != schemas.TestCaseStatus.COMPLETED.value:
                normalized_payload["status"] = schemas.TestCaseStatus.COMPLETED.value
                normalized_payload["result"] = schemas.TestCaseResult.ABORTED.value
                normalized_payload["duration"] = float(normalized_payload.get("duration") or 0.0)
            updated_cases[test_case_id] = normalized_payload

        update_payload = {
            "status": schemas.TestRunStatus.COMPLETED.value,
            "selected_test_cases": updated_cases,
            "updated_at": datetime.utcnow(),
        }

        result = db.test_run.update_one({"_id": test_run_oid}, {"$set": update_payload})
        if result.matched_count == 0:
            raise LookupError(f"Test run {test_run_id} not found")

        updated_doc = db.test_run.find_one({"_id": test_run_oid})
        updated_serialized = DatabaseServices._serialize_document(updated_doc)
        if updated_serialized is None:
            raise LookupError(f"Test run {test_run_id} not found")

        live_result_stream.publish("test_run_updated", updated_serialized)
        return updated_serialized

    @staticmethod
    def update_test_case(test_run_id: str, test_case_id: str, result_in: schemas.TestResult) -> Dict[str, Any]:
        """Update one test case result and emit a live event for SSE subscribers."""
        db = db_client.get_database()
        if db is None:
            raise RuntimeError("Database connection is not established")

        try:
            test_run_oid = ObjectId(test_run_id)
        except Exception:
            raise ValueError("Invalid test_run_id format")

        if not test_case_id:
            raise ValueError("test_case_id is required")

        existing_doc = db.test_run.find_one({"_id": test_run_oid})
        if existing_doc is None:
            raise LookupError(f"Test run {test_run_id} not found")

        existing_cases = existing_doc.get("selected_test_cases", {})
        if test_case_id not in existing_cases:
            raise LookupError(f"Test case {test_case_id} not found in test run {test_run_id}")

        update_payload = {
            f"selected_test_cases.{test_case_id}": result_in.model_dump(),
            "updated_at": datetime.utcnow(),
        }

        result = db.test_run.update_one({"_id": test_run_oid}, {"$set": update_payload})
        if result.matched_count == 0:
            raise LookupError(f"Test run {test_run_id} not found")

        updated_doc = db.test_run.find_one({"_id": test_run_oid})
        updated_serialized = DatabaseServices._serialize_document(updated_doc)
        if updated_serialized is None:
            raise LookupError(f"Test run {test_run_id} not found")

        live_result_stream.publish(
            "test_result_updated",
            {
                "test_run_id": test_run_id,
                "test_case_id": test_case_id,
                "result": result_in.model_dump(),
                "test_run": updated_serialized,
            },
        )

        return updated_serialized

