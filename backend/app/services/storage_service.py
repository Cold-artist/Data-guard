import hashlib
import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO

from flask import current_app


class StorageError(Exception):
    pass


class StorageBackend(ABC):
    @abstractmethod
    def save(
        self,
        stream: BinaryIO,
        user_id: str,
        dataset_id: str,
        version_number: int,
        extension: str,
    ) -> tuple[str, int, str]:
        """Store raw file stream outside DB. Returns (storage_key, size_bytes, sha256_hex)."""

    @abstractmethod
    def resolve_path(self, storage_key: str) -> Path:
        """Return safe local filesystem path for reading/downloading."""

    @abstractmethod
    def delete(self, storage_key: str) -> None:
        """Delete stored file if present."""


class LocalStorageBackend(StorageBackend):
    def __init__(self, root_path: str | Path):
        self.root = Path(root_path).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _safe_resolve(self, relative_key: str) -> Path:
        if not relative_key or "\\" in relative_key or relative_key.startswith("/"):
            raise StorageError("Invalid storage key.")
        candidate = (self.root / relative_key).resolve()
        try:
            candidate.relative_to(self.root)
        except ValueError as exc:
            raise StorageError("Storage key escapes root directory.") from exc
        return candidate

    def save(
        self,
        stream: BinaryIO,
        user_id: str,
        dataset_id: str,
        version_number: int,
        extension: str,
    ) -> tuple[str, int, str]:
        clean_ext = extension.lstrip(".").lower()
        key = f"{user_id}/{dataset_id}/v{version_number}_{uuid.uuid4().hex}.{clean_ext}"
        target = self._safe_resolve(key)
        target.parent.mkdir(parents=True, exist_ok=True)

        sha256 = hashlib.sha256()
        total_bytes = 0
        try:
            stream.seek(0)
            with target.open("wb") as fh:
                while chunk := stream.read(1024 * 1024):
                    total_bytes += len(chunk)
                    sha256.update(chunk)
                    fh.write(chunk)
        except Exception as exc:
            if target.exists():
                target.unlink(missing_ok=True)
            raise StorageError(f"Failed to store file: {exc}") from exc

        return key, total_bytes, sha256.hexdigest()

    def resolve_path(self, storage_key: str) -> Path:
        path = self._safe_resolve(storage_key)
        if not path.is_file():
            raise StorageError("Stored file not found.")
        return path

    def delete(self, storage_key: str) -> None:
        path = self._safe_resolve(storage_key)
        if path.exists():
            path.unlink(missing_ok=True)


def get_storage_backend() -> StorageBackend:
    backend_name = current_app.config.get("STORAGE_BACKEND", "local").lower()
    if backend_name == "local":
        return LocalStorageBackend(current_app.config["STORAGE_LOCAL_PATH"])
    raise StorageError(f"Unsupported storage backend: {backend_name}")
