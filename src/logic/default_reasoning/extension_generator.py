from itertools import combinations,product

from src.models.theory import DefaultTheory
from src.models.extension import Extension
from src.logic.logical_entailment import LogicalEntailment
from src.logic.first_order.term_universe import TermUniverse
from src.logic.default_reasoning.grounding import ground_theory
from src.logic.reasoning_result import ExtensionTrace
from src.logic.default_reasoning.gamma import _entails,_compute_gamma
from src.models.formulas import PredicateOrProposition, Negation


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

    # Compute facts and classical consequences derived from W alone 
    initial_only_ext = Extension(formulas=facts)
    initial_derived = frozenset(
        derive_ground_consequences(theory, initial_only_ext, reasoning=reasoning)
    )

    results = []
    existing_extensions = []

    # Enumerate all subsets of ground defaults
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
            # Add all ground facts entailed by the full extension (W + defaults)
            full_formulas = derive_ground_consequences(theory, extension, reasoning=reasoning)
            extension = Extension(
                formulas=full_formulas,
                applied_defaults=applied_defaults
            )
            trace = ExtensionTrace(
                initial_facts=initial_derived,
                iterations=tuple(iteration_traces),
                final_extension=extension
            )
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



# Collect all ground facts entailed by the extension


def derive_ground_consequences(theory, extension, reasoning=None):
 
    if reasoning is None:
        reasoning = LogicalEntailment()

    universe = TermUniverse()
    universe.build(theory)
    constants = sorted(universe.get_constants(), key=lambda c: c.to_string())

    # Collect all (predicate_name, arity) pairs from facts and defaults
    predicates = set()
    def _collect_preds(formula):
        if isinstance(formula, PredicateOrProposition):
            predicates.add((formula.name, len(formula.arguments)))
        for child in getattr(formula, "__dict__", {}).values():
            if hasattr(child, "to_string"):
                _collect_preds(child)
            elif isinstance(child, (list, tuple, set, frozenset)):
                for item in child:
                    if hasattr(item, "to_string"):
                        _collect_preds(item)

    for f in theory.get_facts():
        _collect_preds(f)
    for d in theory.get_defaults():
        _collect_preds(d.prerequisite)
        for j in d.justifications:
            _collect_preds(j)
        _collect_preds(d.conclusion)

    kb = DefaultTheory(facts=extension.get_formulas())
    derived = set(extension.get_formulas())

    for pred_name, arity in sorted(predicates):
        for args in product(constants, repeat=arity):
            atom = PredicateOrProposition(pred_name, list(args))
            if atom not in derived and reasoning.entails(kb, atom):
                derived.add(atom)
            neg_atom = Negation(atom)
            if neg_atom not in derived and not reasoning.is_satisfiable(list(derived) + [atom]):
                derived.add(neg_atom)

    return derived