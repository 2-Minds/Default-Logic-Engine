from itertools import combinations

from src.models.theory import DefaultTheory
from src.models.extension import Extension
from src.logic.logical_entailment import LogicalEntailment
from src.logic.first_order.term_universe import TermUniverse
from src.logic.default_reasoning.grounding import ground_theory
from src.logic.reasoning_result import ExtensionTrace
from src.logic.default_reasoning.gamma import _entails,_compute_gamma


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

    _validate_theory(theory, max_grounding_depth)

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
                final_extension=extension)     
            existing_extensions.append(extension)
            results.append((extension, trace))

    #Returns a list of (Extension, ExtensionTrace) tuples
    return results



# Helpers
# Helpers
def _validate_theory(theory,max_grounding_depth=1):
    if not isinstance(theory, DefaultTheory):
        raise TypeError("theory must be a DefaultTheory")

    if isinstance(max_grounding_depth, bool) or not isinstance(max_grounding_depth, int):
        raise TypeError("max_grounding_depth must be an integer")

    if max_grounding_depth < 0:
        raise ValueError("max_grounding_depth cannot be negative")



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
