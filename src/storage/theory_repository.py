import json
import os
from datetime import datetime

from src.storage.theory_serializer import TheorySerializer

# Save and load theories as files
class TheoryRepository:

    def __init__(self, storage_dir="storage/saved_theories", serializer=None):
        if serializer is None:
            serializer = TheorySerializer()
        self.serializer = serializer
        self.storage_dir = storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)

    # Build the full path of a saved theory
    def _get_filepath(self, filename):
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Filename cannot be empty.")
        if filename in (".", ".."):
            raise ValueError("Invalid filename.")
        if os.path.basename(filename) != filename:
            raise ValueError("Only filenames are allowed.")
        _, extension = os.path.splitext(filename)
        if extension and extension.lower() != ".json":
            raise ValueError("File must have a .json extension.")
        if not extension:
            filename += ".json"
        return os.path.join(self.storage_dir, filename)

    # Save a theory to a file
    def save_theory(
        self,
        theory,
        created_at,
        filepath,
        interpretations=None,
        extensions=None,
        traces=None
    ):
        filepath = self._get_filepath(filepath)
        data = {
            "theory": self.serializer.serialize_theory(theory),
            "created_at": created_at.isoformat(),
            "interpretations": {
                name: self.serializer.serialize_interpretation(interpretation).hex()
                for name, interpretation in (interpretations or {}).items()
            },
            "extensions": [
                self.serializer.serialize_extension(extension)
                for extension in (extensions or [])
            ],
            "traces": [
                self.serializer.serialize_extension_trace(trace)
                for trace in (traces or [])
            ]
        }

        try:
            with open(filepath, "x", encoding="utf-8") as file:
                json.dump(data, file, indent=4)
        except FileExistsError:
            raise FileExistsError(f"Theory file '{filepath}' already exists.")

    # Load a theory from a file
    def load_theory(self, filepath):
        filepath = self._get_filepath(filepath)

        try:
            with open(filepath, "r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Theory file '{filepath}' does not exist."
            )
        except json.JSONDecodeError:
            raise ValueError(f"Theory file '{filepath}' contains invalid JSON.")

        theory = self.serializer.deserialize_theory(data["theory"])

        created_at = datetime.fromisoformat(data["created_at"])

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

        return theory, created_at, interpretations, extensions, traces

    # Delete a saved theory
    def delete_theory(self, filepath):
        filepath = self._get_filepath(filepath)

        try:
            os.remove(filepath)
        except FileNotFoundError:
            raise FileNotFoundError(f"Theory file '{filepath}' does not exist.")

    # List the saved theories
    def list_saved_theories(self):
        return [f for f in os.listdir(self.storage_dir)
            if f.lower().endswith(".json")]

    # Check if a saved theory exists
    def theory_exists(self, filepath):
        return os.path.isfile(self._get_filepath(filepath))
