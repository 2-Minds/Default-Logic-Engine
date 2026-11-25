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

from src.logic.first_order.formula_normalization import FormulaNormalizer
from src.logic.first_order.standardization import rename_bound_variables


class PrenexNormalizer:
    @staticmethod
    #Public
    def to_prenex_normal_form(formula:Formula) -> Formula:
        if not isinstance(formula,Formula):
            raise TypeError ("Expected a Formula object")

        #Prepare the formula:
        #eliminate implications, move negations inward and remove redundant quantifiers
        formula = FormulaNormalizer.normalize_formula(formula)        
        
        #Standardize bound variables apart
        formula, _ = rename_bound_variables(formula)

        #Extract the quantifier prefix and the matrix
        prefix, matrix = PrenexNormalizer._extract_prefix(formula)

        #Rebuild the formula with all quantifiers at the beginning
        for quantifier, variable in reversed(prefix):
            matrix = quantifier((variable,), matrix)

        return matrix



    @staticmethod
    #Return the quantifier prefix and the quantifier-free matrix
    def  _extract_prefix(formula:Formula):
        #Atomic formulas and Boolean constants
        if isinstance(formula,(PredicateOrProposition,Equality,Truth,Falsity)):
            return [], formula

        #Negation 
        if isinstance(formula,(Negation)):
            if not isinstance(formula.right,(
                PredicateOrProposition,
                Equality,Truth,Falsity
            )):
                raise ValueError("Formula must be in negation normal form")

            return [], formula

        #quantifiers (forAll , Exists)
        if isinstance(formula,(ForAll,Exists)):
            body_prefix, matrix = (
                PrenexNormalizer._extract_prefix(formula.right)
            )

            current_prefix = [
                (type(formula), variable)
                for variable in formula.variables
            ]

            return current_prefix + body_prefix, matrix

        #conjuction and disjunction
        if isinstance(formula,(Conjunction,Disjunction)):
            left_prefix, left_matrix =(
                PrenexNormalizer._extract_prefix(formula.left)
            )
            right_prefix, right_matrix= (
                PrenexNormalizer._extract_prefix(formula.right)
            )

            prefix = left_prefix + right_prefix
            matrix =  type(formula)(left_matrix,right_matrix)
            return prefix,matrix

        raise TypeError(
            f"Unsupported formula type: {type(formula).__name__}"
        )
