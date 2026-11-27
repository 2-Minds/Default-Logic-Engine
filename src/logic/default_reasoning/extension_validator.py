from src.models.theory import DefaultTheory
from src.models.extension import Extension
from src.models.formulas import Negation

from src.logic.logical_entailment import LogicalEntailment
from src.logic.default_reasoning.gamma import _compute_gamma
from src.logic.default_reasoning.grounding import ground_theory
from src.logic.first_order.term_universe import TermUniverse
from src.logic.consistency import check_consistency
from src.logic.reasoning_result import ValidationResult


# Validate a candidate extension and return the result of each check.
def validate_extension(
    theory,
    candidate_extension,
    reasoning=None,
    term_universe=None,
    max_grounding_depth=1
) -> ValidationResult:

    if reasoning is None:
        reasoning = LogicalEntailment()

    _validate_inputs(theory, candidate_extension, reasoning)

    passed = []
    failed = []
    inconclusive = []
    warnings = []

    # Check if the candidate contains all facts of the theory.
    inclusion = check_theory_inclusion(
        theory,
        candidate_extension,
        reasoning=reasoning
    )

    if inclusion is True:
        passed.append("Theory inclusion (W ⊆ Th(E))")
    elif inclusion is False:
        failed.append("Theory inclusion (W ⊆ Th(E))")
    else:
        inconclusive.append("Theory inclusion (W ⊆ Th(E))")

    # Check if the candidate is closed under applicable defaults.
    closure = check_default_closure(
        theory,
        candidate_extension,
        reasoning=reasoning,
        term_universe=term_universe,
        max_grounding_depth=max_grounding_depth
    )

    if closure is True:
        passed.append("Default rule closure")
    elif closure is False:
        failed.append("Default rule closure")
    else:
        inconclusive.append("Default rule closure")

    # Check classical consistency (used as a diagnostic).
    consistency = check_extension_consistency(
        candidate_extension,
        reasoning=reasoning
    )

    if consistency is True:
        passed.append("Classical consistency")

    elif consistency is False:
        warnings.append(
            "The candidate extension is classically inconsistent. "
            "Its validity must be determined by the Reiter "
            "fixed-point condition."
        )

    else:
        inconclusive.append("Classical consistency")

    # Check the Reiter fixed-point condition.
    fixed_point = check_fixed_point(
        theory,
        candidate_extension,
        reasoning=reasoning,
        term_universe=term_universe,
        max_grounding_depth=max_grounding_depth
    )

    if fixed_point is True:
        passed.append("Reiter fixed-point condition (Th(E) = Th(Γ(E)))")

    elif fixed_point is False:
        failed.append("Reiter fixed-point condition (Th(E) = Th(Γ(E)))")

    else:
        inconclusive.append("Reiter fixed-point condition")

    #Determine the overall validation result.
    if failed:
        is_valid = False
        message = (
            f"Invalid extension: failed {', '.join(failed)}."
        )

    elif inconclusive:
        is_valid = None
        message = (
            "Validation inconclusive: search limit reached "
            f"during {', '.join(inconclusive)}."
        )

    else:
        is_valid = True
        message = "Valid Reiter extension: all required conditions passed."

    return ValidationResult(
        is_valid=is_valid,
        message=message,
        passed_checks=tuple(passed),
        failed_checks=tuple(failed),
        inconclusive_checks=tuple(inconclusive),
        warnings=tuple(warnings)
    )

# check if the candidate is a valid extension
def is_extension(theory,candidate_extension,reasoning=None,term_universe=None,max_grounding_depth=1) -> bool:

    result = validate_extension(
        theory,
        candidate_extension,
        reasoning=reasoning,
        term_universe=term_universe,
        max_grounding_depth=max_grounding_depth
    )
    # if the validation result is inconclusive(raise error)
    if result.is_valid is None:
        raise RuntimeError(result.message)

    return result.is_valid

# Internal Helper Functions

# Check that the received objects have the correct types and methods.
def _validate_inputs(theory, candidate_extension, reasoning):

    if not isinstance(theory, DefaultTheory):
        raise TypeError("theory must be a DefaultTheory")

    if not isinstance(candidate_extension, Extension):
        raise TypeError("candidate_extension must be an Extension")

    if not callable(getattr(reasoning, "entails", None)):
        raise TypeError("reasoning must provide an entails() method")

    if not callable(getattr(reasoning, "is_satisfiable", None)):
        raise TypeError(
            "reasoning must provide an is_satisfiable() method"
        )


# Prepare the theory by grounding it if it contains non-ground defaults.
def _prepare_theory(theory, term_universe, max_grounding_depth):

    if (
        isinstance(max_grounding_depth, bool)
        or not isinstance(max_grounding_depth, int)
    ):
        raise TypeError("max_grounding_depth must be an integer")

    if max_grounding_depth < 0:
        raise ValueError("max_grounding_depth cannot be negative")

    # Check if at least one default contains variables.
    has_non_ground_default = any(
        not default.is_ground()
        for default in theory.get_defaults()
    )

    if not has_non_ground_default:
        return theory

    # Build a term universe automatically if none was provided.
    if term_universe is None:
        term_universe = TermUniverse()
        term_universe.build(theory)

    return ground_theory(
        theory,
        term_universe,
        max_grounding_depth
    )


