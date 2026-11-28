from src.models.formulas import (
    Formula,
    PredicateOrProposition,
    Equality,
    Negation,
    Conjunction,
    Disjunction,
    ForAll,
    Exists,
    Truth,
    Falsity
)

from src.models.terms import Constant, FunctionTerm
from src.logic.first_order.prenex_normal_form import PrenexNormalizer

class Skolemizer:

    #Convert a formula into Skolem form by eliminating existential quantifier
    @staticmethod
    def skolemize(formula : Formula) -> Formula:
        
        if not isinstance(formula,Formula):
            raise TypeError("Expected a Formula object")
        
        #convert the formula to prenex normal form
        formula = PrenexNormalizer.to_prenex_normal_form(formula)

        #Collect existing constant and function names in formula
        used_names = {
            constant.name for constant in formula.get_constants()
        }
        used_names.update(
            name for name, _ in formula.get_function_symbols()
        )
        #Eliminate existential quantifiers
        return Skolemizer._skolemize(
            formula,
            universal_variables=[],
            used_names=used_names
        )

    @staticmethod
    def _skolemize(formula:Formula,universal_variables: list,used_names: set) -> Formula:

        #quantifier forAll
        if isinstance(formula,ForAll):
            # Add these universal variables to the list 
            updated_universals = universal_variables + list(formula.variables)

            # Recursively skolemize the inner body
            body = Skolemizer._skolemize(
                formula.right,
                updated_universals,
                used_names
            )

            return ForAll(formula.variables,body)
        
        #quantifier exists
        if isinstance(formula,Exists):
            substitution = {}

            for variable in formula.variables:

                #generate a fresh name
                name = Skolemizer._generate_skolem_name(used_names)

                if not universal_variables:
                    # No preceding universal variables so use a skolem constant
                    skolem_term = Constant(name)
                else:
                    #Preceding universal variables exist ,use a skolem function
                    skolem_term = FunctionTerm(
                        name,
                        universal_variables
                    )

                #Replace the existential variables in the body with skolem term
                substitution[variable] = skolem_term

            body = formula.right.substitute(substitution)

            #Continue processing
            return Skolemizer._skolemize(body,universal_variables,used_names)


        #Conjection and Disjunction
        if isinstance(formula,(Conjunction,Disjunction)):
            return type(formula)(
                Skolemizer._skolemize(
                    formula.left,universal_variables,used_names
                ),
                Skolemizer._skolemize(
                    formula.right,universal_variables,used_names
                )
            )

        #Atomic formulas ,negated atoms and boolean constants
        if isinstance(formula,(PredicateOrProposition,Negation,Truth,Falsity,Equality)):
            return formula

        raise TypeError(
            f"Unsupported formula type: {type(formula).__name__}"
        )


    @staticmethod
    # Generate a Skolem symbol name
    def _generate_skolem_name(used_names:set) -> str:
        index = 1

        while f"skolem_{index}" in used_names:
            index += 1

        name = f"Skolem_{index}"
        used_names.add(name)

        return name

