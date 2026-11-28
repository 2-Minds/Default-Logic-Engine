from src.models.terms import Variable, Constant, FunctionTerm
from src.models.formulas import (
    Formula, PredicateOrProposition, Equality,
    Truth, Falsity, Negation, Conjunction,
    Disjunction, Implication, Equivalence,
    ForAll, Exists
)

from itertools import product

# A finite first-order interpretation: domain, constants, functions, predicates
class FirstOrderInterpretation:
    def __init__(self, domain, constants=None, functions=None, predicates=None):
        try:
            self.domain = frozenset(domain)
        except TypeError:
            raise TypeError("Domain must be iterable")

        if not self.domain:
            raise ValueError("Domain must not be empty")

        if None in self.domain:
            raise ValueError("Domain must not contain None")

        self.constants = {} if constants is None else constants
        self.functions = {} if functions is None else functions
        self.predicates = {} if predicates is None else predicates
        self._check_constants()
        self._check_functions_and_predicates()
        self.constants = self.constants.copy()
        self.functions = self.functions.copy()
        self.predicates = self.predicates.copy()

    # Validate the constant mapping
    def _check_constants(self):
        if not isinstance(self.constants, dict):
            raise TypeError("Constants must be a dictionary")
        for constant, value in self.constants.items():
            if not isinstance(constant, str):
                raise TypeError("Constant name must be a string")
            if not constant.strip():
                raise ValueError("Constant name must not be empty")
            if value not in self.domain:
                raise ValueError("Constant interpretation must belong to the domain")

    # Validate the function and predicate mappings
    def _check_functions_and_predicates(self):
        for mapping,symbol_type in [(self.functions, "Function"), (self.predicates, "Predicate")]:
            if not isinstance(mapping, dict):
                raise TypeError(f'{symbol_type} must be a dictionary')
            for key, value in mapping.items():
                if not isinstance(key, tuple) or len(key) != 2:
                    raise TypeError(f'{symbol_type} keys must be (name, arity) tuples')
                symbol_name, arity = key
                if not isinstance(symbol_name, str):
                    raise TypeError(f'{symbol_type} name must be a string')
                if not symbol_name.strip():
                    raise ValueError(f'{symbol_type} must not be empty')
                if not isinstance(arity, int) or isinstance(arity, bool) or arity < 0:
                    raise ValueError(f'{symbol_type} arity must be a non-negative integer')
                if not callable(value):
                    raise TypeError(f'{symbol_type} interpretation must be callable')

    # Validate a variable assignment
    def _check_assignment(self, assignment):
        if not isinstance(assignment, dict):
            raise TypeError(f'Assignment must be a dictionary')
        for variable, value in assignment.items():
            if not isinstance(variable, Variable):
                raise TypeError("Assignment keys must be Variable objects")
            if value not in self.domain:
                raise ValueError(f'Assignment values must belong to the domain')
        return True

    # Compute the value of a term in the domain
    def _evaluate_term(self, term, assignment):
        if isinstance(term, Variable):
            if term not in assignment:
                return None
            return assignment[term]
        elif isinstance(term, Constant):
            if term.name not in self.constants:
                raise ValueError(f"Constant {term.name} is not defined")
            return self.constants[term.name]
        elif isinstance(term, FunctionTerm):
            key = (term.name, len(term.arguments))
            if key not in self.functions:
                raise ValueError(f"Function {key[0]} with arity {key[1]} is not defined")
            function = self.functions[key]
            arguments = [
                self._evaluate_term(argument, assignment)
                for argument in term.arguments
            ]
            if any(argument is None for argument in arguments):
                return None
            result = function(*arguments)
            if result is None or result not in self.domain:
                raise ValueError(f"Function {term.name} result is not in the domain")
            return result
        raise TypeError("Term must be a Variable, Constant, or FunctionTerm")

    # Evaluate an atomic formula
    def _evaluate_predicate_or_proposition(self, predicate, assignment):
        if isinstance(predicate, PredicateOrProposition):
            key = (predicate.name, len(predicate.arguments))
            if key not in self.predicates:
                raise ValueError(f"Predicate {key[0]} with arity {key[1]} is not defined")
            predicate_evaluation = self.predicates[key]
            arguments = [
                self._evaluate_term(argument, assignment)
                for argument in predicate.arguments
            ]
            if any(argument is None for argument in arguments):
                return None
            result = predicate_evaluation(*arguments)
            if not isinstance(result, bool):
                raise TypeError(f"Predicate {predicate.name} result must be a boolean")
            return result
        raise TypeError("Expected a PredicateOrProposition object")

    # Evaluate any formula under an assignment
    def evaluate_formula(self, formula, assignment):
        self._check_assignment(assignment)
        if not isinstance(formula, Formula):
            raise TypeError("Formula must be a Formula object")

        if isinstance(formula, Truth):
            return True

        if isinstance(formula, Falsity):
            return False

        if isinstance(formula, PredicateOrProposition):
            return self._evaluate_predicate_or_proposition(formula, assignment)
        if isinstance(formula, Equality):
            left = self._evaluate_term(formula.left, assignment)
            right = self._evaluate_term(formula.right, assignment)
            return None if left is None or right is None else left == right
        if isinstance(formula, Negation):
            evaluation = self.evaluate_formula(formula.right, assignment)
            return None if evaluation is None else not evaluation
        if isinstance(formula, Conjunction):
            left_evaluation = self.evaluate_formula(formula.left, assignment)
            right_evaluation = self.evaluate_formula(formula.right, assignment)
            if left_evaluation is False or right_evaluation is False:
                return False
            if left_evaluation is None or right_evaluation is None:
                return None
            return left_evaluation and right_evaluation
        if isinstance(formula, Disjunction):
            left_evaluation = self.evaluate_formula(formula.left, assignment)
            right_evaluation = self.evaluate_formula(formula.right, assignment)
            if left_evaluation is True or right_evaluation is True:
                return True
            if left_evaluation is None or right_evaluation is None:
                return None
            return left_evaluation or right_evaluation
        if isinstance(formula, Implication):
            left_evaluation = self.evaluate_formula(formula.left, assignment)
            right_evaluation = self.evaluate_formula(formula.right, assignment)
            if left_evaluation is False or right_evaluation is True:
                return True
            if left_evaluation is None or right_evaluation is None:
                return None
            return not left_evaluation or right_evaluation
        if isinstance(formula, Equivalence):
            left_evaluation = self.evaluate_formula(formula.left, assignment)
            right_evaluation = self.evaluate_formula(formula.right, assignment)
            if left_evaluation is None or right_evaluation is None:
                return None
            return left_evaluation == right_evaluation
        unknown = False
        if isinstance(formula, ForAll):
            for values in product(self.domain, repeat=len(formula.variables)):
                new_assignment = assignment.copy()
                new_assignment.update(zip(formula.variables, values))
                evaluation = self.evaluate_formula(formula.right, new_assignment)
                if evaluation is False:
                    return False
                if evaluation is None:
                    unknown = True
            return None if unknown else True
        if isinstance(formula, Exists):
            for values in product(self.domain, repeat=len(formula.variables)):
                new_assignment = assignment.copy()
                new_assignment.update(zip(formula.variables, values))
                evaluation = self.evaluate_formula(formula.right, new_assignment)
                if evaluation is True:
                    return True
                elif evaluation is None:
                    unknown = True
            return None if unknown else False

        raise TypeError(f"Unsupported formula type: {type(formula).__name__}")

    # Return whether the formula is true under the assignment
    def satisfies(self, formula, assignment):
        evaluation = self.evaluate_formula(formula, assignment)
        if evaluation is None:
            raise ValueError("Missing assignments")
        return evaluation