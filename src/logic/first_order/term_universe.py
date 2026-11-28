from itertools import product

from src.models.theory import DefaultTheory
from src.models.terms import Constant, Term, FunctionTerm, Variable


# The constants and function symbols used to build ground terms
class TermUniverse:
    def __init__(self, constants = None, function_symbols = None):
        if constants is None:
            constants = set()
        if function_symbols is None:
            function_symbols = set()
        self._check_constants_and_function_symbols(constants, function_symbols)
        self.constants = set(constants)
        self.function_symbols = set(function_symbols)

    @staticmethod
    def _check_constants_and_function_symbols(constants, function_symbols):
        if not isinstance(constants, set) or not isinstance(function_symbols, set):
            raise TypeError("constants and function_symbols must be set")
        for constant in constants:
            if not isinstance(constant, Constant):
                raise TypeError("constants must be Constant objects")
        for function in function_symbols:
            if not isinstance(function, tuple) or len(function) != 2:
                raise TypeError("Each function symbol must be a 2-tuple")
            name, arity = function
            if not isinstance(name, str) or not isinstance(arity, int) or isinstance(arity, bool):
                raise TypeError("Functions names must be str and arity must be int")
            Term.validate_name(name, "Function Symbol", None)
            if arity < 0:
                raise ValueError("Functions arity must be non-negative")

    # Collect the symbols from a theory
    def build(self, theory):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Theory must be DefaultTheory object")
        constants = theory.get_constants()
        function_symbols = theory.get_function_symbols()
        self._check_constants_and_function_symbols(constants, function_symbols)
        self.constants = set(constants)
        self.function_symbols = set(function_symbols)
        if not self.constants:
            used_names = {constant.name for constant in constants}
            used_names.update(name for name, _ in self.function_symbols)
            index = 0
            while f"C{index}" in used_names:
                index += 1
            self.constants.add(Constant(f"C{index}"))

    def get_constants(self):
        return set(self.constants)
    def get_function_symbols(self):
        return set(self.function_symbols)

    # Generate ground terms up to a given depth
    def generate_terms(self, max_depth):
        if not isinstance(max_depth, int) or isinstance(max_depth, bool):
            raise TypeError("max_depth must be an integer")
        if max_depth < 0:
            raise ValueError("max_depth must be non-negative")
        terms = set(constant for constant in self.constants)
        current_terms = set()
        for _ in range(max_depth):
            for name, arity in self.function_symbols:
                for term in product(terms, repeat=arity):
                    new_term = FunctionTerm(name, term)
                    current_terms.add(new_term)
            terms.update(current_terms)
            current_terms = set()
        return terms

    def get_ground_terms(self, max_depth):
        return self.generate_terms(max_depth)

    # All ways to replace the variables by ground terms
    def get_ground_substitutions(self, variables, max_depth):
        if not isinstance(max_depth, int) or isinstance(max_depth, bool):
            raise TypeError("max_depth must be an integer")
        if max_depth < 0:
            raise ValueError("max_depth must be non-negative")
        if not isinstance(variables, set):
            raise TypeError("variables must be set")
        for variable in variables:
            if not isinstance(variable, Variable):
                raise TypeError("variables must be Variable objects")
        ground_terms = self.get_ground_terms(max_depth)
        ground_substitutions = []
        for terms in product(ground_terms, repeat=len(variables)):
            substitution = dict()
            for variable, term in zip(variables, terms):
                substitution[variable] = term
            ground_substitutions.append(substitution)
        return ground_substitutions


