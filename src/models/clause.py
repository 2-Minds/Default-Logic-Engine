from dataclasses import dataclass
from typing import FrozenSet, Iterable

from src.models.formulas import (
    Formula,
    PredicateOrProposition,
    Equality,
    Negation
)

# A clause is a set of literals joined by OR
@dataclass(frozen=True)
class Clause:
    literals: FrozenSet[Formula]

    def __init__(self, literals: Iterable[Formula]):
        literals = frozenset(literals)

        for literal in literals:
            if not isinstance(literal, (PredicateOrProposition, Equality, Negation)):
                raise TypeError("A clause can only contain literals")
            if isinstance(literal, Negation):
                if not isinstance(literal.right, (PredicateOrProposition, Equality)):
                    raise TypeError("A negated literal must negate an atomic formula")

        object.__setattr__(self, "literals", literals)

    # Apply a substitution to every literal
    def substitute(self, substitution):
        return Clause({
            literal.substitute(substitution)
            for literal in self.literals
        })

    # Collect all variables in the clause
    def get_variables(self):
        variables = set()
        for literal in self.literals:
            variables.update(literal.get_variables())
        return variables