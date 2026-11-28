from src.models.clause import Clause
from src.models.terms import Term
from src.models.formulas import Formula
from src.models.default_rule import DefaultRule

# Apply a substitution to a term or formula
def apply_substitution(term_or_formula, substitution):
    if not isinstance(term_or_formula, (Term, Formula)):
        raise TypeError("Expected a Term or Formula object")
    return term_or_formula.substitute(substitution)

# Combine two substitutions into one
def compose_substitutions(substitution1, substitution2):
    Term.validate_substitution(substitution1)
    Term.validate_substitution(substitution2)
    substitution = dict()
    for key, value in substitution1.items():
        substitution[key] = value.substitute(substitution2)
    for key, value in substitution2.items():
        if key not in substitution:
            substitution[key] = value
    return substitution

# Apply a substitution to a default rule
def apply_substitution_to_default(default, substitution):
    if not isinstance(default, DefaultRule):
        raise TypeError("Expected a DefaultRule object")
    return default.substitute(substitution)

# Apply a substitution to a clause
def apply_substitution_to_clause(clause, substitution):
    if not isinstance(clause, Clause):
        raise TypeError("Expected a Clause object")
    return clause.substitute(substitution)
