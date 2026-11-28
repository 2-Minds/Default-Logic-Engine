from src.models.terms import Term, Variable

# Base class for all formulas
class Formula:
    def to_string(self):
        raise NotImplementedError

    def get_variables(self):
        raise NotImplementedError

    def get_free_variables(self):
        raise NotImplementedError

    def get_all_bound_variables(self):
        raise NotImplementedError

    def get_constants(self):
        raise NotImplementedError

    def get_function_symbols(self):
        raise NotImplementedError

    def get_predicates_or_propositions(self):
        raise NotImplementedError

    def substitute(self, substitution):
        raise NotImplementedError

    def __eq__(self, other):
        return (
                type(self) is type(other)
                and self.__dict__ == other.__dict__
        )

    def __hash__(self):
        return hash((type(self), frozenset(self.__dict__.items())))

    def __repr__(self):
        attributes = ", ".join(
            f"{key}={value!r}"
            for key, value in self.__dict__.items()
        )
        return f"{type(self).__name__}({attributes})"

    def __setattr__(self, name, value):
        if getattr(self, "_frozen", False):
            raise AttributeError(
                f"{type(self).__name__} attributes are immutable"
            )
        object.__setattr__(self, name, value)

    def _freeze(self):
        object.__setattr__(self, "_frozen", True)

# An atomic formula such as P(x) or P
class PredicateOrProposition(Formula):

    def __init__(self, name, arguments):
        Term.validate_name(name, "Predicate", "upper")

        try:
            arguments = tuple(arguments)
        except TypeError:
            raise TypeError("Predicate arguments must be iterable")

        for arg in arguments:
            if not isinstance(arg, Term):
                raise TypeError("Predicate arguments must be Terms")

        self.name = name
        self.arguments = arguments
        self._freeze()

    def to_string(self):
        if len(self.arguments) == 0:
            return self.name
        return f'{self.name}({", ".join(arg.to_string() for arg in self.arguments)})'

    def get_variables(self):
        variables = set()
        for arg in self.arguments:
            variables.update(arg.get_variables())
        return variables

    def get_free_variables(self):
        return self.get_variables()

    def get_all_bound_variables(self):
        return set()

    def get_constants(self):
        constants = set()
        for arg in self.arguments:
            constants.update(arg.get_constants())
        return constants

    def get_function_symbols(self):
        function_symbols = set()
        for arg in self.arguments:
            function_symbols.update(arg.get_function_symbols())
        return function_symbols

    def get_predicates_or_propositions(self):
        return {self.name}

    def substitute(self, substitution):
        Term.validate_substitution(substitution)
        arguments = tuple(arg.substitute(substitution) for arg in self.arguments)
        return PredicateOrProposition(self.name, arguments)

# Base class for formulas with a left and right side
class Binary(Formula):
    operand_type = Formula
    operator = None

    def __init__(self, left, right):
        if not isinstance(left, self.operand_type) or not isinstance(right, self.operand_type):
            raise TypeError(f"{type(self).__name__} operands must be {self.operand_type.__name__}")
        self.left = left
        self.right = right
        self._freeze()

    def to_string(self):
        return f'({self.left.to_string()} {self.operator} {self.right.to_string()})'

    def get_variables(self):
        return self.left.get_variables() | self.right.get_variables()

    def get_free_variables(self):
        return self.left.get_free_variables() | self.right.get_free_variables()

    def get_all_bound_variables(self):
        return self.left.get_all_bound_variables() | self.right.get_all_bound_variables()

    def get_constants(self):
        return self.left.get_constants() | self.right.get_constants()

    def get_function_symbols(self):
        return self.left.get_function_symbols() | self.right.get_function_symbols()

    def get_predicates_or_propositions(self):
        return self.left.get_predicates_or_propositions() | self.right.get_predicates_or_propositions()

    def substitute(self, substitution):
        Term.validate_substitution(substitution)
        return type(self)(self.left.substitute(substitution), self.right.substitute(substitution))

# Base class for formulas with one operand
class _Unary(Formula):
    operator = None

    def __init__(self, right):
        if not isinstance(right, Formula):
            raise TypeError(f"{type(self).__name__} operand must be a Formula")
        self.right = right
        self._freeze()

    def to_string(self):
        return f'({self.operator}{self.right.to_string()})'

    def get_variables(self):
        return self.right.get_variables()

    def get_free_variables(self):
        return self.right.get_free_variables()

    def get_all_bound_variables(self):
        return self.right.get_all_bound_variables()

    def get_constants(self):
        return self.right.get_constants()

    def get_function_symbols(self):
        return self.right.get_function_symbols()

    def get_predicates_or_propositions(self):
        return self.right.get_predicates_or_propositions()

    def substitute(self, substitution):
        Term.validate_substitution(substitution)
        return type(self)(self.right.substitute(substitution))

