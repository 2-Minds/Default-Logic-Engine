from src.models.formulas import PredicateOrProposition, Equality, Formula, Binary, Negation, Quantifier
from src.models.terms import FunctionTerm, Variable, Constant, Term

# Put both sides of an equality in a fixed order
def orient_equality(equality):
    if not isinstance(equality, Equality):
        raise TypeError("Expected an Equality object")

    priority = {
        FunctionTerm: 0,
        Variable: 1,
        Constant: 2
    }
    left = equality.left
    right = equality.right
    left_key = (priority[type(left)], left.to_string())
    right_key = (priority[type(right)], right.to_string())
    if left_key > right_key:
        return Equality(right, left)
    return equality

# Check if two terms are exactly the same
def are_terms_identical(term1, term2):
    if not isinstance(term1, Term) or not isinstance(term2, Term):
        raise TypeError("Expected two Term objects")
    return term1 == term2

# Replace the left side of an equality by its right side
def apply_equality_substitution(formula, equality):
    if not isinstance(formula, (Formula, Term)):
        raise TypeError("Expected a Formula or a Term object")
    if not isinstance(equality, Equality):
        raise TypeError("Expected an Equality object")
    if isinstance(formula, Term):
        if formula == equality.left:
            return equality.right
        elif isinstance(formula, FunctionTerm):
            arguments = tuple()
            for arg in formula.arguments:
                arguments += (apply_equality_substitution(arg, equality),)
            return FunctionTerm(formula.name, arguments)
        else:
            return formula
    if isinstance(formula, PredicateOrProposition):
        arguments = tuple()
        for arg in formula.arguments:
            arguments += (apply_equality_substitution(arg, equality),)
        return PredicateOrProposition(formula.name, arguments)
    if isinstance(formula, Binary):
        left = apply_equality_substitution(formula.left, equality)
        right = apply_equality_substitution(formula.right, equality)
        return type(formula)(left, right)
    if isinstance(formula, Negation):
        right = apply_equality_substitution(formula.right, equality)
        return type(formula)(right)
    if isinstance(formula, Quantifier):
        right = apply_equality_substitution(formula.right, equality)
        return type(formula)(formula.variables, right)

    return formula