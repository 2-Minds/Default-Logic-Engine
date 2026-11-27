
from src.models.theory import DefaultTheory
from src.logic.reasoning_result import ExtensionIterationTrace



def _entails(formulas, formula, reasoning):
    #if formula is literally in formulas, no theorem prover call needed
    if formula in formulas:
        return True
    return reasoning.entails(DefaultTheory(facts=formulas), formula)


def _justifications_are_consistent(default, candidate_formulas, reasoning):
    for justification in default.justifications:
        formulas_to_check = set(candidate_formulas)
        formulas_to_check.add(justification)

        if not reasoning.is_satisfiable(formulas_to_check):
            return False

    return True


def _compute_gamma(theory, candidate_formulas, reasoning):
    # Initial set: the original facts W of the theory
    current_formulas = set(theory.get_facts())
    applied_defaults = set()
    iteration_traces = []

    defaults = sorted(
        theory.get_defaults(),
        key=lambda default: default.to_string()
    )

    iteration_num = 0
    changed = True

    while changed:
        changed = False
        iteration_num += 1
        snapshot_formulas = frozenset(current_formulas)

        step_applied = []
        step_consequences = []

        for default in defaults:
            if default in applied_defaults:
                continue

            # Check prerequisite against formulas derived 
            if not _entails(snapshot_formulas, default.prerequisite, reasoning):
                continue

            # Check justifications against the CANDIDATE E
            if not _justifications_are_consistent(default, candidate_formulas, reasoning):
                continue

            # Default is applicable in Gamma(E)
            applied_defaults.add(default)
            step_applied.append(default)

            # Record the fired default's conclusion explicitly in the extension base
            if default.conclusion not in current_formulas:
                if not _entails(current_formulas, default.conclusion, reasoning):
                    # Added new logical information -> another fixed-point pass is needed
                    changed = True
                current_formulas.add(default.conclusion)
                step_consequences.append(default.conclusion)


        # Record every iteration, including the final stable iteration
        iteration_traces.append(
            ExtensionIterationTrace(
                iteration=iteration_num,
                applied_defaults=tuple(step_applied),
                new_consequences=tuple(step_consequences),
                intermediate_set=frozenset(current_formulas)
            )
        )
    return current_formulas, applied_defaults, iteration_traces
