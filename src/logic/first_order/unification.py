from src.models.formulas import PredicateOrProposition, Equality
from src.models.terms import Variable, Constant, FunctionTerm, Term
from src.logic.first_order.substitution import  apply_substitution, compose_substitutions

# Check if a variable occurs inside a term
def occurs_check(x, term):
    if not isinstance(term, Term):
        raise TypeError("Expected a term.")
    if not isinstance(x, Variable):
        raise TypeError("Expected a variable.")
    return x in term.get_variables()

# Solve a list of term equations and return a unifier or None
def unify_equations(equations):
    if not isinstance(equations, list):
        raise TypeError("Expected a list of equations.")

    pending = list(equations)
    substitution = {}
    while pending:
        equation = pending.pop(0)
        if not isinstance(equation, tuple) or len(equation) != 2:
            raise ValueError("Expected 2 terms in each equation.")
        term1, term2 = equation
        if not isinstance(term1, Term) or not isinstance(term2, Term):
            raise TypeError("Expected two terms.")

        term1 = apply_substitution(term1, substitution)
        term2 = apply_substitution(term2, substitution)

        if term1 == term2:
            continue
        if isinstance(term1, Constant) and isinstance(term2, Constant):
            return None
        elif isinstance(term2, Variable):
            if occurs_check(term2, term1):
                return None
            substitution = compose_substitutions(substitution, {term2: term1})
        elif isinstance(term1, Variable):
            if occurs_check(term1, term2):
                return None
            substitution = compose_substitutions(substitution, {term1: term2})
        elif isinstance(term1, FunctionTerm) and isinstance(term2, FunctionTerm):
            if term1.name != term2.name or len(term1.arguments) != len(term2.arguments):
                return None
            pending.extend(zip(term1.arguments, term2.arguments))
        else:
            return None

    return substitution

# Unify two terms
def unify(term1, term2):
    if not isinstance(term1, Term) or not isinstance(term2, Term):
        raise TypeError("Expected two terms.")
    return unify_equations([(term1, term2)])

# Unify two atomic formulas
def unify_atoms(atom1, atom2):
    if not (isinstance(atom1, PredicateOrProposition) and isinstance(atom2, PredicateOrProposition)):
        if not (isinstance(atom1, Equality) and isinstance(atom2, Equality)):
            raise TypeError("Expected two predicates or propositions or equalities.")
        return unify_equations([(atom1.left, atom2.left),(atom1.right, atom2.right)])
    if atom1.name != atom2.name or len(atom1.arguments) != len(atom2.arguments):
        return None
    if len(atom1.arguments) == 0: return {}
    return unify_equations([(term1, term2) for term1, term2 in zip(atom1.arguments, atom2.arguments)])

