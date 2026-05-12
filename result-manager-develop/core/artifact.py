"""Service for managing test artifacts using MongoDB GridFS."""
from typing import Optional, Dict, Any, List
from bson import ObjectId
from gridfs import GridFS, GridFSBucket
from datetime import datetime
from db.mongodb import db_client


class ArtifactService:
    """Service to handle artifact storage and retrieval using GridFS."""
    @staticmethod
    def get_gridfs() -> GridFS:
        """Get GridFS instance for the current database."""
        db = db_client.get_database()
        if db is None:
            raise RuntimeError("Database connection is not established")
        return GridFS(db)

    @staticmethod
    def upload_artifact(
        test_run_id: str,
        filename: str,
        content: bytes,
        content_type: str = "application/octet-stream",
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Upload an artifact file to GridFS.

        Args:
            test_run_id: The test session ID
            filename: Name of the file
            content: File content as bytes
            content_type: MIME type of the file
            metadata: Additional metadata to store with the file

        Returns:
            The GridFS file ID as string
        """
        # Validate test_run_id format
        try:
            session_oid = ObjectId(test_run_id)
        except Exception:
            raise ValueError("Invalid test_run_id format")

        # Verify session exists
        db = db_client.get_database()
        if db is None:
            raise RuntimeError("Database connection is not established")

        test_run = db.test_run.find_one({"_id": session_oid})
        if not test_run:
            raise LookupError(f"Test run {test_run_id} not found")

        # Prepare metadata
        file_metadata = metadata or {}
        file_metadata.update({
            "test_run_id": test_run_id,
            "uploaded_at": datetime.utcnow(),
            "content_type": content_type
        })

        # Upload to GridFS
        fs = ArtifactService.get_gridfs()
        file_id = fs.put(
            content,
            filename=filename,
            content_type=content_type,
            metadata=file_metadata
        )

        # Update session document to track artifacts
        db.test_run.update_one(
            {"_id": session_oid},
            {
                "$push": {
                    "artifacts": {
                        "file_id": str(file_id),
                        "filename": filename,
                        "content_type": content_type,
                        "uploaded_at": datetime.utcnow(),
                        "size": len(content)
                    }
                }
            }
        )

        return str(file_id)

    @staticmethod
    def get_artifact(file_id: str) -> tuple[bytes, str, str]:
        """
        Retrieve an artifact from GridFS.

        Args:
            file_id: The GridFS file ID

        Returns:
            Tuple of (content, filename, content_type)
        """
        try:
            oid = ObjectId(file_id)
        except Exception:
            raise ValueError("Invalid file_id format")

        fs = ArtifactService.get_gridfs()

        try:
            grid_out = fs.get(oid)
            content = grid_out.read()
            filename = grid_out.filename or "download"
            content_type = grid_out.content_type or "application/octet-stream"
            return content, filename, content_type
        except Exception as e:
            raise LookupError(f"Artifact {file_id} not found: {str(e)}")

    @staticmethod
    def list_artifacts(test_run_id: str) -> List[Dict[str, Any]]:
        """
        List all artifacts for a session.

        Args:
            test_run_id: The test session ID

        Returns:
            List of artifact metadata dictionaries
        """
        try:
            session_oid = ObjectId(test_run_id)
        except Exception:
            raise ValueError("Invalid test_run_id format")

        db = db_client.get_database()
        if db is None:
            raise RuntimeError("Database connection is not established")

        test_run = db.test_run.find_one({"_id": session_oid})
        if not test_run:
            raise LookupError(f"Test run {test_run_id} not found")

        return test_run.get("artifacts", [])

    @staticmethod
    def delete_artifact(file_id: str) -> bool:
        """
        Delete an artifact from GridFS.

        Args:
            file_id: The GridFS file ID

        Returns:
            True if deleted successfully
        """
        try:
            oid = ObjectId(file_id)
        except Exception:
            raise ValueError("Invalid file_id format")

        fs = ArtifactService.get_gridfs()

        try:
            # Get metadata before deletion
            grid_out = fs.get(oid)
            test_run_id = grid_out.metadata.get("test_run_id") if grid_out.metadata else None

            # Delete from GridFS
            fs.delete(oid)

            # Remove from session's artifacts list
            if test_run_id:
                db = db_client.get_database()
                db.test_run.update_one(
                    {"_id": ObjectId(test_run_id)},
                    {"$pull": {"artifacts": {"file_id": file_id}}}
                )

            return True
        except Exception:
            raise LookupError(f"Artifact {file_id} not found")
