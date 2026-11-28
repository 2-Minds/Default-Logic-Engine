import os
import json
from datetime import datetime

from src.storage.theory_history import TheoryVersion
from src.storage.theory_serializer import TheorySerializer

# Save and load theory versions from disk
class HistoryRepository:
    def __init__(self, storage_dir="storage/history", serializer=None):
        self.storage_dir = storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)
        self.serializer = serializer if serializer is not None else TheorySerializer()

    # Write a version to a file
    def save_version(self, version):
        if not isinstance(version, TheoryVersion):
            raise TypeError("version must be of type TheoryVersion")
        snapshot = version.get_snapshot()
        data = {
            "version_id": snapshot["version_id"],
            "theory_id": snapshot["theory_id"],
            "created_at": snapshot["created_at"].isoformat(),
            "timestamp": snapshot["timestamp"].isoformat(),
            "theory":  self.serializer.serialize_theory(snapshot["theory"]),
            "interpretations": {
                name: self.serializer.serialize_interpretation(interpretation).hex()
                for name, interpretation in snapshot["interpretations"].items()
            },
            "extensions": [
                self.serializer.serialize_extension(extension)
                for extension in snapshot["extensions"]
            ],
            "traces": [
                self.serializer.serialize_extension_trace(trace)
                for trace in snapshot["traces"]
            ]
        }

        filename = f"{version.theory_id}_{version.version_id}.json"
        filepath = os.path.join(self.storage_dir, filename)
        with open(filepath, "x", encoding="utf-8") as file:
            json.dump(data, file, indent=4)
        return filepath

    # Load one version by id
    def get_version(self, version_id):
        if not isinstance(version_id, str) or not version_id.strip():
            raise ValueError("Version ID cannot be empty")
        for filename in os.listdir(self.storage_dir):
            if filename.endswith(f"_{version_id}.json"):
                filepath = os.path.join(self.storage_dir, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as file:
                        return self.deserialize_version(json.load(file))
                except json.JSONDecodeError:
                    raise ValueError(f"Version file '{filename}' contains invalid JSON.")
        raise FileNotFoundError(f"Version '{version_id}' does not exist")

    # List all versions of one theory
    def get_theory_history(self, theory_id):
        if not isinstance(theory_id, str) or not theory_id.strip():
            raise ValueError("Theory ID cannot be empty")
        prefix = f"{theory_id}_"
        versions = []
        for filename in os.listdir(self.storage_dir):
            if filename.startswith(prefix) and filename.endswith(".json"):
                filepath = os.path.join(self.storage_dir, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as file:
                        versions.append(self.deserialize_version(json.load(file)))
                except json.JSONDecodeError:
                    raise ValueError(f"Version file '{filename}' contains invalid JSON.")
        return sorted(versions, key=lambda version: version.timestamp)

    # List the versions of all theories
    def get_all_history(self):
        versions = []
        for filename in os.listdir(self.storage_dir):
            if filename.endswith(".json"):
                filepath = os.path.join(self.storage_dir, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as file:
                        versions.append(self.deserialize_version(json.load(file)))
                except json.JSONDecodeError:
                    raise ValueError(f"Version file '{filename}' contains invalid JSON.")
        return sorted(versions, key=lambda version: version.timestamp)

    # Delete a version file
    def delete_version(self, version_id):
        if not isinstance(version_id, str) or not version_id.strip():
            raise ValueError("Version ID cannot be empty")

        for filename in os.listdir(self.storage_dir):
            if filename.endswith(f"_{version_id}.json"):
                filepath = os.path.join(self.storage_dir, filename)
                os.remove(filepath)
                return
        raise FileNotFoundError(f"Version '{version_id}' does not exist")

    # Rebuild a version from saved data
    def deserialize_version(self, data):
        if not isinstance(data, dict):
            raise TypeError("Version data must be a dictionary")

        theory = self.serializer.deserialize_theory(data["theory"])
        if theory.id != data["theory_id"]:
            raise ValueError("Theory ID mismatch in version data")
        interpretations = {
            name: self.serializer.deserialize_interpretation(bytes.fromhex(serialized))
            for name, serialized in data.get("interpretations", {}).items()
        }
        extensions = [
            self.serializer.deserialize_extension(extension)
            for extension in data.get("extensions", [])
        ]
        traces = [
            self.serializer.deserialize_extension_trace(trace)
            for trace in data.get("traces", [])
        ]
        version = TheoryVersion(
            theory_id=data["theory_id"],
            theory=theory,
            created_at=datetime.fromisoformat(data["created_at"]),
            interpretations=interpretations,
            extensions=extensions,
            traces=traces
        )
        version.version_id = data["version_id"]
        version.timestamp = datetime.fromisoformat(data["timestamp"])

        return version

    # Return a saved version to restore
    def restore_version(self, version_id):
        return #after services