# Check whether the last proof search reached its limit.
def _is_search_limit(reasoning):

    proof_search = getattr(reasoning, "proof_search", None)

    if proof_search is None:
        return False

    status = getattr(proof_search, "search_status", None)

    return (
        status == "LIMIT_REACHED"
        or getattr(status, "name", None) == "LIMIT_REACHED"
    )


# Check whether a formula is entailed, while handling search limits.
def _safe_entails(reasoning, formulas, formula):

    # A formula already present in the set is directly entailed.
    if formula in formulas:
        return True

    try:
        return reasoning.entails(
            DefaultTheory(facts=formulas),
            formula
        )
    except RuntimeError:
        if _is_search_limit(reasoning):
            return None
        raise


# Check whether two formula sets have the same logical consequences.
def _safe_same_theory(reasoning, first, second):

    saw_inconclusive = False

    # Check whether every formula in the first set follows from the second.
    for formula in first:
        status = _safe_entails(reasoning, second, formula)
        if status is False:
            return False
        if status is None:
            saw_inconclusive = True

    # Check the opposite direction as well.
    for formula in second:
        status = _safe_entails(reasoning, first, formula)
        if status is False:
            return False
        if status is None:
            saw_inconclusive = True

    if saw_inconclusive:
        return None

    return True


# Check whether every fact in the theory is entailed by the candidate.
def check_theory_inclusion(theory, candidate_extension, reasoning=None):

    if reasoning is None:
        reasoning = LogicalEntailment()

    _validate_inputs(theory, candidate_extension, reasoning)

    candidate_formulas = candidate_extension.get_formulas()
    saw_inconclusive = False

    for fact in theory.get_facts():
        status = _safe_entails(reasoning, candidate_formulas, fact)

        if status is False:
            return False
        if status is None:
            saw_inconclusive = True

    return None if saw_inconclusive else True


# Check whether all applicable defaults have their conclusions in the candidate.
def check_default_closure(
    theory,
    candidate_extension,
    reasoning=None,
    term_universe=None,
    max_grounding_depth=1
):

    if reasoning is None:
        reasoning = LogicalEntailment()

    _validate_inputs(theory, candidate_extension, reasoning)

    prepared_theory = _prepare_theory(
        theory,
        term_universe,
        max_grounding_depth
    )

    candidate_formulas = candidate_extension.get_formulas()
    saw_inconclusive = False

    for default in prepared_theory.get_defaults():

        # Check whether the prerequisite is entailed.
        prereq_status = _safe_entails(
            reasoning,
            candidate_formulas,
            default.prerequisite
        )

        if prereq_status is False:
            continue
        if prereq_status is None:
            saw_inconclusive = True
            continue

        # Check that none of the justifications is contradicted.
        justifications_ok = True
        just_inconclusive = False

        for justification in default.justifications:
            neg_just_status = _safe_entails(
                reasoning,
                candidate_formulas,
                Negation(justification)
            )

            if neg_just_status is True:
                justifications_ok = False
                break
            if neg_just_status is None:
                just_inconclusive = True

        if not justifications_ok:
            continue
        if just_inconclusive:
            saw_inconclusive = True
            continue

        # If the default is applicable, its conclusion must be entailed.
        conc_status = _safe_entails(
            reasoning,
            candidate_formulas,
            default.conclusion
        )

        if conc_status is False:
            return False
        if conc_status is None:
            saw_inconclusive = True

    return None if saw_inconclusive else True


# Check whether the candidate extension is classically consistent.
def check_extension_consistency(candidate_extension, reasoning=None):

    if not isinstance(candidate_extension, Extension):
        raise TypeError("candidate_extension must be an Extension")

    if reasoning is None:
        reasoning = LogicalEntailment()

    result = check_consistency(
        candidate_extension.get_formulas(),
        reasoning=reasoning
    )

    return result.is_consistent


# Check whether the candidate satisfies the Reiter fixed-point condition.
def check_fixed_point(theory,candidate_extension,reasoning=None,term_universe=None,max_grounding_depth=1):

    if reasoning is None:
        reasoning = LogicalEntailment()

    _validate_inputs(theory, candidate_extension, reasoning)

    prepared_theory = _prepare_theory(
        theory,
        term_universe,
        max_grounding_depth
    )

    candidate_formulas = candidate_extension.get_formulas()

    try:
        # Compute Gamma(E) using the candidate extension.
        gamma_formulas, _, _ = _compute_gamma(
            prepared_theory,
            candidate_formulas,
            reasoning
        )

    except RuntimeError:
        if _is_search_limit(reasoning):
            return None
        raise

    # Compare the logical consequences of E and Gamma(E).
    return _safe_same_theory(
        reasoning,
        candidate_formulas,
        gamma_formulas
    )