# Base class for quantified formulas
class Quantifier(Formula):
    operator = None

    def __init__(self, variables, right):
        try:
            variables = tuple(variables)
        except TypeError:
            raise TypeError("Quantifier variables must be iterable")
        if not variables:
            raise ValueError("A quantifier must bind at least one variable")
        if len(variables) != len(set(variables)):
            raise ValueError("Quantifier variables must be unique")
        if not isinstance(right, Formula):
            raise TypeError(f"{type(self).__name__} operand must be a Formula")
        for variable in variables:
            if not isinstance(variable, Variable):
                raise TypeError(f"{type(self).__name__} operands must be Variables")
        self.right = right
        self.variables = variables
        self._freeze()

    def to_string(self):
        return f'{self.operator} {", ".join(variable.to_string() for variable in self.variables)} {self.right.to_string()}'

    def get_variables(self):
        return self.right.get_variables()

    def get_free_variables(self):
        return self.right.get_free_variables() - set(self.variables)

    def get_all_bound_variables(self):
        return set(self.variables) | self.right.get_all_bound_variables()

    def get_bound_variables(self):
        return set(self.variables)

    def get_constants(self):
        return self.right.get_constants()

    def get_function_symbols(self):
        return self.right.get_function_symbols()

    def get_predicates_or_propositions(self):
        return self.right.get_predicates_or_propositions()

    @staticmethod
    def _fresh_variable(variable, formula, substitution):
        used_names = {v.name for v in formula.get_variables()}

        for key in substitution:
            used_names.add(key.name)

        for term in substitution.values():
            used_names.update(v.name for v in term.get_variables())

        index = 1
        while f"{variable.name}_{index}" in used_names:
            index += 1

        return Variable(f"{variable.name}_{index}")

    def substitute(self, substitution):
        Term.validate_substitution(substitution)

        allowed_substitution = {
            variable: term
            for variable, term in substitution.items()
            if variable not in self.variables
        }

        variables_to_rename = set()

        for variable, term in allowed_substitution.items():
            if variable in self.right.get_free_variables():
                variables_to_rename.update(
                    term.get_variables() & set(self.variables)
                )

        renamed_variables = list(self.variables)
        renamed_body = self.right

        for variable in variables_to_rename:
            fresh = self._fresh_variable(
                variable, renamed_body, allowed_substitution
            )

            renamed_body = renamed_body.substitute({variable: fresh})

            index = renamed_variables.index(variable)
            renamed_variables[index] = fresh

        substituted_body = renamed_body.substitute(allowed_substitution)

        return type(self)(renamed_variables, substituted_body)

# Base class for Truth and Falsity
class BooleanConstant(Formula):
    def get_variables(self):
        return set()

    def get_free_variables(self):
        return set()

    def get_all_bound_variables(self):
        return set()

    def get_constants(self):
        return set()

    def get_function_symbols(self):
        return set()

    def get_predicates_or_propositions(self):
        return set()

    def substitute(self, substitution):
        Term.validate_substitution(substitution)
        return self

# Equality between two terms
class Equality(Binary):
    operand_type = Term
    operator = '='

    def get_free_variables(self):
        return self.get_variables()

    def get_all_bound_variables(self):
        return set()

    def get_predicates_or_propositions(self):
        return set()

# Not
class Negation(_Unary):
    operator = "¬"

# And
class Conjunction(Binary):
    operator = "∧"

# Or
class Disjunction(Binary):
    operator = "∨"

# Implies
class Implication(Binary):
    operator = "→"

# If and only if
class Equivalence(Binary):
    operator = "↔"

# Universal quantifier
class ForAll(Quantifier):
    operator = "∀"

# Existential quantifier
class Exists(Quantifier):
    operator = "∃"

# The constant true
class Truth(BooleanConstant):
    def __init__(self):
        self._freeze()

    def to_string(self):
        return "⊤"

# The constant false
class Falsity(BooleanConstant):
    def __init__(self):
        self._freeze()

    def to_string(self):
        return "⊥"