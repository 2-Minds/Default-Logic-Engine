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


if __name__ == "__main__":
    from src.models.terms import Variable, Constant, FunctionTerm
    from src.models.formulas import (
        PredicateOrProposition,
        Negation,
        Implication,
        ForAll,
        Truth
    )
    from src.models.default_rule import DefaultRule
    from src.logic.inference.proof_search import ProofSearch

    tweety = Constant("Tweety")
    nixon = Constant("Nixon")
    a = Constant("a")
    x = Variable("x")

    bird = PredicateOrProposition("Bird", [tweety])
    flies = PredicateOrProposition("Flies", [tweety])
    animal = PredicateOrProposition("Animal", [tweety])
    not_flies = Negation(flies)

    default_flies = DefaultRule(
        prerequisite=bird,
        justifications=[flies],
        conclusion=flies
    )
    theory = DefaultTheory(facts=[bird], defaults=[default_flies])

    # =========================================================
    # SECTION 1: VALID EXTENSIONS & LOGICAL EQUIVALENCE
    # =========================================================

    # TEST 1: Standard valid extension (Bird(Tweety) + Flies(Tweety))
    valid_ext = Extension(formulas=[bird, flies], applied_defaults=[default_flies])
    res1 = validate_extension(theory, valid_ext)
    assert res1.is_valid is True
    assert len(res1.failed_checks) == 0
    assert len(res1.inconclusive_checks) == 0
    assert is_extension(theory, valid_ext) is True
    print("TEST 1 PASSED: Standard valid extension")

    # TEST 2: Valid extension with logically implied fact instead of literal fact
    # W = {Bird(Tweety)}, Candidate = {Bird(Tweety) & Flies(Tweety)} (logically equivalent!)
    implied_theory = DefaultTheory(
        facts=[bird, Implication(bird, animal)],
        defaults=[default_flies]
    )
    equiv_ext = Extension(formulas=[bird, animal, flies])
    res2 = validate_extension(implied_theory, equiv_ext)
    assert res2.is_valid is True
    assert check_theory_inclusion(implied_theory, equiv_ext) is True
    print("TEST 2 PASSED: Valid extension with logical closure inclusion")

    # TEST 3: Non-ground default rule automatically grounded during validation
    open_default = DefaultRule(
        prerequisite=PredicateOrProposition("Bird", [x]),
        justifications=[PredicateOrProposition("Flies", [x])],
        conclusion=PredicateOrProposition("Flies", [x])
    )
    open_theory = DefaultTheory(facts=[bird], defaults=[open_default])
    res3 = validate_extension(open_theory, valid_ext)
    assert res3.is_valid is True
    assert is_extension(open_theory, valid_ext) is True
    print("TEST 3 PASSED: Non-ground default validation")

    # TEST 4: Multiple Extensions (Nixon Diamond) — both branches validate independently
    quaker_n = PredicateOrProposition("Quaker", [nixon])
    repub_n = PredicateOrProposition("Republican", [nixon])
    pacifist_n = PredicateOrProposition("Pacifist", [nixon])
    not_pacifist_n = Negation(pacifist_n)

    nixon_theory = DefaultTheory(
        facts=[quaker_n, repub_n],
        defaults=[
            DefaultRule(prerequisite=quaker_n, justifications=[pacifist_n], conclusion=pacifist_n),
            DefaultRule(prerequisite=repub_n, justifications=[not_pacifist_n], conclusion=not_pacifist_n)
        ]
    )
    ext_pacifist = Extension(formulas=[quaker_n, repub_n, pacifist_n])
    ext_hawk = Extension(formulas=[quaker_n, repub_n, not_pacifist_n])
    ext_both = Extension(formulas=[quaker_n, repub_n, pacifist_n, not_pacifist_n])

    assert is_extension(nixon_theory, ext_pacifist) is True
    assert is_extension(nixon_theory, ext_hawk) is True
    assert is_extension(nixon_theory, ext_both) is False
    print("TEST 4 PASSED: Nixon Diamond valid vs invalid branches")

    # =========================================================
    # SECTION 2: INVALID EXTENSIONS & SPECIFIC FAILURE REASONS
    # =========================================================

    # TEST 5: Missing theory fact W (Flies(Tweety) without Bird(Tweety))
    missing_fact_ext = Extension(formulas=[flies])
    res5 = validate_extension(theory, missing_fact_ext)
    assert res5.is_valid is False
    assert check_theory_inclusion(theory, missing_fact_ext) is False
    assert "Theory inclusion (W ⊆ Th(E))" in res5.failed_checks
    print("TEST 5 PASSED: Missing theory fact detected")

    # TEST 6: Incomplete extension (missing applicable default conclusion)
    incomplete_ext = Extension(formulas=[bird])
    res6 = validate_extension(theory, incomplete_ext)
    assert res6.is_valid is False
    assert check_default_closure(theory, incomplete_ext) is False
    assert "Default rule closure" in res6.failed_checks
    print("TEST 6 PASSED: Incomplete default closure detected")

    # TEST 7: Ungrounded extra formula not supported by W or defaults
    extra_formula_ext = Extension(formulas=[bird, flies, animal])
    res7 = validate_extension(theory, extra_formula_ext)
    assert res7.is_valid is False
    assert check_default_closure(theory, extra_formula_ext) is True  # Closed, but NOT minimal fixed point!
    assert check_fixed_point(theory, extra_formula_ext) is False
    assert "Reiter fixed-point condition (Th(E) = Th(Γ(E)))" in res7.failed_checks
    print("TEST 7 PASSED: Non-minimal candidate rejected by fixed-point check")

    # TEST 8: Self-defeating default (True : P / ~P) rejects {~P}
    p = PredicateOrProposition("P", [])
    not_p = Negation(p)
    paradox_theory = DefaultTheory(
        facts=[],
        defaults=[DefaultRule(prerequisite=Truth(), justifications=[p], conclusion=not_p)]
    )
    bad_paradox_ext = Extension(formulas=[not_p])
    res8 = validate_extension(paradox_theory, bad_paradox_ext)
    assert res8.is_valid is False
    assert is_extension(paradox_theory, bad_paradox_ext) is False
    print("TEST 8 PASSED: Self-defeating default candidate rejected")

    # =========================================================
    # SECTION 3: CONSISTENCY & INCONSISTENT WORLD W
    # =========================================================

    # TEST 9: Inconsistent candidate emits diagnostic warning
    inconsistent_ext = Extension(formulas=[bird, flies, not_flies])
    assert check_extension_consistency(inconsistent_ext) is False
    res9 = validate_extension(theory, inconsistent_ext)
    assert res9.is_valid is False
    assert len(res9.warnings) > 0
    print("TEST 9 PASSED: Inconsistent extension warning emitted")

    # TEST 10: Inconsistent base theory W has Th(W) as its unique extension
    inconsistent_theory = DefaultTheory(facts=[bird, Negation(bird)], defaults=[default_flies])
    inconsistent_base_ext = Extension(formulas=[bird, Negation(bird)])
    res10 = validate_extension(inconsistent_theory, inconsistent_base_ext)
    assert res10.is_valid is True
    assert len(res10.warnings) > 0
    print("TEST 10 PASSED: Inconsistent base theory W validated with warning")

    # =========================================================
    # SECTION 4: SEARCH LIMITS (INCONCLUSIVE / RUNTIME ERROR)
    # =========================================================

    # TEST 11: Search limit reached returns is_valid=None and raises RuntimeError in is_extension
    infinite_facts = [
        PredicateOrProposition("P", [a]),
        ForAll([x], Implication(
            PredicateOrProposition("P", [x]),
            PredicateOrProposition("P", [FunctionTerm("f", [x])])
        ))
    ]
    unprovable_goal = PredicateOrProposition("Q", [a])
    limit_theory = DefaultTheory(facts=infinite_facts, defaults=[])
    limit_candidate = Extension(formulas=infinite_facts + [unprovable_goal])

    limited_reasoning = LogicalEntailment(
        proof_search=ProofSearch(max_iterations=8, max_generated_clauses=40)
    )

    res11 = validate_extension(limit_theory, limit_candidate, reasoning=limited_reasoning)
    assert res11.is_valid is None
    assert len(res11.inconclusive_checks) > 0

    try:
        is_extension(limit_theory, limit_candidate, reasoning=limited_reasoning)
        assert False, "Expected RuntimeError when validation is inconclusive"
    except RuntimeError:
        pass
    print("TEST 11 PASSED: Search limit handled cleanly (None in validate, RuntimeError in is_extension)")

    # =========================================================
    # SECTION 5: INPUT VALIDATION GUARDRAILS
    # =========================================================

    # TEST 12-16: Invalid types and negative depth
    try:
        validate_extension("NotATheory", valid_ext)
        assert False, "Expected TypeError for theory"
    except TypeError:
        pass

    try:
        validate_extension(theory, "NotAnExtension")
        assert False, "Expected TypeError for candidate_extension"
    except TypeError:
        pass

    try:
        check_extension_consistency("NotAnExtension")
        assert False, "Expected TypeError for check_extension_consistency"
    except TypeError:
        pass

    try:
        validate_extension(theory, valid_ext, reasoning="NotAReasoner")
        assert False, "Expected TypeError for reasoning"
    except TypeError:
        pass

    try:
        validate_extension(theory, valid_ext, max_grounding_depth=-1)
        assert False, "Expected ValueError for negative max_grounding_depth"
    except ValueError:
        pass

    try:
        validate_extension(theory, valid_ext, max_grounding_depth=True)
        assert False, "Expected TypeError for bool max_grounding_depth"
    except TypeError:
        pass

    print("TESTS 12-16 PASSED: All input validation guardrails verified")
    print("\nALL 16 EXTENSION VALIDATOR TESTS PASSED!")


