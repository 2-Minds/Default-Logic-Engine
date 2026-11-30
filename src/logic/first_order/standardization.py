from src.models.formulas import Equality, Negation, Conjunction, Equivalence, Disjunction, Implication, ForAll, Exists, \
    Binary, Quantifier, Truth, Falsity
from src.models.formulas import Variable, Formula, PredicateOrProposition
from src.models.clause import Clause
from src.logic.first_order.substitution import apply_substitution

# Create a variable name that is not used yet
def generate_fresh_variable(variable, used_variables):
    if not isinstance(variable, Variable):
        raise TypeError("Variable must be a Variable object")
    if not isinstance(used_variables, (list,set)):
        raise TypeError("used_variables must be a list or set of Variable objects")
    for used_variable in used_variables:
        if not isinstance(used_variable, Variable):
            raise TypeError("used_variables must be a list or set of Variable objects")
    index = 1
    used_variables_names = {variable.name for variable in  used_variables}
    while f"{variable.name}_{index}" in used_variables_names:
        index += 1

    return Variable(f"{variable.name}_{index}")

# Rename variables to avoid clashes
def standardize_apart(formula_or_clause, used_variables=None):
    if not isinstance(formula_or_clause, (Formula, Clause)):
        raise TypeError("Formula must be a Formula or a Clause object")
    if used_variables is None: return formula_or_clause, None
    if not isinstance(used_variables, (list,set)):
        raise TypeError("used_variables must be a list or set of Variable objects")
    used_variables = set(used_variables)
    for used_variable in used_variables:
        if not isinstance(used_variable, Variable):
            raise TypeError("used_variables must be a list or set of Variable objects")
    all_variables = formula_or_clause.get_variables()
    substitution = dict()
    for variable in all_variables:
        all_used_variables = used_variables.union(all_variables - {variable})
        if variable in all_used_variables:
            generated_variable = generate_fresh_variable(variable, all_used_variables)
            substitution[variable] = generated_variable
            used_variables.add(generated_variable)
        else:
            used_variables.add(variable)
    return (apply_substitution(formula_or_clause, substitution) if isinstance(formula_or_clause, Formula) else formula_or_clause.substitute(substitution)), used_variables

# Rename the variables of the second clause
def standardize_apart_clauses(clause1, clause2):
    if not isinstance(clause1, Clause) or not isinstance(clause2, Clause):
        raise TypeError("Both arguments must be a Clause object")
    return clause1, standardize_apart(clause2, clause1.get_variables())[0]

# Rename bound variables inside a formula
def _rename_bound_occurrences(formula, substitution):
    if isinstance(formula, (PredicateOrProposition, Equality)):
        return formula.substitute(substitution)
    if isinstance(formula, Negation):
        return Negation(_rename_bound_occurrences(formula.right, substitution))
    if isinstance(formula, (Conjunction, Disjunction, Implication, Equivalence)):
        left = _rename_bound_occurrences(formula.left, substitution)
        right = _rename_bound_occurrences(formula.right, substitution)
        return type(formula)(left, right)
    if isinstance(formula, (ForAll, Exists)):
        nested_substitution = {
            variable: replacement
            for variable, replacement in substitution.items()
            if variable not in formula.variables
        }

        return type(formula)(
            formula.variables,
            _rename_bound_occurrences(formula.right, nested_substitution)
        )

    raise TypeError("Expected a Formula object")

# Give each quantified variable a unique name
def rename_bound_variables(formula, used_variables=None, reserved_variables=None, bound_variables=None):
    if not isinstance(formula, Formula):
        raise TypeError("Expected a Formula object")

    if used_variables is None:
        used_variables = set(formula.get_free_variables())

    if reserved_variables is None:
        reserved_variables = set(formula.get_variables())

    if bound_variables is None:
        bound_variables = set()

    if isinstance(formula, (PredicateOrProposition, Equality)):
        return formula, used_variables

    if isinstance(formula, Negation):
        renamed, used_variables = rename_bound_variables(
            formula.right, used_variables, reserved_variables, bound_variables
        )
        return Negation(renamed), used_variables

    if isinstance(formula, Binary):
        left, used_variables = rename_bound_variables(
            formula.left, used_variables, reserved_variables, bound_variables.copy()
        )
        right, used_variables = rename_bound_variables(
            formula.right, used_variables, reserved_variables, bound_variables.copy()
        )
        return type(formula)(left, right), used_variables

    #bound variables are the past quantifiers bound variables
    #reserved variables are the renamed variables name that are in the parts of the formula we've seen
    #used variables are all the variables
    if isinstance(formula, Quantifier):
        substitution = {}
        for variable in formula.variables:
            if variable in bound_variables or variable in used_variables:
                fresh = generate_fresh_variable(variable, reserved_variables)
                substitution[variable] = fresh
                reserved_variables.add(fresh)
                used_variables.add(fresh)
            else:
                used_variables.add(variable)
        body = _rename_bound_occurrences(formula.right, substitution)
        new_bound_variables = bound_variables | set(substitution.get(variable, variable) for variable in formula.variables)
        body, used_variables = rename_bound_variables(body, used_variables, reserved_variables, new_bound_variables)
        new_variables = tuple(substitution.get(variable, variable) for variable in formula.variables)
        return type(formula)(new_variables, body), used_variables

    if isinstance(formula, (Truth, Falsity)):
        return formula, used_variables

    raise TypeError("Unsupported formula type")