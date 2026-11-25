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





if __name__ == "__main__":

    from src.models.terms import Variable,Constant
    from src.models.formulas import (
        PredicateOrProposition,
        Equality,
        Negation,
        Conjunction,
        Disjunction,
        ForAll,
        Exists,
        Truth,
        Falsity,
        Implication
    )

    x = Variable("x")
    y = Variable("y")

    P = PredicateOrProposition("P", [x])
    Q = PredicateOrProposition("Q", [x])
    R = PredicateOrProposition("R", [x])
    S = PredicateOrProposition("S", [x])

    def run_test(number, description, formula, expected_count):
        clauses = Clausifier.clausify(formula)

        assert len(clauses) == expected_count, (
            f"Test {number}: expected {expected_count} clauses, "
            f"got {len(clauses)}."
        )

        print(f"\nTEST {number}: {description}")
        print("Original:", formula.to_string())

        for clause in clauses:
            print(
                "Clause:",
                " OR ".join(
                    literal.to_string()
                    for literal in clause.literals
                ) or "EMPTY CLAUSE"
            )

        print("PASSED")
        return clauses

    # Test 1: Simple atomic formula
    run_test(
        1,
        "Atomic formula",
        P,
        1
    )

    # Test 2: Implication
    run_test(
        2,
        "Implication elimination",
        Implication(P, Q),
        1
    )

    # Test 3: Conjunction
    run_test(
        3,
        "Conjunction",
        Conjunction(P, Q),
        2
    )

    # Test 4: Disjunction
    run_test(
        4,
        "Disjunction",
        Disjunction(P, Q),
        1
    )

    # Test 5: OR over AND
    run_test(
        5,
        "Distribution",
        Disjunction(
            P,
            Conjunction(Q, R)
        ),
        2
    )

    # Test 6: Both sides contain conjunctions
    run_test(
        6,
        "Multiple distribution",
        Disjunction(
            Conjunction(P, Q),
            Conjunction(R, S)
        ),
        4
    )

    # Test 7: Universal quantifier
    run_test(
        7,
        "Universal quantifier removal",
        ForAll(
            [x],
            Implication(P, Q)
        ),
        1
    )

    # Test 8: Existential quantifier
    run_test(
        8,
        "Skolemization",
        Exists(
            [x],
            PredicateOrProposition("P", [x])
        ),
        1
    )

    # Test 9: Universal followed by existential
    run_test(
        9,
        "Skolem function dependency",
        ForAll(
            [x],
            Exists(
                [y],
                PredicateOrProposition("R", [x, y])
            )
        ),
        1
    )

    # Test 10: Conjunction inside an existential formula
    run_test(
        10,
        "Skolemization followed by conjunction",
        Exists(
            [x],
            Conjunction(
                PredicateOrProposition("P", [x]),
                PredicateOrProposition("Q", [x])
            )
        ),
        2
    )

    # Test 11: True
    clauses_true = Clausifier.clausify(Truth())

    assert clauses_true == set()

    print("\nTEST 11: Truth")
    print("PASSED")

    # Test 12: False
    clauses_false = Clausifier.clausify(Falsity())

    assert clauses_false == {Clause(set())}

    print("\nTEST 12: Falsity")
    print("PASSED")

    # Test 13: Equality
    equality = Equality(x, y)

    run_test(
        13,
        "Equality",
        ForAll([x], equality),
        1
    )

    # Test 14: Negated equality
    run_test(
        14,
        "Negated equality",
        Negation(Equality(x, y)),
        1
    )

    print("\nALL 14 TESTS PASSED!")

   # Test 15: Negated Universal Quantifier
# ¬∀x P(x) -> ∃x ¬P(x) -> ¬P(c1)

    clauses_15 = run_test(
        15,
        "Negated ForAll becomes Skolem constant",
        Negation(ForAll([x], P)),
        1
    )

    lit_15 = next(iter(next(iter(clauses_15)).literals))

    assert isinstance(lit_15, Negation)
    assert isinstance(lit_15.right.arguments[0], Constant), (
        "Expected a Skolem constant, not a variable!"
    )
    # Test 16: Existential on left of Implication ((∃x P(x)) -> Q(y) -> ∀x (¬P(x) ∨ Q(y)))
    clauses_16 = run_test(
        16,
        "Existential on left of implication becomes universal",
        Implication(Exists([x], P), PredicateOrProposition("Q", [y])),
        1
    )

# Test 17: Variable name collision

    clauses_17 = run_test(
        17,
        "Colliding existential variables get distinct Skolem constants",
        Conjunction(Exists([x], P), Exists([x], Q)),
        2
    )

    skolem_constants = set()

    for clause in clauses_17:
        literal = next(iter(clause.literals))
        skolem_constants.update(literal.get_constants())

    assert len(skolem_constants) == 2, (
        "Expected two distinct Skolem constants!"
    )

    # Test 18: Existential before Universal (∃y ∀x R(x, y) -> R(x, c1))
    run_test(
        18,
        "Existential outside Universal uses Skolem constant (not function)",
        Exists([y], ForAll([x], PredicateOrProposition("R", [x, y]))),
        1
    )

    # Test 19: Nested Falsity annihilation (P(x) ∧ ¬True -> Empty Clause only)
    clauses_19 = run_test(
        19,
        "Annihilation with negated Truth",
        Conjunction(P, Negation(Truth())),
        1
    )
    assert clauses_19 == {Clause(set())}

    # Test 20: Nested Truth annihilation (P(x) ∨ True -> 0 clauses)
    clauses_20 = run_test(
        20,
        "Annihilation with Truth in Disjunction",
        Disjunction(P, Truth()),
        0
    )

    # Test 21: TypeError check on invalid input
    try:
        Clausifier.clausify("NotAFormula")
        assert False, "Expected TypeError"
    except TypeError:
        print("\nTEST 21: Invalid input raises TypeError\nPASSED")
       
        


