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
    Falsity
)

class FormulaNormalizer:
    @staticmethod
    #Apply formula simplifications and quantifier transformations
    def normalize_formula(formula:Formula) -> Formula:
        
        if not isinstance(formula,Formula):
            raise TypeError("Expected a Formula object.")

        #eliminating implications and moving negations inward
        formula = FormulaNormalizer.move_negations_inward(formula)
        #removing redundant quantifiers
        formula = FormulaNormalizer.remove_redundant_quantifiers(formula)
        return formula


    # Replace implications and equivalences
    @staticmethod
    def eliminate_implications(formula: Formula) -> Formula:
        if not isinstance(formula, Formula):
            raise TypeError("Expected a Formula object.")

        # Atomic formulas and Boolean constants
        if isinstance(formula, (
            PredicateOrProposition,
            Equality,
            Truth,
            Falsity
        )):
            return formula

        # Negation
        if isinstance(formula, Negation):
            return Negation(
                FormulaNormalizer.eliminate_implications(formula.right)
            )

        # Conjunction and disjunction
        if isinstance(formula, (Conjunction, Disjunction)):
            left = FormulaNormalizer.eliminate_implications(formula.left)
            right = FormulaNormalizer.eliminate_implications(formula.right)
            return type(formula)(left, right)

        # Implication:
        if isinstance(formula, Implication):
            left = FormulaNormalizer.eliminate_implications(formula.left)
            right = FormulaNormalizer.eliminate_implications(formula.right)
            return Disjunction(
                Negation(left),
                right
            )

        # Equivalence: 
        if isinstance(formula, Equivalence):
            left = FormulaNormalizer.eliminate_implications(formula.left)
            right = FormulaNormalizer.eliminate_implications(formula.right)
            return Conjunction(
                Disjunction(Negation(left), right),
                Disjunction(Negation(right), left)
            )

        # Universal and existential quantifiers
        if isinstance(formula, (ForAll, Exists)):
            body = FormulaNormalizer.eliminate_implications(formula.right)
            return type(formula)(formula.variables, body)

        raise TypeError(
            f"Unsupported formula type: {type(formula).__name__}"
        )

    @staticmethod
    #pushes negations inward using De Morgan's laws and quantifier duality
    def move_negations_inward(formula : Formula) -> Formula:
        if not isinstance(formula,Formula):
            raise TypeError("Expected a formula object")

        #eliminate implication and equivalence 
        formula = FormulaNormalizer.eliminate_implications(formula)
        
        return FormulaNormalizer._push_negation(formula, negate=False)

    @staticmethod
    def _push_negation(formula:Formula, negate:bool) -> Formula :

        #atomic formula 
        if isinstance(formula,(PredicateOrProposition,Equality)):
            if negate:
                return Negation(formula)
            return formula

        #Boolean constants
        if isinstance(formula,(Truth,Falsity)):
            if negate:
                return Negation(formula)
            return formula

        #negation
        if isinstance(formula,Negation):
            #Toggle the negate flag (¬¬A = A)
            return FormulaNormalizer._push_negation(formula.right,not negate)

        #binary operators
        if isinstance(formula,(Disjunction,Conjunction)):
            left = FormulaNormalizer._push_negation(
                formula.left, negate
            )
            right = FormulaNormalizer._push_negation(
                formula.right, negate
            )

            if negate:
                if isinstance(formula,Conjunction):
                    return Disjunction(left,right)
                return Conjunction(left,right)
            return type(formula)(left,right)
        
        # quantifiers (forAll , exists)
        if isinstance(formula,(ForAll,Exists)):
            body  = FormulaNormalizer._push_negation(formula.right,negate)

            if negate:
                if isinstance(formula,ForAll):
                    return Exists(formula.variables,body)
                return ForAll(formula.variables,body)
            return type(formula)(formula.variables,body)

        raise TypeError(
            f"Unsupported formula type: {type(formula).__name__}"
        )

    @staticmethod
    #remove unnecessary quantifier (remove unused bound variables)
    def remove_redundant_quantifiers(formula:Formula) -> Formula:
        if not isinstance(formula,Formula):
            raise TypeError("Expected a formula object")

        #atomic formulas and boolean constants
        if isinstance(formula,(PredicateOrProposition,Equality,Truth,Falsity)):
            return formula

        #Negation
        if isinstance(formula,Negation):
            right = FormulaNormalizer.remove_redundant_quantifiers(formula.right)
            return Negation(right)

        #baniry operators
        if isinstance(formula,(Conjunction,Disjunction,Equivalence,Implication)):
            left = FormulaNormalizer.remove_redundant_quantifiers(formula.left)
            right = FormulaNormalizer.remove_redundant_quantifiers(formula.right)

            return type(formula)(left,right)

        #quantifiers (forAll ,exists)
        if isinstance(formula,(ForAll,Exists)):
            # First simplify the scope of the quantifier
            body = FormulaNormalizer.remove_redundant_quantifiers(formula.right)

            # Find variables that occur free in the scope
            free_variables =body.get_free_variables()

            # Keep only variables that actually occur free
            remaining_variables = [
                variable
                for variable in formula.variables
                if variable in free_variables
            ]

            # If no variable remains, remove the quantifier
            if not remaining_variables:
                return body

            return type(formula)(remaining_variables, body)

        raise TypeError(
            f"Unsupported formula type: {type(formula).__name__}"
        )    



if __name__ == "__main__":  
    from src.models.terms import Variable, Constant
    from src.models.formulas import (
        PredicateOrProposition,
        Negation,
        Conjunction,
        Disjunction,
        ForAll,
        Exists
    )
    from src.logic.first_order.formula_normalization import FormulaNormalizer

    x = Variable("x")
    y = Variable("y")
    a = Constant("a")

    P_x = PredicateOrProposition("P", [x])
    P_a = PredicateOrProposition("P", [a])

    # TEST 1: Remove a completely unused variable
    formula1 = ForAll([x], P_a)
    result1 = FormulaNormalizer.remove_redundant_quantifiers(formula1)

    print("Test 1:", result1.to_string())
    # Expected: P(a)

    # TEST 2: Keep a variable that occurs free
    formula2 = ForAll([x], P_x)
    result2 = FormulaNormalizer.remove_redundant_quantifiers(formula2)

    print("Test 2:", result2.to_string())
    # Expected: ∀ x P(x)

    # TEST 3: Remove only the unused variable
    formula3 = ForAll([x, y], P_x)
    result3 = FormulaNormalizer.remove_redundant_quantifiers(formula3)

    print("Test 3:", result3.to_string())
    # Expected: ∀ x P(x)

    # TEST 4: Nested quantifiers
    formula4 = ForAll([x], Exists([y], P_x))
    result4 = FormulaNormalizer.remove_redundant_quantifiers(formula4)

    print("Test 4:", result4.to_string())
    # Expected: ∀ x P(x)

    # TEST 5: Complete pipeline
    formula5 = Negation(ForAll(
        [x],
        Conjunction(P_x, PredicateOrProposition("Q", [x]))
    ))

    result5 = FormulaNormalizer.normalize_formula(formula5)

    print("Test 5:", result5.to_string())
    # Expected: ∃ x (¬P(x) ∨ ¬Q(x))
    
 