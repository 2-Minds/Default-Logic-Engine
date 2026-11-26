from dataclasses import dataclass
from itertools import combinations

from src.models.formulas import Formula
from src.models.default_rule import DefaultRule
from src.models.theory import DefaultTheory
from src.models.extension import Extension
from src.logic.logical_entailment import LogicalEntailment
from src.logic.first_order.term_universe import TermUniverse
from src.logic.default_reasoning.grounding import ground_theory
from src.logic.reasoning_result import ExtensionTrace,ExtensionIterationTrace

#Generate all valid Reiter extensions for a DefaultTheory
def generate_extensions(theory, reasoning=None, max_grounding_depth=1):

    results = generate_extensions_with_traces(
        theory,
        reasoning=reasoning,
        max_grounding_depth=max_grounding_depth
    )
    #return a list of extension obj
    return [extension for extension, _ in results]

#Generate all valid Reiter extensions along with their step by step construction traces
def generate_extensions_with_traces(theory, reasoning=None, max_grounding_depth=1):

    _validate_theory(theory)

    if reasoning is None:
        reasoning = LogicalEntailment()

    # Ground open rules automatically if any default has free variables
    if any(not d.is_ground() for d in theory.get_defaults()):
        universe = TermUniverse()
        universe.build(theory)
        theory = ground_theory(theory, universe, max_grounding_depth)

    facts = frozenset(theory.get_facts())
    defaults = sorted(
        theory.get_defaults(),
        key=lambda default: default.to_string()
    )

    results = []
    existing_extensions = []

    # Enumerate all  subsets of ground defaults
    for subset_size in range(len(defaults) + 1):
        for selected_defaults in combinations(defaults, subset_size):
            candidate_formulas = set(facts)
            for default in selected_defaults:
                candidate_formulas.add(default.conclusion)

            generated_formulas, applied_defaults, iteration_traces = _compute_gamma(
                theory,
                candidate_formulas,
                reasoning
            )

            # E is a valid extension iff Th(E) == Th(Gamma(E))
            if not _same_theory(candidate_formulas, generated_formulas, reasoning):
                continue

            if _already_exists(generated_formulas, existing_extensions, reasoning):
                continue

            extension = Extension(
                formulas=generated_formulas,
                applied_defaults=applied_defaults
            )

            trace = ExtensionTrace(
                initial_facts=facts,
                iterations=tuple(iteration_traces),
                final_extension=extension
            )

            existing_extensions.append(extension)
            results.append((extension, trace))

    #Returns a list of (Extension, ExtensionTrace) tuples
    return results



# Helpers
def _validate_theory(theory):
    if not isinstance(theory, DefaultTheory):
        raise TypeError("theory must be a DefaultTheory")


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


def _same_theory(first, second, reasoning):
    for formula in first:
        if not _entails(second, formula, reasoning):
            return False

    for formula in second:
        if not _entails(first, formula, reasoning):
            return False

    return True


def _already_exists(new_formulas, extensions, reasoning):
    for extension in extensions:
        if _same_theory(new_formulas, extension.get_formulas(), reasoning):
            return True
    return False
