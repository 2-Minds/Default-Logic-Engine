from src.models.formulas import Formula
from src.models.theory import DefaultTheory
from src.models.extension import Extension
from src.logic.logical_entailment import LogicalEntailment
from src.logic.reasoning_result import ConsistencyResult


#Validate and normalize a collection of formulas
def _validate_formulas(formulas):

    if isinstance(formulas, Formula):
        raise TypeError(
            "formulas must be an iterable of Formula objects"
        )

    try:
        formulas = tuple(formulas)
    except TypeError:
        raise TypeError("formulas must be iterable")

    for formula in formulas:
        if not isinstance(formula, Formula):
            raise TypeError("Every item must be a Formula")

    return formulas

#Check consistency and return a structured result
def check_consistency(formulas, reasoning=None) -> ConsistencyResult:

    formulas = _validate_formulas(formulas)

    if reasoning is None:
        reasoning = LogicalEntailment()

    if not callable(getattr(reasoning, "is_satisfiable", None)):
        raise TypeError(
            "reasoning must provide an is_satisfiable() method"
        )

    try:
        satisfiable = reasoning.is_satisfiable(formulas)

    except RuntimeError as exc:
        proof_search = getattr(reasoning, "proof_search", None)
        status = getattr(proof_search, "search_status", None)

        # Only treat a search limit as an inconclusive result.
        if (
            status == "LIMIT_REACHED"
            or getattr(status, "name", None) == "LIMIT_REACHED"
        ):
            return ConsistencyResult(
                is_consistent=None,
                contradiction=None,
                message=str(exc)
            )
        raise

    if satisfiable:
        return ConsistencyResult(
            is_consistent=True,
            contradiction=None,
            message="The formulas are classically consistent."
        )

    proof_trace = tuple(
        reasoning.proof_search.get_proof_trace()
    )

    return ConsistencyResult(
        is_consistent=False,
        contradiction=proof_trace,
        message="Contradiction found: the formulas are inconsistent."
    )

#Return whether the formulas are consistent
def is_consistent(formulas, reasoning=None) -> bool:

    result = check_consistency(formulas, reasoning=reasoning)

    if result.is_consistent is None:
        raise RuntimeError(result.message)

    return result.is_consistent

#Return the proof trace if a contradiction is found.
def find_contradiction(formulas, reasoning=None):

    result = check_consistency(formulas, reasoning=reasoning)

    if result.is_consistent is None:
        #Raise RuntimeError if the search is inconclusive
        raise RuntimeError(result.message)
    #Return None if the formulas are consistent
    return result.contradiction

#Check the classical consistency of a theory's facts
def check_theory_consistency(theory, reasoning=None) -> bool:

    if not isinstance(theory, DefaultTheory):
        raise TypeError("theory must be a DefaultTheory")

    return is_consistent(theory.get_facts(), reasoning=reasoning)

#Check the consistency of an extension's formulas
def check_extension_consistency(extension, reasoning=None) -> bool:
    
    if not isinstance(extension, Extension):
        raise TypeError("extension must be an Extension")

    return is_consistent(extension.get_formulas(), reasoning=reasoning)
