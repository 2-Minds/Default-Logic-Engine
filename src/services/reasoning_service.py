import time

from src.models.theory import DefaultTheory
from src.logic.default_reasoning.extension_generator import generate_extensions_with_traces
from src.logic.reasoning_result import ReasoningResult
from src.logic.consistency import check_theory_consistency
from src.logic.default_reasoning.extension_validator import validate_extension
from src.logic.logical_entailment import LogicalEntailment
from src.logic.default_reasoning.consequence_checker import is_credulously_entailed, is_skeptically_entailed
from src.logic.inference.proof_search import  ProofSearch

# Run the reasoning operations on a theory
class ReasoningService:
    def __init__(self,max_iterations=300, max_generated_clauses=1500, time_limit_seconds=1.5):
        self._last_results = {}
        self.reasoning = LogicalEntailment(
            proof_search=ProofSearch(
                max_iterations=max_iterations,
                max_generated_clauses=max_generated_clauses,
                time_limit_seconds=time_limit_seconds
            )
        )

    # Check the consistency of the theory facts
    def check_consistency(self, theory):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        return check_theory_consistency(theory.get_facts(), reasoning=self.reasoning)


    # Compute the extensions of the theory
    def calculate_extensions(self, theory):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        start = time.perf_counter()
        results = generate_extensions_with_traces(theory,reasoning=self.reasoning)
        extensions = tuple(extension for extension, _ in results)
        traces = tuple(trace for _, trace in results)
        execution_time = time.perf_counter() - start
        message = (
            "Extensions successfully calculated."
            if extensions
            else "No extensions found."
        )
        result = ReasoningResult(
            extensions=extensions,
            execution_time=execution_time,
            message=message,
            traces=traces
        )
        self._last_results[theory.id] = result
        return result

    # Check that extensions are valid
    def validate_extensions(self, theory, extensions):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(extensions, (list, tuple, set)):
            raise TypeError("Extensions must be a collection")
        return [validate_extension(theory, extension,reasoning=self.reasoning) 
                for extension in extensions]

    # Check classical entailment of a formula
    def check_classical_entailment(self, theory, formula):
        return self.reasoning.entails_with_proof(theory, formula)

    # Check whether the formula holds in some extension
    def check_credulous_consequence(self, extensions, formula):
        return is_credulously_entailed(formula, extensions)

    # Check whether the formula holds in every extension
    def check_skeptical_consequence(self, extensions, formula):
        return is_skeptically_entailed(formula, extensions)

    # Build a readable explanation of the result
    def explain_reasoning(self, result):
        if not isinstance(result, ReasoningResult):
            raise TypeError("Expected a ReasoningResult object")
        return (
            f"{result.message}\n"
            f"Number of extensions: {result.extension_count}\n"
            f"Execution time: {result.execution_time:.4f} seconds"
        )

    def get_extension_traces(self, result):
        if not isinstance(result, ReasoningResult):
            raise TypeError("Expected a ReasoningResult object")
        return result.traces

    def invalidate_result(self, theory):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        self._last_results.pop(theory.id, None)

    def get_last_result(self, theory):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        return self._last_results.get(theory.id)
