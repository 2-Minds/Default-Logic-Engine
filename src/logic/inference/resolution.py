from itertools import combinations

from src.models.formulas import PredicateOrProposition, Negation, Equality, Formula
from src.models.clause import Clause
from src.logic.first_order.unification import unify_atoms, unify
from src.logic.first_order.substitution import apply_substitution_to_clause
from src.logic.first_order.standardization import standardize_apart_clauses

# Resolve two clauses on complementary literals
def resolve(clause1, clause2):
    clause1, clause2 = standardize_apart_clauses(clause1, clause2)
    complementary_literals = _find_complementary_literals(clause1, clause2)
    resolvents = set()
    for (literal1, atom1), (literal2, atom2) in complementary_literals:
        substitution = unify_atoms(atom1, atom2)
        if substitution is None:
            continue
        substituted_clause1, substituted_clause2 = apply_resolution_substitution(clause1, clause2, substitution)
        remaining1 = set(substituted_clause1.literals)
        remaining2 = set(substituted_clause2.literals)
        remaining1.remove(literal1.substitute(substitution))
        remaining2.remove(literal2.substitute(substitution))
        resolvents.add(Clause(remaining1 | remaining2))

    return resolvents

# doesn't find complementary, but possible combinations (not to double check what's checked in unify_atoms)
def _find_complementary_literals(clause1, clause2):
    if not isinstance(clause1, Clause) or not isinstance(clause2, Clause):
        raise TypeError("Clauses must be of type Clause")

    complementary_literals = set()
    for literal1 in clause1.literals:
        for literal2 in clause2.literals:
            if (isinstance(literal1, (PredicateOrProposition, Equality)) and isinstance(literal2, Negation)
                    and isinstance(literal2.right, (PredicateOrProposition, Equality)) and type(literal1) is type(literal2.right)):
               complementary_literals.add(((literal1, literal1), (literal2, literal2.right)))
            elif (isinstance(literal2, (PredicateOrProposition, Equality)) and isinstance(literal1, Negation)
                  and isinstance(literal1.right, (PredicateOrProposition, Equality)) and type(literal2) is type(literal1.right)):
               complementary_literals.add(((literal1, literal1.right), (literal2, literal2)))

    return complementary_literals

# Build the resolvent using the unifier
def apply_resolution_substitution(clause1, clause2, substitution):
    if not isinstance(clause1, Clause):
        raise TypeError("clause1 must be of type Clause")
    if clause2 is not None and not isinstance(clause2, Clause):
        raise TypeError("clause2 must be of type Clause")
    substituted_clause1 = apply_substitution_to_clause(clause1, substitution)
    substituted_clause2 = (apply_substitution_to_clause(clause2, substitution) if clause2 is not None else None)
    return substituted_clause1, substituted_clause2

# Generate all resolvents from a set of clauses
def resolve_all(clauses):
    if not isinstance(clauses, (list, tuple, set, frozenset)):
        raise TypeError("clauses must be a collection")
    if any(not isinstance(clause, Clause) for clause in clauses):
        raise TypeError("All elements must be Clause objects")

    resolvents = set()
    for clause in clauses:
        resolvents.update(equality_resolution(clause))
    for clause1, clause2 in combinations(clauses, 2):
        resolvents.update(resolve(clause1, clause2))
    return resolvents

# Unifier of a negated equality, if any
def get_negative_equality_unifier(literal: Formula):
    if not isinstance(literal, Negation):
        return None
    if not isinstance(literal.right, Equality):
        return None
    eq = literal.right
    return unify(eq.left, eq.right)

# Remove a negated equality whose sides unify
def equality_resolution(clause):
    if not isinstance(clause, Clause):
        raise TypeError("clause must be of type Clause")
    resolvents = set()
    for literal in clause.literals:
        substitution = get_negative_equality_unifier(literal)
        if substitution is not None:
            substituted_clause, _ = apply_resolution_substitution(clause, None, substitution)
            resolvents.add(Clause(substituted_clause.literals - {literal.substitute(substitution)}))
    return resolvents