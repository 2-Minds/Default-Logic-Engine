from datetime import datetime

from src.storage.theory_history import TheoryVersion
from src.models.theory import DefaultTheory
from src.parser.tokenizer import Tokenizer
from src.parser.formula_parser import FormulaParser
from src.parser.validator import Validator
from src.models.formulas import Formula
from src.parser.default_parser import DefaultParser
from src.models.default_rule import DefaultRule
from src.semantics.first_order_interpretation import FirstOrderInterpretation
from src.logic.reasoning_result import ReasoningResult

class TheoryService:

    def __init__(self):
        self._domains = {}
        self._interpretations = {}
        self._traces = {}
        self._extensions = {}
        self._persistence = {}

    def create_theory(self, name, domain=None):
        if domain is not None:
            if not isinstance(domain, (set, frozenset)):
                raise TypeError("Domain must be a set or frozenset")
            if not all(isinstance(item, str) and item for item in domain):
                raise ValueError("Domain must contain non-empty strings")
        theory = DefaultTheory(name=name)
        self._domains[theory.id] = set(domain) if domain is not None else set()
        return theory

    def _modify_theory(self, theory, modification):
        context = self._persistence.get(theory.id)
        if context is None:
            raise ValueError("Theory must be saved or loaded before modification")
        repository = context["repository"]
        history_repository = context["history_repository"]
        filepath = context["filepath"]
        created_at = context["created_at"]

        version = TheoryVersion.create(
            theory_id=theory.id,
            theory=theory,
            created_at=created_at,
            domain=self._get_domain(theory),
            interpretations=self.get_interpretations(theory),
            extensions=self._extensions.get(theory.id, []),
            traces=self._traces.get(theory.id, [])
        )

        history_repository.save_version(version)
        repository.delete_theory(filepath)
        result = modification()
        self._invalidate_reasoning_results(theory)
        new_created_at = datetime.now()

        repository.save_theory(
            theory,
            self._get_domain(theory),
            new_created_at,
            filepath,
            self.get_interpretations(theory),
            [],
            []
        )
        context["created_at"] = new_created_at
        return result

    def register_domain(self, theory, domain):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(domain, (set, frozenset)):
            raise TypeError("Domain must be a set or frozenset")
        if not all(isinstance(name, str) and name for name in domain):
            raise ValueError("Domain must contain non-empty strings")
        if theory.id in self._domains and self._domains[theory.id] == set(domain):
            return
        if theory.id not in self._persistence:
            self._domains[theory.id] = set(domain)
            return
        self._modify_theory(theory, lambda: self._domains.__setitem__(theory.id, set(domain)))

    def _get_domain(self, theory):
        if theory.id not in self._domains:
            raise ValueError("No domain registered for this theory")
        return self._domains[theory.id].copy()

    def add_fact(self, theory, formula_text):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(formula_text, str):
            raise TypeError("Expected a string")

        tokenizer = Tokenizer(formula_text)
        parser = FormulaParser(tokenizer, self._get_domain(theory))
        formula = parser.parse_formula()
        validator = Validator()
        result = validator.validate_formula(formula)

        if not result.is_valid:
            raise ValueError(str(result))

        if formula not in theory.get_facts():
            self._modify_theory(theory, lambda: theory.add_fact(formula))
        return formula

    def remove_fact(self, theory, formula):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(formula, Formula):
            raise TypeError("Expected a Formula object")
        if formula not in theory.get_facts():
            return
        self._modify_theory(theory, lambda: theory.remove_fact(formula))

    def add_default(self, theory, default_text):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(default_text, str):
            raise TypeError("Expected a string")

        tokenizer = Tokenizer(default_text)
        parser = DefaultParser(tokenizer, self._get_domain(theory))
        default = parser.parse_default()
        validator = Validator()
        result = validator.validate_default(default)

        if not result.is_valid:
            raise ValueError(str(result))
        if default not in theory.get_defaults():
            self._modify_theory(theory, lambda: theory.add_default(default))
        return default

    def remove_default(self, theory, default):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(default, DefaultRule):
            raise TypeError("Expected a DefaultRule object")
        if default not in theory.get_defaults():
            return
        self._modify_theory(theory, lambda: theory.remove_default(default))

    def validate_theory(self, theory):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        validator = Validator()
        return validator.validate_theory(theory)

    def clear_theory(self, theory):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        self._domains.pop(theory.id, None)
        self._interpretations.pop(theory.id, None)
        self._traces.pop(theory.id, None)
        self._extensions.pop(theory.id, None)
        self._persistence.pop(theory.id, None)
        theory.clear()

    def restore_version(
            self,
            current_theory,
            version_id,
            history_repository,
            theory_repository,
            filepath,
            current_created_at,
            current_interpretations=None,
            current_extensions=None,
            current_traces=None
    ):
        if not isinstance(current_theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")

        if not isinstance(current_created_at, datetime):
            raise TypeError("current_created_at must be a datetime")

        try:
            old_version = history_repository.get_version(version_id)
        except FileNotFoundError:
            raise ValueError("Version not found")

        if old_version.theory_id != current_theory.id:
            raise ValueError("Cannot restore a version belonging to another theory")

        if current_interpretations is None:
            current_interpretations = self.get_interpretations(current_theory)
        if current_traces is None:
            current_traces = self._traces.get(current_theory.id, [])
        if current_extensions is None:
            current_extensions = self._extensions.get(current_theory.id, [])

        current_version = TheoryVersion.create(
            theory_id=current_theory.id,
            theory=current_theory,
            created_at=current_created_at,
            domain=self._get_domain(current_theory),
            interpretations=current_interpretations,
            extensions=current_extensions,
            traces=current_traces
        )

        history_repository.save_version(current_version)

        theory_repository.delete_theory(filepath)

        restored_theory = old_version.theory
        restored_domain = old_version.domain
        restored_created_at = datetime.now()
        restored_interpretations = old_version.interpretations
        restored_extensions = old_version.extensions
        restored_traces = old_version.traces

        self._interpretations[restored_theory.id] = restored_interpretations.copy()
        self._traces[restored_theory.id] = restored_traces.copy()
        self._extensions[restored_theory.id] = restored_extensions.copy()
        self._domains[restored_theory.id] = set(restored_domain)

        theory_repository.save_theory(
            restored_theory,
            restored_domain,
            restored_created_at,
            filepath,
            restored_interpretations,
            restored_extensions,
            restored_traces
        )

        self._persistence[restored_theory.id] = {
            "repository": theory_repository,
            "history_repository": history_repository,
            "filepath": filepath,
            "created_at": restored_created_at
        }

        return (
            restored_theory,
            restored_domain,
            restored_created_at,
            restored_interpretations.copy(),
            restored_extensions.copy(),
            restored_traces.copy()
        )

    def add_interpretation(self, theory, name, interpretation):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(name, str):
            raise TypeError("Interpretation name must be a string")
        name = name.strip()
        if not name:
            raise ValueError("Interpretation name must be a non-empty string")
        if not isinstance(interpretation, FirstOrderInterpretation):
            raise TypeError("Invalid interpretation object")
        def modification():
            if theory.id not in self._interpretations:
                self._interpretations[theory.id] = {}
            self._interpretations[theory.id][name] = interpretation

        if name in self._interpretations.get(theory.id, {}):
            raise ValueError(f"Interpretation '{name}' already exists")

        if theory.id in self._persistence:
            self._modify_theory(theory, modification)
        else:
            modification()

    def remove_interpretation(self, theory, name):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(name, str):
            raise TypeError("Interpretation name must be a string")
        name = name.strip()
        if not name:
            raise ValueError("Interpretation name must be a non-empty string")
        if name not in self._interpretations.get(theory.id, {}):
            raise ValueError(f"Interpretation '{name}' does not exist")
        if theory.id in self._persistence:
            self._modify_theory(
                theory,
                lambda: self._interpretations[theory.id].pop(name)
            )
        else:
            self._interpretations[theory.id].pop(name)

    def get_interpretation(self, theory, name):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(name, str):
            raise TypeError("Interpretation name must be a string")
        name = name.strip()
        if not name:
            raise ValueError("Interpretation name must be a non-empty string")
        if theory.id not in self._interpretations or name not in self._interpretations[theory.id]:
            raise ValueError(f"Interpretation '{name}' does not exist")
        return self._interpretations[theory.id][name]

    def get_interpretations(self, theory):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        return self._interpretations.get(theory.id, {}).copy()

    def save_theory(self, theory, created_at, repository, filepath, extensions=None, traces=None, history_repository=None):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if history_repository is None:
            raise ValueError("HistoryRepository is required")

        repository.save_theory(
            theory,
            self._get_domain(theory),
            created_at,
            filepath,
            self.get_interpretations(theory),
            self._extensions.get(theory.id, []) if extensions is None else extensions,
            self._traces.get(theory.id, []) if traces is None else traces
        )
        self._persistence[theory.id] = {
            "repository": repository,
            "history_repository": history_repository,
            "filepath": filepath,
            "created_at": created_at
        }

    def load_theory(self, repository, filepath, history_repository=None):
        if history_repository is None:
            raise ValueError("HistoryRepository is required")

        theory, domain, created_at, interpretations, extensions, traces = (
            repository.load_theory(filepath)
        )
        self._domains[theory.id] = set(domain)
        self._interpretations[theory.id] = interpretations.copy()
        self._traces[theory.id] = traces.copy()
        self._extensions[theory.id] = extensions.copy()
        self._persistence[theory.id] = {
            "repository": repository,
            "history_repository": history_repository,
            "filepath": filepath,
            "created_at": created_at
        }
        return theory, domain, created_at, interpretations, extensions, traces

    def register_reasoning_result(self, theory, result):
        if not isinstance(theory, DefaultTheory):
            raise TypeError("Expected a DefaultTheory object")
        if not isinstance(result, ReasoningResult):
            raise TypeError("Expected a ReasoningResult object")

        self._extensions[theory.id] = list(result.extensions)
        self._traces[theory.id] = list(result.traces)

    def _invalidate_reasoning_results(self, theory):
        self._extensions.pop(theory.id, None)
        self._traces.pop(theory.id, None)