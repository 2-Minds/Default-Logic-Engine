
from dataclasses import dataclass
from enum import Enum
import math

from src.models.formulas import Formula,PredicateOrProposition
from src.models.extension import Extension


@dataclass(frozen=True)
class ProofResult:
    success: bool | None
    goal: Formula
    proof_steps: tuple
    message: str

    def __post_init__(self):
        if self.success is not None and not isinstance(self.success, bool):
            raise TypeError("success must be True, False, or None")

        if not isinstance(self.goal, Formula):
            raise TypeError("goal must be a Formula")

        try:
            proof_steps = tuple(self.proof_steps)
        except TypeError:
            raise TypeError("proof_steps must be iterable")

        if not isinstance(self.message, str):
            raise TypeError("message must be a string")

        object.__setattr__(self, "proof_steps", proof_steps)


@dataclass(frozen=True)
class ReasoningResult:
    extensions: tuple
    execution_time: float
    message: str

    def __post_init__(self):
        try:
            extensions = tuple(self.extensions)
        except TypeError:
            raise TypeError("extensions must be iterable")

        for extension in extensions:
            if not isinstance(extension, Extension):
                raise TypeError("Every item must be an Extension")

        if (
            isinstance(self.execution_time, bool)
            or not isinstance(self.execution_time, (int, float))
        ):
            raise TypeError("execution_time must be a number")

        if not math.isfinite(self.execution_time):
            raise ValueError("execution_time must be finite")

        if self.execution_time < 0:
            raise ValueError("execution_time cannot be negative")

        if not isinstance(self.message, str):
            raise TypeError("message must be a string")

        object.__setattr__(self, "extensions", extensions)

    @property
    def extension_count(self):
        return len(self.extensions)

    @property
    def has_extensions(self):
        return len(self.extensions) > 0


class ConsequenceClassification(Enum):
    SKEPTICAL = "SKEPTICAL"
    CREDULOUS = "CREDULOUS"
    REJECTED = "REJECTED"
    NO_EXTENSIONS = "NO_EXTENSIONS"


@dataclass(frozen=True)
class ConsequenceResult:
    formula: Formula
    classification: ConsequenceClassification
    supporting_extensions: tuple
    rejecting_extensions: tuple

    def __post_init__(self):
        if not isinstance(self.formula, Formula):
            raise TypeError("formula must be a Formula")

        if not isinstance(self.classification, ConsequenceClassification):
            raise TypeError(
                "classification must be a ConsequenceClassification"
            )

        try:
            supporting = tuple(self.supporting_extensions)
        except TypeError:
            raise TypeError("supporting_extensions must be iterable")

        try:
            rejecting = tuple(self.rejecting_extensions)
        except TypeError:
            raise TypeError("rejecting_extensions must be iterable")

        for extension in supporting:
            if not isinstance(extension, Extension):
                raise TypeError(
                    "Every supporting item must be an Extension"
                )

        for extension in rejecting:
            if not isinstance(extension, Extension):
                raise TypeError(
                    "Every rejecting item must be an Extension"
                )

        object.__setattr__(self, "supporting_extensions", supporting)
        object.__setattr__(self, "rejecting_extensions", rejecting)


@dataclass(frozen=True)
class ConsistencyResult:
    is_consistent: bool | None
    contradiction: tuple | None
    message: str

    def __post_init__(self):
        if self.is_consistent is not None and not isinstance(
            self.is_consistent, bool
        ):
            raise TypeError(
                "is_consistent must be True, False, or None"
            )

        if not isinstance(self.message, str):
            raise TypeError("message must be a string")

        if self.contradiction is not None:
            try:
                contradiction = tuple(self.contradiction)
            except TypeError:
                raise TypeError(
                    "contradiction must be iterable or None"
                )

            object.__setattr__(self, "contradiction", contradiction)

