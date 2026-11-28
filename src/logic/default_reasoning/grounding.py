from src.logic.first_order.substitution import apply_substitution, apply_substitution_to_default
from src.models.default_rule import DefaultRule
from src.models.theory import DefaultTheory
from src.models.formulas import Formula
from src.logic.first_order.term_universe import TermUniverse

# Replace variables with ground terms in facts and defaults
def ground_theory(theory, term_universe, max_depth):
    if not isinstance(term_universe, TermUniverse):
        raise TypeError("Expected a TermUniverse object")
    if not isinstance(theory, DefaultTheory):
        raise TypeError("Expected a DefaultTheory object")
    if not isinstance(max_depth, int) or isinstance(max_depth, bool):
        raise TypeError("max_depth must be an integer")
    if max_depth < 0:
        raise ValueError("max_depth must be a non-negative integer")
    grounded_facts = set()
    for fact in theory.get_facts():
        variables = fact.get_variables()
        substitutions = term_universe.get_ground_substitutions(variables, max_depth)
        for substitution in substitutions:
            grounded_facts.add(ground_formula(fact, substitution))
    grounded_defaults = set()
    for default in theory.get_defaults():
        grounded_defaults.update(generate_default_instances(default, term_universe, max_depth))

    return DefaultTheory(facts=grounded_facts, defaults=grounded_defaults, name=theory.name)


# Generate all ground instances of a default
def generate_default_instances(default, term_universe, max_depth):
    if not isinstance(default, DefaultRule):
        raise TypeError("Expected a DefaultRule object")
    if not isinstance(term_universe, TermUniverse):
        raise TypeError("Expected a TermUniverse object")
    if not isinstance(max_depth, int) or isinstance(max_depth, bool):
        raise TypeError("max_depth must be an integer")
    if max_depth < 0:
        raise ValueError("max_depth must be a non-negative integer")
    variables = default.get_variables()
    substitutions = term_universe.get_ground_substitutions(variables, max_depth)
    generated_default_instances = set()
    for substitution in substitutions:
        generated_default_instances.add(apply_substitution_to_default(default, substitution))
    return generated_default_instances

# Apply a ground substitution to a formula
def ground_formula(formula, substitution):
    if not isinstance(formula, Formula):
        raise TypeError('formula must be a Formula')
    if not isinstance(substitution, dict):
        raise TypeError('substitution must be a dict')
    return apply_substitution(formula, substitution)