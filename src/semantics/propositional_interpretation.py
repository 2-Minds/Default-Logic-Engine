from src.models.formulas import (
    Formula, Proposition, Predicate, Equality,
    Truth, Falsity, Negation, Conjunction,
    Disjunction, Implication, Equivalence,
    ForAll, Exists
)

class PropositionalInterpretation:
    def __init__(self, propositions=None):
        self.propositions = {} if propositions is None else propositions
        self._check_propositions()
        self.propositions = self.propositions.copy()

    def _check_propositions(self):
        if not isinstance(self.propositions, dict):
            raise TypeError("Propositions must be a dictionary")
        for proposition, value in self.propositions.items():
            if not isinstance(proposition, str):
                raise TypeError("Proposition name must be a string")
            if not proposition.strip():
                raise ValueError("Proposition name must not be empty")
            if value is True or value is False:
                continue
            raise ValueError("Propositions values must be True or False")

    def _evaluate_proposition(self, proposition):
        if isinstance(proposition, Proposition):
            return self.propositions.get(proposition.name)
        raise TypeError("A proposition must be a Proposition object")


    def evaluate_formula(self, formula):
        if not isinstance(formula, Formula):
            raise TypeError("Formula must be a Formula object")

        if isinstance(formula, Truth):
            return True

        if isinstance(formula, Falsity):
            return False

        if isinstance(formula, Proposition):
            return self._evaluate_proposition(formula)
        if isinstance(formula, Predicate):
            raise TypeError("Predicates cannot be evaluated by a propositional interpretation")
        if isinstance(formula, Equality):
            raise TypeError("Equality cannot be evaluated by a propositional interpretation")
        if isinstance(formula, Negation):
            evaluation = self.evaluate_formula(formula.right)
            return None if evaluation is None else not evaluation
        if isinstance(formula, Conjunction):
            left_evaluation = self.evaluate_formula(formula.left)
            right_evaluation = self.evaluate_formula(formula.right)
            if left_evaluation is False or right_evaluation is False:
                return False
            if left_evaluation is None or right_evaluation is None:
                return None
            return left_evaluation and right_evaluation
        if isinstance(formula, Disjunction):
            left_evaluation = self.evaluate_formula(formula.left)
            right_evaluation = self.evaluate_formula(formula.right)
            if left_evaluation is True or right_evaluation is True:
                return True
            if left_evaluation is None or right_evaluation is None:
                return None
            return left_evaluation or right_evaluation
        if isinstance(formula, Implication):
            left_evaluation = self.evaluate_formula(formula.left)
            right_evaluation = self.evaluate_formula(formula.right)
            if left_evaluation is False or right_evaluation is True:
                return True
            if left_evaluation is None or right_evaluation is None:
                return None
            return not left_evaluation or right_evaluation
        if isinstance(formula, Equivalence):
            left_evaluation = self.evaluate_formula(formula.left)
            right_evaluation = self.evaluate_formula(formula.right)
            if left_evaluation is None or right_evaluation is None:
                return None
            return left_evaluation == right_evaluation
        if isinstance(formula, ForAll):
            raise TypeError("First Order Formulas (ForAll) cannot be evaluated by a propositional interpretation")
        if isinstance(formula, Exists):
            raise TypeError("First Order Formulas (Exists) cannot be evaluated by a propositional interpretation")
        raise TypeError(f"Unsupported formula type: {type(formula).__name__}")

    def satisfies(self, formula):
        evaluation = self.evaluate_formula(formula)
        if evaluation is None:
            raise ValueError("Missing valuation in propositions")
        return evaluation