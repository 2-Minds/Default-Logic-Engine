from src.models.formulas import (
    Formula,
    Negation,
    Falsity,
    Equivalence
)
from src.models.theory import DefaultTheory
from src.logic.inference.proof_search import ProofSearch
from src.logic.reasoning_result import ProofResult


class LogicalEntailment:
    """
    Interface for classical first-order logical entailment.

    Uses refutation-based proof search to determine
    whether a knowledge base entails a formula
    """

    def __init__(self, proof_search=None):

        # Allow an existing ProofSearch instance to be injected
        if proof_search is None:
            self.proof_search = ProofSearch()

        else:
            required_methods = (
                "prove",
                "refutation_prove",
                "get_proof_trace"
            )

            for method in required_methods:
                if not callable(getattr(proof_search, method, None)):
                    raise TypeError(
                        f"proof_search must provide a {method}() method"
                    )

            self.proof_search = proof_search


    #Logical entailment
    def entails(self, knowledge_base, formula):

        result = self.entails_with_proof(
            knowledge_base,
            formula
        )

        # A search limit does not establish entailment or
        # non-entailment, so do not silently return False.
        if result.success is None:
            raise RuntimeError(result.message)

        return result.success

    
    # Logical entailment with proof
    def entails_with_proof(self, knowledge_base, formula):

        self._validate_formula(formula)
        self._validate_knowledge_base(knowledge_base)

        # Perform refutation proof search
        self.proof_search.prove(
            knowledge_base,
            formula
        )

        status = self.proof_search.search_status

        # Convert search status into a ProofResult
        if status == "PROVEN":

            success = True
            message = "The knowledge base entails the formula."

        elif status == "SATURATED":

            success = False
            message = (
                "No refutation was found. "
                "The search saturated without deriving a contradiction."
            )

        elif status == "LIMIT_REACHED":

            success = None
            message = (
                "The search stopped because a configured limit was reached. "
                "The result is inconclusive."
            )

        else:
            raise RuntimeError(
                f"Unexpected proof search status: {status}"
            )

        proof_steps = tuple(
            self.proof_search.get_proof_trace()
        )

        return ProofResult(
            success=success,
            goal=formula,
            proof_steps=proof_steps,
            message=message
        )


    # Satisfiability checking
    def is_satisfiable(self, formulas):

        formulas = self._validate_formulas(formulas)

        # Create a temporary knowledge base containing the formulas we want to check.
        temporary_kb = DefaultTheory(facts=formulas)

        # Checking satisfiability:
        # Refute the formulas themselves
        self.proof_search.refutation_prove(
            temporary_kb,
            Falsity()
        )

        status = self.proof_search.search_status

        if status == "PROVEN":
            # An empty clause was derived.
            # The formulas are unsatisfiable
            return False

        elif status == "SATURATED":
            # No contradiction was found after saturation
            # This assumes a complete and fair calculus
            return True

        elif status == "LIMIT_REACHED":
            raise RuntimeError(
                "Satisfiability checking is inconclusive: "
                "a search limit was reached."
            )

        else:
            raise RuntimeError(
                f"Unexpected proof search status: {status}"
            )

    # Validity checking
    def is_valid(self, formula):

        self._validate_formula(formula)

        # A formula is valid if its negation is unsatisfiable
        return not self.is_satisfiable([
            Negation(formula)
        ])

    #Logical equivalence
    def equivalent(self, formula1, formula2):

        self._validate_formula(formula1)
        self._validate_formula(formula2)

        # Two formulas are equivalent if their biconditional is logically valid.
        return self.is_valid(
            Equivalence(formula1, formula2)
        )

    # Validation utilities
    @staticmethod
    def _validate_formula(formula):

        if not isinstance(formula, Formula):
            raise TypeError(
                "formula must be a Formula object"
            )

    @staticmethod
    def _validate_knowledge_base(knowledge_base):

        if not callable(
            getattr(knowledge_base, "get_facts", None)
        ):
            raise TypeError(
                "knowledge_base must provide a get_facts() method"
            )

    @staticmethod
    def _validate_formulas(formulas):

        if isinstance(formulas, Formula):
            raise TypeError(
                "formulas must be an iterable of Formula objects"
            )

        try:
            formulas = tuple(formulas)

        except TypeError:
            raise TypeError(
                "formulas must be an iterable of Formula objects"
            )

        for formula in formulas:

            if not isinstance(formula, Formula):
                raise TypeError(
                    "Every element must be a Formula object"
                )

        return formulas
