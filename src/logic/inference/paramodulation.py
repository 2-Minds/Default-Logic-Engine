from itertools import combinations

from src.models.clause import Clause
from src.models.formulas import Equality, Negation, Formula, PredicateOrProposition
from src.models.terms import Term, FunctionTerm, Variable
from src.logic.first_order.unification import unify
from src.logic.first_order.substitution import apply_substitution_to_clause
from src.logic.first_order.standardization import standardize_apart_clauses

# Find positions in a term where the subterm unifies
def find_replacement_positions(term, subterm):
    if not isinstance(term, Term):
        raise TypeError("term must be of type Term")
    if not isinstance(subterm, Term):
        raise TypeError("subterm must be of type Term")
    positions = []
    substitution = None
    if not isinstance(term, Variable):
        substitution = unify(term, subterm)
    if substitution is not None:
        positions.append(((),substitution))
    if isinstance(term, FunctionTerm):
        for i in range(len(term.arguments)):
            argument = term.arguments[i]
            nested_positions = find_replacement_positions(argument, subterm)
            for position, substitution in nested_positions:
                positions.append(((i,) + position, substitution))
    return positions


# Replace the subterm at a position
def replace_subterm(term, position, replacement):
    if not isinstance(term, Term):
        raise TypeError("term must be of type Term")
    if not isinstance(replacement, Term):
        raise TypeError("replacement must be of type Term")
    if not isinstance(position, tuple):
        raise TypeError("position must be of type tuple")
    if position == ():
        return replacement
    if not isinstance(term, FunctionTerm):
        raise ValueError("Cannot navigate inside a non-FunctionTerm")
    index = position[0]
    if not isinstance(index, int) or isinstance(index, bool):
        raise TypeError("position indices must be integers")
    if index < 0:
        raise ValueError("position indices must be non-negative")
    if index >= len(term.arguments):
        raise IndexError("position index out of range")
    arguments = list(term.arguments)
    arguments[index] = replace_subterm(arguments[index], position[1:], replacement)
    return FunctionTerm(term.name, tuple(arguments))

# Find matching positions inside a literal
def find_literal_term_positions(literal, subterm):
    if not isinstance(literal, Formula):
        raise TypeError("literal must be a Formula object")
    if not isinstance(subterm, Term):
        raise TypeError("subterm must be a Term object")

    positions = []
    if isinstance(literal, PredicateOrProposition):
        for i, argument in enumerate(literal.arguments):
            nested_positions = find_replacement_positions(argument, subterm)
            for position, substitution in nested_positions:
                positions.append(((i,) + position, substitution))
    elif isinstance(literal, Negation):
        positions.extend(((0,) + position, substitution) for position, substitution in find_literal_term_positions(literal.right, subterm))
    elif isinstance(literal, Equality):
        left_positions = find_replacement_positions(literal.left, subterm)
        right_positions = find_replacement_positions(literal.right, subterm)
        for position, substitution in left_positions:
            positions.append(((0,) + position, substitution))
        for position, substitution in right_positions:
            positions.append(((1,) + position, substitution))

    return positions

# Replace a term at a position inside a literal
def replace_literal_term(literal, position, replacement):
    if not isinstance(literal, Formula):
        raise TypeError("literal must be of type Formula")
    if not isinstance(replacement, Term):
        raise TypeError("replacement must be of type Term")
    if not isinstance(position, tuple):
        raise TypeError("position must be of type tuple")
    if position == ():
        return literal
    if isinstance(literal, PredicateOrProposition):
        index = position[0]
        if not isinstance(index, int) or isinstance(index, bool):
            raise TypeError("position indices must be integers")
        if index < 0:
            raise ValueError("position indices must be non-negative")
        if index >= len(literal.arguments):
            raise IndexError("position index out of range")
        arguments = list(literal.arguments)
        arguments[index] = replace_subterm(arguments[index], position[1:], replacement)
        return PredicateOrProposition(literal.name, tuple(arguments))
    if isinstance(literal, Negation):
        index = position[0]
        if not isinstance(index, int) or isinstance(index, bool):
            raise TypeError("position indices must be integers")
        if index < 0:
            raise ValueError("position indices must be non-negative")
        if index >= 1:
            raise IndexError("position index out of range")
        right = replace_literal_term(literal.right, position[1:], replacement)
        return Negation(right)
    if isinstance(literal, Equality):
        index = position[0]
        if not isinstance(index, int) or isinstance(index, bool):
            raise TypeError("position indices must be integers")
        if index < 0:
            raise ValueError("position indices must be non-negative")
        if index >= 2:
            raise IndexError("position index out of range")
        if index == 0:
            left = replace_subterm(literal.left, position[1:], replacement)
            right = literal.right
        else:
            left = literal.left
            right = replace_subterm(literal.right, position[1:], replacement)
        return Equality(left, right)
    return literal

# Use an equality clause to rewrite a target clause
def paramodulate(equality_clause, target_clause):
    if not isinstance(equality_clause, Clause):
        raise TypeError("equality_clause must be of a Clause Object")
    if not isinstance(target_clause, Clause):
        raise TypeError("target_clause must be a Clause Object")
    equality_clause, target_clause = standardize_apart_clauses(equality_clause, target_clause)
    all_clauses = set()
    equality_literals = equality_clause.literals
    target_literals = target_clause.literals
    for equality_literal in equality_literals:
        if isinstance(equality_literal, Equality):
            for subterm, replacement in [(equality_literal.left, equality_literal.right),
                                  (equality_literal.right, equality_literal.left)]:
                for target_literal in target_literals:
                    positions = find_literal_term_positions(target_literal, subterm)
                    for position, substitution in positions:
                        equality_clause0 = apply_substitution_to_clause(equality_clause, substitution)
                        target_clause0 = apply_substitution_to_clause(target_clause, substitution)
                        equality_literal0 = equality_literal.substitute(substitution)
                        target_literal0 = target_literal.substitute(substitution)
                        replacement0 = replacement.substitute(substitution)
                        new_literal = replace_literal_term(target_literal0, position, replacement0)
                        new_literals = (
                                (equality_clause0.literals - {equality_literal0})
                                | (target_clause0.literals - {target_literal0})
                                | {new_literal}
                        )
                        all_clauses.add(Clause(new_literals))
    return all_clauses

# Generate all paramodulants from a set of clauses
def generate_paramodulants(clauses):
    if not isinstance(clauses, (list, tuple, set, frozenset)):
        raise TypeError("clauses must be a collection")
    for clause in clauses:
        if not isinstance(clause, Clause):
            raise TypeError("clause must be of a Clause Object")
    paramodulants = set()
    for clause1, clause2 in combinations(clauses, 2):
        paramodulants.update(paramodulate(clause1, clause2))
        paramodulants.update(paramodulate(clause2, clause1))
    return paramodulants

