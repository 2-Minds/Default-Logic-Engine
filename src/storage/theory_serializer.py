import cloudpickle

from src.models.theory import DefaultTheory
from src.models.default_rule import DefaultRule
from src.models.extension import Extension
from src.models.formulas import *
from src.models.terms import *
from src.semantics.first_order_interpretation import FirstOrderInterpretation
from src.logic.reasoning_result import ExtensionTrace, ExtensionIterationTrace

# Convert theories and their parts to and from saved data
class TheorySerializer:
    # Term to data
    def serialize_term(self, term):
        if not isinstance(term, (Variable, Constant, FunctionTerm)):
            raise TypeError("Expected a Term object")
        if isinstance(term, FunctionTerm):
            args = []
            for argument in term.arguments:
                args.append(self.serialize_term(argument))
            return {"type": type(term).__name__,
                      "name": term.name,
                      "arguments": args}
        return {"type": type(term).__name__, "name": term.name}

    # Data to term
    def deserialize_term(self, serialized_term):
        if not isinstance(serialized_term, dict):
            raise TypeError("Expected a dict object")
        term_classes = {
            "Variable": Variable,
            "Constant": Constant,
            "FunctionTerm": FunctionTerm
        }
        if serialized_term["type"] not in term_classes:
            raise TypeError("Unknown term")
        if serialized_term["type"] == "FunctionTerm":
            args = []
            arguments = serialized_term["arguments"]
            for argument in arguments:
                args.append(self.deserialize_term(argument))
            return term_classes[serialized_term["type"]](serialized_term["name"], args)
        return term_classes[serialized_term["type"]](serialized_term["name"])

    # Formula to data
    def serialize_formula(self, formula):
        if not isinstance(formula, Formula):
            raise TypeError("Expected a Formula object")
        if isinstance(formula, PredicateOrProposition):
            args = []
            for argument in formula.arguments:
                args.append(self.serialize_term(argument))
            return {"type": type(formula).__name__,
                    "name": formula.name, "arguments": args}
        elif isinstance(formula, Equality):
            return {"type": "Equality",
                    "left": self.serialize_term(formula.left),
                    "right": self.serialize_term(formula.right)}
        elif isinstance(formula, Binary):
            return {"type": type(formula).__name__,
                    "left": self.serialize_formula(formula.left),
                    "right": self.serialize_formula(formula.right)}
        elif isinstance(formula, Negation):
            return {"type": type(formula).__name__,
                    "right": self.serialize_formula(formula.right)}
        elif isinstance(formula, Quantifier):
            variables = []
            for variable in formula.variables:
                variables.append(self.serialize_term(variable))
            return {"type": type(formula).__name__,
                    "variables": variables,
                    "right": self.serialize_formula(formula.right)}
        elif isinstance(formula, BooleanConstant):
            return {"type": type(formula).__name__}

        raise TypeError("Unknown formula")

    # Data to formula
    def deserialize_formula(self, serialized_formula):
        if not isinstance(serialized_formula, dict):
            raise TypeError("Expected a dict object")
        formula_classes = {
            "PredicateOrProposition": PredicateOrProposition,
            "Equality": Equality,
            "Conjunction": Conjunction,
            "Disjunction": Disjunction,
            "Negation": Negation,
            "Implication": Implication,
            "Equivalence": Equivalence,
            "ForAll": ForAll,
            "Exists": Exists,
            "Truth": Truth,
            "Falsity": Falsity
        }
        if serialized_formula["type"] not in formula_classes:
            raise TypeError("Unknown formula type")

        if serialized_formula["type"] == "PredicateOrProposition":
            args = []
            arguments = serialized_formula["arguments"]
            for argument in arguments:
                args.append(self.deserialize_term(argument))
            return formula_classes[serialized_formula["type"]](serialized_formula["name"], args)
        elif serialized_formula["type"] == "Equality":
            return formula_classes[serialized_formula["type"]](self.deserialize_term(serialized_formula["left"]), self.deserialize_term(serialized_formula["right"]))
        elif serialized_formula["type"] in ["Conjunction", "Disjunction", "Implication", "Equivalence"]:
            return formula_classes[serialized_formula["type"]](self.deserialize_formula(serialized_formula["left"]), self.deserialize_formula(serialized_formula["right"]))
        elif serialized_formula["type"] == "Negation":
            return formula_classes[serialized_formula["type"]](self.deserialize_formula(serialized_formula["right"]))
        elif serialized_formula["type"] in ["ForAll", "Exists"]:
            variables = []
            for variable in serialized_formula["variables"]:
                variables.append(self.deserialize_term(variable))
            return formula_classes[serialized_formula["type"]](variables, self.deserialize_formula(serialized_formula["right"]))
        else:
            return formula_classes[serialized_formula["type"]]()

    # Default rule to data
    def serialize_default(self, default):
        if not isinstance(default, DefaultRule):
            raise TypeError("Expected a DefaultRule object")

        prerequisite = self.serialize_formula(default.prerequisite)
        justifications = []
        for justification in sorted(default.justifications, key=lambda f: f.to_string()):
            justifications.append(self.serialize_formula(justification))
        conclusion = self.serialize_formula(default.conclusion)
        return {"type": type(default).__name__,
                "prerequisite": prerequisite,
                "justifications": justifications,
                "conclusion": conclusion,
                "name": default.name}

    # Data to default rule
    def deserialize_default(self, serialized_default):
        if not isinstance(serialized_default, dict):
            raise TypeError("Expected a dict object")
        if serialized_default.get("type") != "DefaultRule":
            raise TypeError("Expected a DefaultRule representation")
        prerequisite = self.deserialize_formula(serialized_default["prerequisite"])
        justifications = []
        for justification in serialized_default["justifications"]:
            justifications.append(self.deserialize_formula(justification))
        conclusion = self.deserialize_formula(serialized_default["conclusion"])
        return DefaultRule(prerequisite=prerequisite,
                            justifications=frozenset(justifications),
                            conclusion=conclusion,
                            name=serialized_default["name"])

    # Extension to data
    def serialize_extension(self, extension):
        if not isinstance(extension, Extension):
            raise TypeError("Expected an Extension object")
        formulas = []
        for formula in sorted(extension.get_formulas(), key=lambda f: f.to_string()):
            formulas.append(self.serialize_formula(formula))
        defaults = []
        for default in sorted(extension.get_applied_defaults(), key=lambda f: f.to_string()):
            defaults.append(self.serialize_default(default))
        return {"type": type(extension).__name__,
                "formulas": formulas,
                "applied_defaults": defaults}

    # Data to extension
    def deserialize_extension(self, serialized_extension):
        if not isinstance(serialized_extension, dict):
            raise TypeError("Expected a dict object")
        if serialized_extension.get("type") != "Extension":
            raise TypeError("Expected an Extension representation")
        formulas = {self.deserialize_formula(formula) for formula in serialized_extension["formulas"]}
        defaults = {self.deserialize_default(default) for default in serialized_extension["applied_defaults"]}
        return Extension(formulas, defaults)

    # Theory to data
    def serialize_theory(self, theory):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        facts = []
        for fact in sorted(theory.get_facts(), key=lambda f: f.to_string()):
            facts.append(self.serialize_formula(fact))
        defaults = []
        for default in sorted(theory.get_defaults(), key=lambda f: f.to_string()):
            defaults.append(self.serialize_default(default))
        return {
            "type": type(theory).__name__,
            "id": theory.id,
            "name": theory.name,
            "facts": facts,
            "defaults": defaults
        }

    # Data to theory
    def deserialize_theory(self, serialized_theory):
        if not isinstance(serialized_theory, dict):
            raise TypeError("Expected a dict object")

        if serialized_theory.get("type") != "DefaultTheory":
            raise TypeError("Expected a DefaultTheory representation")

        facts = {
            self.deserialize_formula(fact)
            for fact in serialized_theory["facts"]
        }
        defaults = {
            self.deserialize_default(default)
            for default in serialized_theory["defaults"]
        }

        theory = DefaultTheory(
            facts,
            defaults,
            serialized_theory["name"]
        )
        theory.id = serialized_theory["id"]
        return theory

    # Interpretation to data
    @staticmethod
    def serialize_interpretation(interpretation):
        if not isinstance(interpretation, FirstOrderInterpretation):
            raise TypeError("Expected a FirstOrderInterpretation object")

        return cloudpickle.dumps(interpretation)

    # Data to interpretation
    @staticmethod
    def deserialize_interpretation(serialized_interpretation):
        if not isinstance(serialized_interpretation, bytes):
            raise TypeError("Serialized interpretation must be bytes")
        interpretation = cloudpickle.loads(serialized_interpretation)
        if not isinstance(interpretation, FirstOrderInterpretation):
            raise TypeError("Invalid interpretation data")

        return interpretation

    # Extension trace to data
    def serialize_extension_trace(self, trace):
        if not isinstance(trace, ExtensionTrace):
            raise TypeError("Expected an ExtensionTrace object")

        iterations = []
        for iteration in trace.iterations:
            iterations.append({
                "iteration": iteration.iteration,
                "applied_defaults": [
                    self.serialize_default(default)
                    for default in iteration.applied_defaults
                ],
                "new_consequences": [
                    self.serialize_formula(formula)
                    for formula in sorted(iteration.new_consequences, key=lambda f: f.to_string())
                ],
                "intermediate_set": [
                    self.serialize_formula(formula)
                    for formula in sorted(iteration.intermediate_set, key=lambda f: f.to_string())
                ]
            })

        return {
            "type": "ExtensionTrace",
            "initial_facts": [
                self.serialize_formula(formula)
                for formula in sorted(trace.initial_facts, key=lambda f: f.to_string())
            ],
            "iterations": iterations,
            "final_extension": self.serialize_extension(trace.final_extension)
        }

    # Data to extension trace
    def deserialize_extension_trace(self, serialized_trace):
        if not isinstance(serialized_trace, dict):
            raise TypeError("Expected a dict object")

        if serialized_trace.get("type") != "ExtensionTrace":
            raise TypeError("Expected an ExtensionTrace representation")

        iterations = []
        for iteration in serialized_trace["iterations"]:
            iterations.append(
                ExtensionIterationTrace(
                    iteration=iteration["iteration"],
                    applied_defaults=tuple(
                        self.deserialize_default(default)
                        for default in iteration["applied_defaults"]
                    ),
                    new_consequences=tuple(
                        self.deserialize_formula(formula)
                        for formula in iteration["new_consequences"]
                    ),
                    intermediate_set=frozenset(
                        self.deserialize_formula(formula)
                        for formula in iteration["intermediate_set"]
                    )
                )
            )

        return ExtensionTrace(
            initial_facts=frozenset(
                self.deserialize_formula(formula)
                for formula in serialized_trace["initial_facts"]
            ),
            iterations=tuple(iterations),
            final_extension=self.deserialize_extension(serialized_trace["final_extension"])
        )