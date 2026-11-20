class Term:
    def to_string(self):
        raise NotImplementedError

    def get_variables(self):
        raise NotImplementedError

    def get_constants(self):
        raise NotImplementedError

    def get_function_symbols(self):
        raise NotImplementedError

    def substitute(self, substitution):
        raise NotImplementedError

    def __setattr__(self, name, value):
        if getattr(self, "_frozen", False):
            raise AttributeError(
                f"{type(self).__name__} attributes are immutable"
            )
        object.__setattr__(self, name, value)

    @staticmethod
    def validate_substitution(substitution):
        if not isinstance(substitution, dict):
            raise TypeError("Substitution must be a dictionary")

        for variable, term in substitution.items():
            if not isinstance(variable, Variable):
                raise TypeError("Substitution keys must be Variables")

            if not isinstance(term, Term):
                raise TypeError("Substitution values must be Terms")

    @staticmethod
    def validate_name(name, symbol_type, case=None):
        if not isinstance(name, str):
            raise TypeError(f"{symbol_type} name must be a string")

        if not name.strip():
            raise ValueError(f"{symbol_type} name must not be empty")

        if case == "lower" and name != name.lower():
            raise ValueError(f"{symbol_type} name must be lowercase")

        if case == "upper" and not name[0].isupper():
            raise ValueError(f"{symbol_type} name must start with an uppercase letter")

class Variable(Term):
    def __init__(self, name):
        Term.validate_name(name, "Variable", "lower")
        self.name = name
        object.__setattr__(self, "_frozen", True)

    def to_string(self):
        return self.name

    def get_variables(self):
        return {self}

    def get_constants(self):
        return set()

    def get_function_symbols(self):
        return set()

    def __eq__(self, other):
        return isinstance(other, Variable) and self.name == other.name

    def __hash__(self):
        return hash((Variable, self.name))

    def substitute(self, substitution):
        self.validate_substitution(substitution)

        if self in substitution:
            return substitution[self]

        return self

    def __repr__(self):
        return f'Variable({self.name!r})'

class Constant(Term):
    def __init__(self, name):
        if not isinstance(name, str):
            raise TypeError('A constant must be a string')
        if not name.strip():
            raise ValueError('A constant must not be empty')
        self.name = name
        object.__setattr__(self, "_frozen", True)

    def to_string(self):
        return self.name

    def get_variables(self):
        return set()

    def get_constants(self):
        return {self}

    def get_function_symbols(self):
        return set()

    def __eq__(self, other):
        return isinstance(other, Constant) and self.name == other.name

    def __hash__(self):
        return hash((Constant, self.name))

    def substitute(self, substitution):
        self.validate_substitution(substitution)
        return self

    def __repr__(self):
        return f'Constant({self.name!r})'

class FunctionTerm(Term):
    def __init__(self, name, arguments):
        if not isinstance(name, str):
            raise TypeError('Function name must be a string')
        if not name.strip():
            raise ValueError('Function name must not be empty')
        try:
            arguments = tuple(arguments)
        except TypeError:
            raise TypeError("Function arguments must be iterable")
        for arg in arguments:
            if not isinstance(arg, Term):
                raise TypeError('Function arguments must be Terms')
        self.name = name
        self.arguments = arguments
        object.__setattr__(self, "_frozen", True)

    def to_string(self):
        args = ", ".join(arg.to_string() for arg in self.arguments)
        return self.name + "(" + args + ")"

    def get_variables(self):
        variables = set()
        for arg in self.arguments:
            variables.update(arg.get_variables())
        return variables

    def get_constants(self):
        constants = set()
        for arg in self.arguments:
            constants.update(arg.get_constants())
        return constants

    def get_function_symbols(self):
        functions = {self.name}
        for arg in self.arguments:
            functions.update(arg.get_function_symbols())

        return functions

    def __eq__(self, other):
        return isinstance(other, FunctionTerm) and self.name == other.name and self.arguments == other.arguments

    def __hash__(self):
        return hash((FunctionTerm, self.name, self.arguments))

    def substitute(self, substitution):
        self.validate_substitution(substitution)
        arguments = tuple(arg.substitute(substitution) for arg in self.arguments)
        return FunctionTerm(self.name, arguments)

    def __repr__(self):
        return f'FunctionTerm({self.name!r}, {self.arguments!r})'