from src.models.terms import Term, Variable, Constant, FunctionTerm

from src.models.formulas import (
    Formula,
    PredicateOrProposition,
    Equality,
    Negation,
    Conjunction,
    Disjunction,
    Implication,
    Equivalence,
    ForAll,
    Exists,
    Truth,
    Falsity,
)

from src.models.default_rule import DefaultRule
from src.models.theory import DefaultTheory

# Stores the result (errors and warnings) of a validation operation
class ValidationResult:
    #Stores the result of a validation operation.

    def __init__(self):
        self.errors = []
        self.warnings = []

    @property
    def is_valid(self):
        #if the result contains errors then is invalid(false)
        return len(self.errors) == 0

    def add_error(self, message):
        self.errors.append(message)

    def add_warning(self, message):
        self.warnings.append(message)

    def __bool__(self):
        return self.is_valid

    def __str__(self):
        if self.is_valid:
            return "Validation successful"

        return "Validation failed:\n" + "\n".join(self.errors)

# Validates terms, formulas, default rules and default theories.
# Targets general first-order Reiter default logic.
class Validator:
    #PUBLIC METHODS

    #Validate a term
    def validate_term(self, term):
        result = ValidationResult()
        signatures = {}

        self._validate_term(
            term,
            result,
            context="Term",
            signatures=signatures
        )

        return result

    #Validate a formula
    def validate_formula(self, formula):
        result = ValidationResult()
        signatures = {}

        self._validate_formula(
            formula,
            result,
            context="Formula",
            signatures=signatures
        )

        return result

    #Validate a complete default rule.
    def validate_default(self, default):
        result = ValidationResult()
        signatures = {}

        self._validate_default(
            default,
            result,
            context="Default",
            signatures=signatures
        )

        return result

    #Validate a complete default theory
    def validate_theory(self, theory):
        result = ValidationResult()
        # Ensure the object is a DefaultTheory instance
        if not isinstance(theory, DefaultTheory):
            result.add_error(
                "Theory must be a DefaultTheory object."
            )
            return result

        # Shared signatures ensure consistency
        # across every expression in the theory
        signatures = {}

        # Validate facts
        for fact in theory.get_facts():

            context = f"Fact '{fact.to_string()}'"

            self._validate_formula(
                fact,
                result,
                context=context,
                signatures=signatures
            )

            # In standard first-order Reiter default logic,
            # facts in W must be closed formulas
            if isinstance(fact, Formula):
                free_variables = self._get_free_variables(fact)

                if free_variables:
                    variable_names = sorted(
                        variable.name
                        for variable in free_variables
                    )

                    result.add_error(
                        f"{context} contains free variables: "
                        f"{', '.join(variable_names)}. "
                        "Facts in a standard Reiter default theory "
                        "must be closed formulas."
                    )

        # Validate defaults
        for default in theory.get_defaults():

            self._validate_default(
                default,
                result,
                context=f"Default '{default.to_string()}'",
                signatures=signatures
            )

        return result

    #PRIVATE HELPERS

    #validate a term 
    def _validate_term(
        self,
        term,
        result,
        context,
        signatures
    ):
        #check if term is variable or constant
        if isinstance(term, (Variable, Constant)):
            return

        #check if term is function
        if isinstance(term, FunctionTerm):

            # A function symbol must always have
            # the same number of arguments.
            self._register_symbol(
                name=term.name,
                arity=len(term.arguments),
                symbol_type="function",
                context=context,
                result=result,
                signatures=signatures
            )

            # Validate every argument recursively.
            for argument in term.arguments:

                self._validate_term(
                    argument,
                    result,
                    context=context,
                    signatures=signatures
                )

            return

        #record an error if term is not a supported Term type 
        result.add_error(
            f"{context}: unsupported or invalid term type "
            f"'{type(term).__name__}'."
        )


    #Formula validation  
    def _validate_formula(
        self,
        formula,
        result,
        context,
        signatures
    ):
        ## Ensure the object is a valid Formula instance
        if not isinstance(formula, Formula):
            result.add_error(
                f"{context}: expected a Formula object, "
                f"got '{type(formula).__name__}'."
            )
            return

        #check if formula is Truth or Falsity 
        if isinstance(formula, (Truth, Falsity)):
            return

        # Check if formula is a Predicate or Proposition (contains terms as arguments)
        if isinstance(formula, PredicateOrProposition):
            # Register the symbol (a 0 arity predicate represents a proposition)
            self._register_symbol(
                name=formula.name,
                arity=len(formula.arguments),
                symbol_type="proposition",
                context=context,
                result=result,
                signatures=signatures
            )

            # Validate every argument (does nothing if arguments is empty)
            for argument in formula.arguments:
                self._validate_term(
                    argument,
                    result,
                    context=context,
                    signatures=signatures
                )

            return

        #check if the formula is an Equality  comparing two terms.
        if isinstance(formula, Equality):

            self._validate_term(
                formula.left,
                result,
                context=context,
                signatures=signatures
            )

            self._validate_term(
                formula.right,
                result,
                context=context,
                signatures=signatures
            )

            return

        # check if the formula is a Negation with one formula operand.
        if isinstance(formula, Negation):

            self._validate_formula(
                formula.right,
                result,
                context=context,
                signatures=signatures
            )

            return

        #check if the formula is a Binary logical connectives with two operands.
        binary_operators = (
            Conjunction,
            Disjunction,
            Implication,
            Equivalence
        )

        if isinstance(formula, binary_operators):

            self._validate_formula(
                formula.left,
                result,
                context=context,
                signatures=signatures
            )

            self._validate_formula(
                formula.right,
                result,
                context=context,
                signatures=signatures
            )

            return

        # Check if the formula is a quantifier (ForAll or Exists)
        if isinstance(formula, (ForAll, Exists)):
            # Ensure at least one variable is bound
            if not formula.variables:
                result.add_error(
                    f"{context}: a quantifier must bind "
                    "at least one variable."
                )

            # Check that all bound items are Variable objects
            if not all(
                isinstance(variable, Variable)
                for variable in formula.variables
            ):
                result.add_error(
                    f"{context}: quantifier variables "
                    "must be Variable objects."
                )

            #check if formula has duplicate variables inside the same quantifier.
            if len(formula.variables) != len(set(formula.variables)):
                result.add_error(
                    f"{context}: duplicate variables "
                    "inside the same quantifier."
                )
            # Recursively validate the quantified inner formula
            self._validate_formula(
                formula.right,
                result,
                context=context,
                signatures=signatures
            )

            return

        # Reject unknown Formula subclasses.
        result.add_error(
            f"{context}: unsupported formula type "
            f"'{type(formula).__name__}'."
        )

 
    # Default rule validation
    # (Validate the three components of a default : prerequisite ,justifications and conclusion)
    def _validate_default(
        self,
        default,
        result,
        context,
        signatures
    ):

        #Ensure the object is a valid DefaultRule instance
        if not isinstance(default, DefaultRule):
            result.add_error(
                f"{context}: expected a DefaultRule object."
            )
            return

        # Validate the prerequisite.
        self._validate_formula(
            default.prerequisite,
            result,
            context=f"{context}, prerequisite",
            signatures=signatures
        )

        # Validate every justification.
        for justification in default.justifications:

            self._validate_formula(
                justification,
                result,
                context=f"{context}, justification",
                signatures=signatures
            )

        # Validate the conclusion.
        self._validate_formula(
            default.conclusion,
            result,
            context=f"{context}, conclusion",
            signatures=signatures
        )

  
    ##Ensure that a symbol always has the same arity
    def _register_symbol(
        self,
        name,
        arity,
        symbol_type,
        context,
        result,
        signatures
    ):     
        # Create a unique key combining the symbol type and name
        key = (symbol_type, name)

        # If symbol is seen for the first time, save its arity
        if key not in signatures:

            signatures[key] = arity
            return

        # Get the previously saved arity for this symbol
        previous_arity = signatures[key]

        # Check if the current arity matches the previous arity
        if previous_arity != arity:

            result.add_error(
                f"{context}: {symbol_type} '{name}' "
                f"is used with arity {arity}, but it was "
                f"previously used with arity {previous_arity}."
            )

    
    # Return the free variables of a formula
    def _get_free_variables(self, formula):

        #if the formula is Truth or Falsity return an empty set (They have no variables)
        if isinstance(formula, (Truth, Falsity)):
            return set()

        return formula.get_free_variables()