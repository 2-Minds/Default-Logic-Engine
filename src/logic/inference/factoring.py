from itertools import combinations

from src.models.formulas import Negation
from src.models.clause import Clause
from src.logic.first_order.unification import unify_atoms

# Find pairs of literals that can be unified
def find_unifiable_literals(clause):
    if not isinstance(clause, Clause):
        raise TypeError("a clause must be a Clause Object")
    unifiable_literals = dict()
    for literal1, literal2 in combinations(clause.literals, 2):
        if type(literal1) is type(literal2):
            if isinstance(literal1, Negation):
                if type(literal1.right) is type(literal2.right):
                    substitution = unify_atoms(literal1.right, literal2.right)
                else:
                    continue
            else:
                substitution = unify_atoms(literal1, literal2)
            if substitution is not None:
                unifiable_literals[(literal1, literal2)] = substitution
    return unifiable_literals

# Merge unifiable literals of a clause
def factor(clause):
    if not isinstance(clause, Clause):
        raise TypeError("a clause must be a Clause Object")
    substitutions = find_unifiable_literals(clause)
    factors = set()
    for substitution in substitutions.values():
        factors.add(clause.substitute(substitution))
    return factors

# Generate all factors of a clause
def generate_factors(clause):
    if not isinstance(clause, Clause):
        raise TypeError("a clause must be a Clause Object")
    current_factors = factor(clause)
    new_factors = set()
    final_factors = set()
    all_factors = set(current_factors)
    while True:
        for factor0 in current_factors:
            factors = factor(factor0)
            if not factors:
                final_factors.add(factor0)
            else:
                new_factors.update(factors)
        if not new_factors:
            return final_factors, all_factors
        else:
            new_factors.difference_update(all_factors)
            all_factors.update(new_factors)
            current_factors = new_factors
            new_factors = set()

