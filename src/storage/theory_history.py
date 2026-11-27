import uuid
from datetime import datetime
import copy

from src.models.theory import DefaultTheory

class TheoryVersion:

    def __init__(self, theory_id, theory, created_at, domain = None, interpretations=None, extensions=None, traces=None):
        if not isinstance(created_at, datetime):
            raise TypeError("created_at must be a datetime object")
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(theory_id, str) or not theory_id:
            raise ValueError("theory_id must be a non-empty string")
        self.version_id = str(uuid.uuid4())
        self.theory_id = theory_id
        self.created_at = created_at
        self.timestamp = datetime.now()
        self.theory = copy.deepcopy(theory)
        self.domain = copy.deepcopy(set() if domain is None else domain)
        self.interpretations = copy.deepcopy({} if interpretations is None else interpretations)
        self.extensions = copy.deepcopy([] if extensions is None else extensions)
        self.traces = copy.deepcopy([] if traces is None else traces)

    @classmethod
    def create(cls, theory_id, theory, created_at, domain=None,
               interpretations=None, extensions=None, traces=None):
        return cls(
            theory_id,
            theory,
            created_at,
            domain,
            interpretations,
            extensions,
            traces
        )

    def get_metadata(self):
        return {
            "version_id": self.version_id,
            "theory_id": self.theory_id,
            "created_at": self.created_at,
            "timestamp": self.timestamp,
        }

    def get_snapshot(self):
        return {
            "version_id": self.version_id,
            "theory_id": self.theory_id,
            "created_at": self.created_at,
            "timestamp": self.timestamp,
            "domain": copy.deepcopy(self.domain),
            "theory": copy.deepcopy(self.theory),
            "interpretations": copy.deepcopy(self.interpretations),
            "extensions": copy.deepcopy(self.extensions),
            "traces": copy.deepcopy(self.traces)
        }