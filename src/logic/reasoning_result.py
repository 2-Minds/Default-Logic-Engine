
from dataclasses import dataclass
from enum import Enum
import math

from src.models.formulas import Formula,PredicateOrProposition
from src.models.extension import Extension
from src.models.default_rule import DefaultRule 

# Outcome of a proof search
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


# Outcome of computing the extensions of a theory
@dataclass(frozen=True)
class ReasoningResult:
    extensions: tuple
    execution_time: float
    message: str
    traces: tuple = ()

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

        try:
            traces = tuple(self.traces)
        except TypeError:
            raise TypeError("traces must be iterable")

        for trace in traces:
            if not isinstance(trace, ExtensionTrace):
                raise TypeError("traces must contain ExtensionTrace objects")

        object.__setattr__(self, "extensions", extensions)
        object.__setattr__(self, "traces", traces)

    @property
    def extension_count(self):
        return len(self.extensions)

    @property
    def has_extensions(self):
        return len(self.extensions) > 0


# How a formula relates to the extensions
class ConsequenceClassification(Enum):
    SKEPTICAL = "SKEPTICAL"
    CREDULOUS = "CREDULOUS"
    REJECTED = "REJECTED"
    NO_EXTENSIONS = "NO_EXTENSIONS"


# Classification of a formula with its supporting and rejecting extensions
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


# Outcome of a consistency check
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

# One iteration step in building an extension
@dataclass(frozen=True)
class ExtensionIterationTrace:
    iteration: int
    applied_defaults: tuple
    new_consequences: tuple
    intermediate_set: frozenset

    def __post_init__(self):
        if isinstance(self.iteration, bool) or not isinstance(self.iteration, int) or self.iteration <= 0:
            raise ValueError("iteration must be a positive integer")

        applied = tuple(self.applied_defaults)
        for default in applied:
            if not isinstance(default, DefaultRule):
                raise TypeError("applied_defaults must contain DefaultRule objects")

        consequences = tuple(self.new_consequences)
        for formula in consequences:
            if not isinstance(formula, Formula):
                raise TypeError("new_consequences must contain Formula objects")

        intermediate = frozenset(self.intermediate_set)
        for formula in intermediate:
            if not isinstance(formula, Formula):
                raise TypeError("intermediate_set must contain Formula objects")

        object.__setattr__(self, "applied_defaults", applied)
        object.__setattr__(self, "new_consequences", consequences)
        object.__setattr__(self, "intermediate_set", intermediate)


# Full trace of how an extension was built
@dataclass(frozen=True)
class ExtensionTrace:
    initial_facts: frozenset
    iterations: tuple
    final_extension: Extension

    def __post_init__(self):
        facts = frozenset(self.initial_facts)
        for formula in facts:
            if not isinstance(formula, Formula):
                raise TypeError("initial_facts must contain Formula objects")

        iters = tuple(self.iterations)
        for step in iters:
            if not isinstance(step, ExtensionIterationTrace):
                raise TypeError("iterations must contain ExtensionIterationTrace objects")

        if not isinstance(self.final_extension, Extension):
            raise TypeError("final_extension must be an Extension")

        object.__setattr__(self, "initial_facts", facts)
        object.__setattr__(self, "iterations", iters)



# Outcome of validating an extension
@dataclass(frozen=True)
class ValidationResult:
    is_valid: bool | None
    message: str
    passed_checks: tuple = ()
    failed_checks: tuple = ()
    inconclusive_checks: tuple = ()
    warnings: tuple = ()

    def __post_init__(self):
        if self.is_valid is not None and not isinstance(self.is_valid, bool):
            raise TypeError("is_valid must be True, False, or None")

        if not isinstance(self.message, str):
            raise TypeError("message must be a string")

        for attribute in (
            "passed_checks",
            "failed_checks",
            "inconclusive_checks",
            "warnings"
        ):
            try:
                values = tuple(getattr(self, attribute))
            except TypeError:
                raise TypeError(f"{attribute} must be iterable")

            if not all(isinstance(value, str) for value in values):
                raise TypeError(f"{attribute} must contain strings")

            object.__setattr__(self, attribute, values)
