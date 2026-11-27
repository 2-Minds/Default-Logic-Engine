from src.models.formulas import (
    Formula,
    PredicateOrProposition,
    Equality,
    Negation,
    Conjunction,
    Disjunction,
    ForAll,
    Truth,
    Falsity,
    Exists
)
from src.models.clause import Clause
from src.logic.first_order.formula_normalization import FormulaNormalizer
from src.logic.first_order.prenex_normal_form import PrenexNormalizer
from src.logic.first_order.skolemization import Skolemizer

class Clausifier:

    #Convert a first-order logic formula into a set of clauses
    @staticmethod
    def clausify(formula:Formula) -> Formula:
        if not isinstance(formula,Formula):
            raise TypeError("Expected a Formula object")

        #normalize the formula
        formula = FormulaNormalizer.normalize_formula(formula)

        #convert to prenex normal form and Eliminate existential quantifiers(Skolemization)
        formula = Skolemizer.skolemize(formula)

        #simplify boolean constants
        formula = Clausifier._simplify_boolean_constants(formula)

        #remove universal quantifiers
        formula = Clausifier._remove_universal_quantifiers(formula)

        #Convert the formula into CNF
        cnf = Clausifier._to_cnf(formula)

        #Extract Clause objects.
        return Clausifier._extract_clauses(cnf)


    @staticmethod
    #Simplify negations of Boolean constants (transform it to NNF : Negation Normal From)
    def _simplify_boolean_constants(formula:Formula) -> Formula:
        #negation
        if isinstance(formula,Negation):
            body = Clausifier._simplify_boolean_constants(formula.right)

            if isinstance(body,Truth):
                return Falsity()

            if isinstance(body,Falsity):
                return Truth()

            return Negation(body)

        #conjunction
        if isinstance(formula, Conjunction):
            left = Clausifier._simplify_boolean_constants(formula.left)
            right = Clausifier._simplify_boolean_constants(formula.right)
            #If either side is False, the entire AND is always False
            if isinstance(left, Falsity) or isinstance(right, Falsity):
                return Falsity()
            #if one side is True, keep the other subformula (because both sides must be True)
            if isinstance(left, Truth):
                return right
            if isinstance(right, Truth):
                return left
            return Conjunction(left, right)

        # disjunction
        if isinstance(formula, Disjunction):
            left = Clausifier._simplify_boolean_constants(formula.left)
            right = Clausifier._simplify_boolean_constants(formula.right)
            
            # If either side is True, the entire OR is always True
            if isinstance(left, Truth) or isinstance(right, Truth):
                return Truth()
            #If one side is False, drop it and keep the other subformula
            if isinstance(left, Falsity):
                return right
            if isinstance(right, Falsity):
                return left
            return Disjunction(left, right)


        #quantifiers (forAll , exists)
        if isinstance(formula,(Exists,ForAll)):
            body = Clausifier._simplify_boolean_constants(formula.right)

            return type(formula)(formula.variables,body)

        return formula
    @staticmethod
    #remove the universal quantifiers
    def _remove_universal_quantifiers(formula:Formula) -> Formula:

        #quantifier forALl
        if isinstance(formula,ForAll):
            return Clausifier._remove_universal_quantifiers(formula.right)

        if isinstance(formula, Exists):
            raise ValueError(
                "Existential quantifier found. "
                "Skolemization must be performed first."
            )  
        #conjuction and disjunction
        if isinstance(formula,(Conjunction,Disjunction)):
            left = Clausifier._remove_universal_quantifiers(formula.left)       
            right = Clausifier._remove_universal_quantifiers(formula.right)

            return type(formula)(left,right)  


        #Negatsion
        if isinstance(formula, Negation):
            return Negation(
                Clausifier._remove_universal_quantifiers(
                    formula.right
                )
            )    

        return formula

    @staticmethod
    #Convert a quantifier-free formula in NNF into CNF(Conjective Normal Form)
    def _to_cnf(formula: Formula) -> list[frozenset]:
        #atomic formulas and equality 
        if isinstance(formula,(PredicateOrProposition,Equality)):
            return [frozenset({formula})]

        # Negated atomic formulas.
        if isinstance(formula, Negation):

            if not isinstance(
                formula.right,
                (PredicateOrProposition, Equality)
            ):
                raise ValueError(
                    "Negation must apply directly to an atom."
                )
            return [frozenset({formula})]

        #if formula is true : conjunction of zero clauses
        if isinstance(formula,Truth):
            return []

        #if formula is false: conjunction of one empty clause
        if isinstance(formula,Falsity):
            return [frozenset()]

        #Conjunction: concatenate the clauses
        if isinstance(formula,Conjunction):
            left_cnt = Clausifier._to_cnf(formula.left)
            right_cnt = Clausifier._to_cnf(formula.right)

            return left_cnt + right_cnt

        #Disjunction : distribute OR over AND
        if isinstance(formula,Disjunction):
           left_cnt = Clausifier._to_cnf(formula.left)
           right_cnt = Clausifier._to_cnf(formula.right)

           return Clausifier._distribute_or(
               left_cnt,right_cnt
           )

        if isinstance(formula,(ForAll,Exists)):
            raise ValueError(
                "Quantifiers must be removed before CNF conversion."
            )

        raise TypeError(
            f"Unsupported formula type: {type(formula).__name__}"
        )

    #Distribute OR over AND
    @staticmethod
    def _distribute_or(left_cnf: list[frozenset],
        right_cnf: list[frozenset]) -> list[frozenset]:

        #True or anything = true
        if not left_cnf or not right_cnf:
            return []

        result =[]

        for left_clause in  left_cnf:
            for right_clause in right_cnf:
                #A or B : combines their literals
                combined_clause = left_clause | right_clause

                result.append(combined_clause)

        return result

    @staticmethod
    #Convert the internal CNF representation into a set of Clause objects.
    def _extract_clauses(cnf: list[frozenset]) -> set[Clause]:
                return {
            Clause(literals)
            for literals in cnf
        }

