"""GUI-independent controller.

Everything the screens need lives here: it adapts the existing services
(TheoryService, ReasoningService, repositories) to screen-sized questions and
keeps the few things the backend does not know (activity log, display order,
interpretation editor sources, scratch data of the Extension validator).

This module must never import tkinter, so it can be tested without a display.
Methods raise ValueError with a user-readable message on bad input.
"""
import inspect
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from itertools import product

from src.gui.formatting import fmt_default, fmt_formula, fmt_ms, plural
from src.gui.workspace_store import WorkspaceStore
from src.logic.default_reasoning.extension_generator import _same_theory
from src.logic.logical_entailment import LogicalEntailment
from src.logic.reasoning_result import ConsequenceClassification, ReasoningResult
from src.models.default_rule import DefaultRule
from src.models.extension import Extension
from src.models.formulas import Formula, Negation, PredicateOrProposition, Truth
from src.models.terms import Constant
from src.models.theory import DefaultTheory
from src.parser.default_parser import DefaultParser
from src.parser.formula_parser import FormulaParser
from src.parser.tokenizer import Tokenizer
from src.parser.validator import Validator
from src.semantics.first_order_interpretation import FirstOrderInterpretation
from src.services.reasoning_service import ReasoningService
from src.services.theory_service import TheoryService
from src.storage.history_repository import HistoryRepository
from src.storage.theory_history import TheoryVersion
from src.storage.theory_repository import TheoryRepository

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
PARAM_NAMES = ["x", "y", "z", "u", "v", "w"]
MAX_TEST_CALLS = 64

# type -> (title, category)
EVENT_INFO = {
    "theory_created": ("Theory created", "Theories"),
    "theory_deleted": ("Theory deleted", "Theories"),
    "fact_added": ("Fact added", "Edits"),
    "fact_removed": ("Fact removed", "Edits"),
    "fact_edited": ("Fact edited", "Edits"),
    "default_added": ("Default added", "Edits"),
    "default_removed": ("Default removed", "Edits"),
    "default_edited": ("Default edited", "Edits"),
    "domain_changed": ("Domain changed", "Edits"),
    "interpretation_saved": ("Interpretation saved", "Edits"),
    "interpretation_removed": ("Interpretation removed", "Edits"),
    "extensions_generated": ("Extensions generated", "Runs"),
    "extensions_checked": ("Extensions checked", "Checks"),
    "consequence_checked": ("Consequence checked", "Checks"),
    "version_saved": ("Theory version saved", "Versions"),
    "version_restored": ("Theory version restored", "Versions"),
}
EVENT_CATEGORIES = ["All event types", "Theories", "Edits", "Runs", "Checks", "Versions"]


# ----------------------------------------------------------------- parsing
def friendly_error(error: Exception) -> str:
    message = str(error).strip() or type(error).__name__
    if isinstance(error, IndexError):
        return "Unexpected end of input."
    return message


def parse_domain(text: str) -> set:
    parts = [part.strip() for part in (text or "").split(",")]
    parts = [part for part in parts if part]
    if not parts:
        raise ValueError("Enter at least one domain element.")
    seen = []
    for part in parts:
        if not IDENTIFIER.match(part):
            raise ValueError(f"'{part}' is not a valid constant name (letters, digits and _ only).")
        if part in seen:
            raise ValueError(f"'{part}' appears twice in the domain.")
        seen.append(part)
    return set(seen)


def domain_status(text: str):
    """(ok, message) for the live line under a domain field."""
    try:
        domain = parse_domain(text)
    except ValueError as error:
        return False, str(error)
    return True, f"{plural(len(domain), 'element')} · valid domain"


def parse_formula(text: str, domain) -> Formula:
    text = (text or "").strip()
    if not text:
        raise ValueError("Enter a formula.")
    try:
        formula = FormulaParser(Tokenizer(text), set(domain)).parse_formula()
    except Exception as error:  # parser raises SyntaxError, IndexError, ...
        raise ValueError(friendly_error(error))
    result = Validator().validate_formula(formula)
    if not result.is_valid:
        raise ValueError("; ".join(result.errors) or str(result))
    return formula


def parse_default(text: str, domain) -> DefaultRule:
    text = (text or "").strip()
    if not text:
        raise ValueError("Enter a default rule.")
    try:
        rule = DefaultParser(Tokenizer(text), set(domain)).parse_default()
    except Exception as error:
        raise ValueError(friendly_error(error))
    result = Validator().validate_default(rule)
    if not result.is_valid:
        raise ValueError("; ".join(result.errors) or str(result))
    return rule


def predicate_arities(theory) -> dict:
    """{name: arity} for every predicate used in facts and defaults."""
    found = {}

    def walk(node):
        if isinstance(node, PredicateOrProposition):
            found[node.name] = len(node.arguments)
            return
        for attribute in ("left", "right"):
            child = getattr(node, attribute, None)
            if isinstance(child, Formula):
                walk(child)

    for fact in theory.get_facts():
        walk(fact)
    for rule in theory.get_defaults():
        walk(rule.prerequisite)
        walk(rule.conclusion)
        for justification in rule.justifications:
            walk(justification)
    return found


def _constant_names(theory):
    return sorted(getattr(c, "name", str(c)) for c in theory.get_constants())


# ---------------------------------------------------------------- records
@dataclass
class FactRow:
    label: str
    text: str
    formula: Formula


@dataclass
class DefaultRow:
    label: str
    text: str
    note: str
    rule: DefaultRule


@dataclass
class TheorySummary:
    theory: DefaultTheory
    facts: int
    defaults: int
    domain_size: int
    edited_at: datetime
    is_current: bool


@dataclass
class VersionRow:
    number: int
    version_id: str
    label: str
    facts: int
    defaults: int
    created_at: datetime
    is_current: bool
    snapshot: object = None


@dataclass
class ExtensionView:
    index: int
    label: str
    extension: Extension
    preview: str
    footer: str
    formulas: list          # [(text, tag, kind)] kind: fact | derived
    consistent: object      # True / False / None
    trace: list             # [(title, detail)]


@dataclass
class ConsequenceReport:
    formula_text: str
    mode: str
    classical: object       # True / False / None
    classical_message: str
    credulous: bool
    skeptical: bool
    rows: list              # [(label, outcome, evidence)]
    extension_count: int
    supporting: list
    rejecting: list
    version_number: int
    classification: str


@dataclass
class CandidateReport:
    label: str
    valid: object
    status: str
    detail: str
    formulas: list
    problem: str = ""


@dataclass
class SubmissionReport:
    syntax_ok: bool
    domain_ok: bool
    candidates: list
    correct: int
    complete: object
    headline: str
    message: str
    tone: str               # green | red | amber
    problems: list = field(default_factory=list)


@dataclass
class Scratch:
    """Throw-away theory + candidate extensions of the Extension validator."""
    domain_text: str = ""
    facts: list = field(default_factory=list)
    defaults: list = field(default_factory=list)
    draft: list = field(default_factory=list)
    candidates: list = field(default_factory=list)
    touched: bool = False


# --------------------------------------------------------------- workspace
class Workspace:
    def __init__(self, root=None):
        root = root or ROOT
        storage = os.path.join(root, "storage")
        self.theory_repo = TheoryRepository(os.path.join(storage, "saved_theories"))
        self.history_repo = HistoryRepository(os.path.join(storage, "history"))
        self.store = WorkspaceStore(os.path.join(storage, "workspace.json"))
        self.ts = TheoryService()
        self.rs = ReasoningService()
        self.entries = {}           # theory id -> DefaultTheory
        self.load_errors = []
        self.last_saved = datetime.now()
        self._run_info = {}
        self._vcache = {}
        self.scratch = Scratch()
        self._load_all()

    # ------------------------------------------------------------ loading
    def _load_all(self):
        known_files = set()
        for filename in sorted(self.theory_repo.list_saved_theories()):
            try:
                theory, _d, created_at, _i, extensions, traces = self.ts.load_theory(
                    self.theory_repo, filename, self.history_repo)
            except Exception as error:
                self.load_errors.append(f"{filename}: {friendly_error(error)}")
                continue
            self.entries[theory.id] = theory
            meta = self.store.meta(theory.id)
            meta["file"] = filename
            known_files.add(theory.id)
            if "edited_at_set" not in meta:
                meta["edited_at"] = created_at.isoformat()
                meta["edited_at_set"] = True
            if extensions and traces and len(extensions) == len(traces):
                try:
                    self.rs._last_results[theory.id] = ReasoningResult(
                        tuple(extensions), 0.0, "Loaded from disk", tuple(traces))
                except (TypeError, ValueError):
                    pass
        for stale in [t for t in self.store.data["theories"] if t not in known_files]:
            self.store.forget(stale)
        current = self.store.data.get("current")
        if current not in self.entries:
            self.store.data["current"] = self._sorted_ids()[0] if self.entries else None
        self.store.save()

    def _sorted_ids(self):
        return sorted(self.entries, key=lambda tid: self._edited_at(tid), reverse=True)

    def _edited_at(self, tid):
        return datetime.fromisoformat(self.store.meta(tid)["edited_at"])

    # ------------------------------------------------------------ theories
    @property
    def current(self):
        return self.entries.get(self.store.data.get("current"))

    def require_current(self):
        theory = self.current
        if theory is None:
            raise ValueError("Open or create a theory first.")
        return theory

    def has_theories(self):
        return bool(self.entries)

    def summaries(self, query=""):
        query = (query or "").strip().lower()
        rows = []
        for tid in self._sorted_ids():
            theory = self.entries[tid]
            if query and query not in (theory.name or "").lower():
                continue
            rows.append(TheorySummary(theory, len(theory.get_facts()), len(theory.get_defaults()),
                                      len(self.domain_of(theory)), self._edited_at(tid),
                                      tid == self.store.data.get("current")))
        return rows

    def sidebar_theories(self):
        """Sidebar keeps a stable alphabetical-by-creation feel: current first, then recent."""
        return [self.entries[tid] for tid in self._sorted_ids()]

    def domain_of(self, theory):
        return sorted(self.ts._get_domain(theory))

    def open_theory(self, theory_id):
        if theory_id not in self.entries:
            raise ValueError("That theory no longer exists.")
        self.store.data["current"] = theory_id
        self.store.save()

    def create_theory(self, name, domain_text):
        name = (name or "").strip()
        if not name:
            raise ValueError("Give the theory a name.")
        if any((t.name or "").strip().lower() == name.lower() for t in self.entries.values()):
            raise ValueError(f"A theory called “{name}” already exists.")
        domain = parse_domain(domain_text)
        theory = self.ts.create_theory(name, domain)
        filename = f"{theory.id}.json"
        self.ts.save_theory(theory, datetime.now(), self.theory_repo, filename,
                            history_repository=self.history_repo)
        self.entries[theory.id] = theory
        meta = self.store.meta(theory.id)
        meta["file"] = filename
        meta["edited_at"] = datetime.now().isoformat()
        meta["edited_at_set"] = True
        self.store.data["current"] = theory.id
        self.store.log("theory_created", theory.id, name, f"{name} · {plural(len(domain), 'domain element')}", "blue")
        self._saved()
        return theory

    def create_example(self):
        """The Nixon diamond, so a new user has something to explore."""
        name, n = "The Nixon diamond", 1
        while any((t.name or "") == name for t in self.entries.values()):
            n += 1
            name = f"The Nixon diamond {n}"
        theory = self.create_theory(name, "nixon")
        for text in ("Person(nixon)", "Quaker(nixon)", "Republican(nixon)"):
            self.add_fact(text)
        self.add_default("Quaker(x) : Peaceful(x) / Peaceful(x)", note="Quakers are normally peaceful")
        self.add_default("Republican(x) : ~Peaceful(x) / ~Peaceful(x)", note="Republicans are normally not peaceful")
        return theory

    def delete_theory(self, theory_id, typed_name):
        theory = self.entries.get(theory_id)
        if theory is None:
            raise ValueError("That theory no longer exists.")
        if (typed_name or "").strip() != (theory.name or ""):
            raise ValueError("The name you typed does not match.")
        meta = self.store.meta(theory_id)
        name = theory.name
        try:
            self.theory_repo.delete_theory(meta["file"] or f"{theory_id}.json")
        except FileNotFoundError:
            pass
        folder = self.history_repo.storage_dir
        for filename in os.listdir(folder):
            if filename.startswith(f"{theory_id}_") and filename.endswith(".json"):
                try:
                    self.history_repo.delete_version(filename[len(theory_id) + 1:-5])
                except FileNotFoundError:
                    pass
        self.rs.invalidate_result(theory)
        self.ts.clear_theory(theory)
        self.entries.pop(theory_id, None)
        self._run_info.pop(theory_id, None)
        self._vcache.pop(theory_id, None)
        self.store.log("theory_deleted", theory_id, name, name, "red")
        self.store.forget(theory_id)
        if self.store.data.get("current") is None and self.entries:
            self.store.data["current"] = self._sorted_ids()[0]
        self._saved()
        return name

    # ------------------------------------------------------ facts/defaults
    def _ordered(self, theory, texts, key):
        meta = self.store.meta(theory.id)
        order = [t for t in meta[key] if t in texts]
        order += sorted(t for t in texts if t not in order)
        meta[key] = order
        return order

    def facts(self, theory=None):
        theory = theory or self.require_current()
        by_text = {fmt_formula(f): f for f in theory.get_facts()}
        order = self._ordered(theory, by_text, "fact_order")
        return [FactRow(f"w{i}", text, by_text[text]) for i, text in enumerate(order, 1)]

    def defaults(self, theory=None):
        theory = theory or self.require_current()
        by_text = {fmt_default(d): d for d in theory.get_defaults()}
        order = self._ordered(theory, by_text, "default_order")
        notes = self.store.meta(theory.id)["notes"]
        return [DefaultRow(f"d{i}", text, notes.get(text, ""), by_text[text]) for i, text in enumerate(order, 1)]

    def check_fact(self, text):
        theory = self.require_current()
        parse_formula(text, self.domain_of(theory))

    def check_default(self, text):
        theory = self.require_current()
        parse_default(text, self.domain_of(theory))

    def add_fact(self, text):
        theory = self.require_current()
        formula = parse_formula(text, self.domain_of(theory))
        if formula in theory.get_facts():
            raise ValueError("This fact is already in the theory.")
        self.ts.add_fact(theory, text)
        shown = fmt_formula(formula)
        self.store.meta(theory.id)["fact_order"].append(shown)
        self._changed(theory, "fact_added", shown)

    def remove_fact(self, formula):
        theory = self.require_current()
        shown = fmt_formula(formula)
        self.ts.remove_fact(theory, formula)
        order = self.store.meta(theory.id)["fact_order"]
        if shown in order:
            order.remove(shown)
        self._changed(theory, "fact_removed", shown)

    def edit_fact(self, old_formula, new_text):
        theory = self.require_current()
        new = parse_formula(new_text, self.domain_of(theory))
        if new == old_formula:
            return
        if new in theory.get_facts():
            raise ValueError("This fact is already in the theory.")
        self.ts._modify_theory(theory, lambda: (theory.remove_fact(old_formula), theory.add_fact(new)))
        order = self.store.meta(theory.id)["fact_order"]
        old_text, new_shown = fmt_formula(old_formula), fmt_formula(new)
        self._replace_in_order(order, old_text, new_shown)
        self._changed(theory, "fact_edited", f"{old_text} → {new_shown}")

    @staticmethod
    def _replace_in_order(order, old, new):
        if old in order:
            order[order.index(old)] = new
        else:
            order.append(new)

    def add_default(self, text, note=""):
        theory = self.require_current()
        rule = parse_default(text, self.domain_of(theory))
        if rule in theory.get_defaults():
            raise ValueError("This default rule is already in the theory.")
        self.ts.add_default(theory, text)
        shown = fmt_default(rule)
        meta = self.store.meta(theory.id)
        meta["default_order"].append(shown)
        if note.strip():
            meta["notes"][shown] = note.strip()
        self._changed(theory, "default_added", shown)

    def remove_default(self, rule):
        theory = self.require_current()
        shown = fmt_default(rule)
        self.ts.remove_default(theory, rule)
        meta = self.store.meta(theory.id)
        if shown in meta["default_order"]:
            meta["default_order"].remove(shown)
        meta["notes"].pop(shown, None)
        self._changed(theory, "default_removed", shown)

    def edit_default(self, old_rule, new_text):
        theory = self.require_current()
        new = parse_default(new_text, self.domain_of(theory))
        if new == old_rule:
            return
        if new in theory.get_defaults():
            raise ValueError("This default rule is already in the theory.")
        self.ts._modify_theory(theory, lambda: (theory.remove_default(old_rule), theory.add_default(new)))
        meta = self.store.meta(theory.id)
        old_text, new_shown = fmt_default(old_rule), fmt_default(new)
        self._replace_in_order(meta["default_order"], old_text, new_shown)
        if old_text in meta["notes"]:
            meta["notes"][new_shown] = meta["notes"].pop(old_text)
        self._changed(theory, "default_edited", f"{old_text} → {new_shown}")

    def set_domain(self, text):
        theory = self.require_current()
        domain = parse_domain(text)
        if domain == set(self.domain_of(theory)):
            return False
        self.ts.register_domain(theory, domain)
        self._changed(theory, "domain_changed", "{ " + ", ".join(sorted(domain)) + " }")
        return True

    # ----------------------------------------------------------- reasoning
    def _changed(self, theory, event_type, detail, content=True):
        tone = "gray"
        if content:
            self.rs.invalidate_result(theory)
            self._run_info.pop(theory.id, None)
        self._vcache.pop(theory.id, None)
        self.store.meta(theory.id)["edited_at"] = datetime.now().isoformat()
        self.store.log(event_type, theory.id, theory.name, f"{theory.name} · {detail}", tone)
        self._saved()

    def _saved(self):
        self.last_saved = datetime.now()
        self.store.save()

    def last_result(self, theory=None):
        theory = theory or self.current
        return self.rs.get_last_result(theory) if theory else None

    def run_info(self, theory=None):
        theory = theory or self.current
        return self._run_info.get(theory.id) if theory else None

    def generate_extensions(self):
        theory = self.require_current()
        check = self.ts.validate_theory(theory)
        if not check.is_valid:
            raise ValueError(str(check))
        result = self.rs.calculate_extensions(theory)
        self.ts.register_reasoning_result(theory, result)
        self._vcache.pop(theory.id, None)
        number = self.version_number(theory)
        self._run_info[theory.id] = {"run": self.store.next_run(), "version": number, "at": datetime.now()}
        self.store.log("extensions_generated", theory.id, theory.name,
                       f"{theory.name} · {plural(result.extension_count, 'extension')} found in {fmt_ms(result.execution_time)}",
                       "green")
        self._saved()
        return result

    def ensure_result(self, theory=None):
        theory = theory or self.require_current()
        return self.last_result(theory) or self.generate_extensions()

    def default_label(self, theory, ground_rule):
        """Map a (possibly grounded) default of an extension to 'd1', 'd2', ..."""
        domain = self.domain_of(theory)
        names = sorted(set(domain) | set(_constant_names(theory)))
        for row in self.defaults(theory):
            if row.rule == ground_rule:
                return row.label
            variables = sorted(row.rule.get_variables(), key=lambda v: v.name)
            if not variables or len(names) ** len(variables) > 5000:
                continue
            for values in product(names, repeat=len(variables)):
                try:
                    if row.rule.substitute({v: Constant(n) for v, n in zip(variables, values)}) == ground_rule:
                        return row.label
                except Exception:
                    break
        return None

    def extension_labels(self, result=None):
        result = result or self.last_result()
        return [f"E{i}" for i in range(1, (result.extension_count if result else 0) + 1)]

    def extension_view(self, index, result=None, theory=None):
        theory = theory or self.require_current()
        result = result or self.ensure_result(theory)
        extension = result.extensions[index]
        trace = result.traces[index] if index < len(result.traces) else None
        label = f"E{index + 1}"
        facts = self.facts(theory)
        fact_formulas = {row.formula for row in facts}
        applied = sorted(self.default_label(theory, d) or fmt_default(d) for d in extension.get_applied_defaults())
        tag_for = {}
        for rule in extension.get_applied_defaults():
            tag_for.setdefault(rule.conclusion, self.default_label(theory, rule) or "default")
        formulas = [(row.text, "Initial fact", "fact") for row in facts if row.formula in extension.get_formulas()]
        derived = sorted((f for f in extension.get_formulas() if f not in fact_formulas), key=fmt_formula)
        formulas += [(fmt_formula(f), f"Derived · {tag_for[f]}" if f in tag_for else "Derived", "derived") for f in derived]
        preview = ", ".join(fmt_formula(f) for f in derived) or "— no new conclusions"
        footer = plural(len(extension.get_formulas()), "generating formula")
        footer += (" · " + ("default " if len(applied) == 1 else "defaults ") + ", ".join(applied)) if applied else " · no defaults applied"
        return ExtensionView(index, label, extension, preview, footer, formulas,
                             self._consistent(extension), self._trace_steps(theory, extension, trace, label, applied))

    def _consistent(self, extension):
        try:
            from src.logic.consistency import check_extension_consistency
            return check_extension_consistency(extension)
        except Exception:
            return None

    def _trace_steps(self, theory, extension, trace, label, applied_labels):
        facts = [row.text for row in self.facts(theory)]
        steps = [("Start with the facts", ", ".join(facts) or "The theory has no facts.")]
        reasoning = LogicalEntailment()
        if trace is not None:
            for iteration in trace.iterations:
                for rule in iteration.applied_defaults:
                    name = self.default_label(theory, rule) or fmt_default(rule)
                    pre = "" if isinstance(rule.prerequisite, Truth) else f"{fmt_formula(rule.prerequisite)} holds; "
                    just = ", ".join(fmt_formula(j) for j in sorted(rule.justifications, key=fmt_formula))
                    steps.append((f"Apply default {name}",
                                  f"{pre}{just} is consistent." if just else f"{pre.rstrip('; ')}".strip() or "No justification needed."))
                    steps.append(("Add the conclusion", f"{fmt_formula(rule.conclusion)} enters {label}."))
        # defaults whose justification clashes with the extension
        applied_rules = set(extension.get_applied_defaults())
        domain = self.domain_of(theory)
        for row in self.defaults(theory):
            for ground in self._ground_instances(theory, row.rule, domain):
                if ground in applied_rules:
                    continue
                for justification in ground.justifications:
                    try:
                        from src.logic.consistency import is_consistent
                        clash = not is_consistent(set(extension.get_formulas()) | {justification}, reasoning)
                    except Exception:
                        clash = False
                    if clash:
                        steps.append((f"Block conflicting default {row.label}",
                                      f"{fmt_formula(justification)} is inconsistent with {label}."))
                        break
        return steps

    def _ground_instances(self, theory, rule, domain):
        variables = sorted(rule.get_variables(), key=lambda v: v.name)
        if not variables:
            return [rule]
        names = sorted(set(domain) | set(_constant_names(theory)))
        if len(names) ** len(variables) > 500:
            return []
        out = []
        for values in product(names, repeat=len(variables)):
            try:
                out.append(rule.substitute({v: Constant(n) for v, n in zip(variables, values)}))
            except Exception:
                pass
        return out

    def validate_generated(self):
        theory = self.require_current()
        result = self.ensure_result(theory)
        reports = self.rs.validate_extensions(theory, list(result.extensions))
        ok = sum(1 for r in reports if r.is_valid)
        self.store.log("extensions_checked", theory.id, theory.name,
                       f"{theory.name} · {ok} of {len(reports)} correct", "green" if ok == len(reports) else "red")
        self._saved()
        return [(f"E{i}", r) for i, r in enumerate(reports, 1)]

    # --------------------------------------------------------- consequence
    def check_consequence(self, text, mode="credulous"):
        theory = self.require_current()
        formula = parse_formula(text, self.domain_of(theory))
        result = self.ensure_result(theory)
        proof = self.rs.check_classical_entailment(theory, formula)
        credulous = self.rs.check_credulous_consequence(result, formula)
        skeptical = self.rs.check_skeptical_consequence(result, formula)
        negation = Negation(formula)
        rows, supporting, rejecting = [], [], []
        for i, extension in enumerate(result.extensions, 1):
            if extension.contains(formula):
                rows.append((f"E{i}", "Supports", fmt_formula(formula)))
                supporting.append(f"E{i}")
            elif extension.contains(negation):
                rows.append((f"E{i}", "Rejects", fmt_formula(negation)))
                rejecting.append(f"E{i}")
            else:
                rows.append((f"E{i}", "Not derived", "—"))
        classification = {
            ConsequenceClassification.SKEPTICAL: "skeptical", ConsequenceClassification.CREDULOUS: "credulous",
            ConsequenceClassification.REJECTED: "rejected", ConsequenceClassification.NO_EXTENSIONS: "none",
        }.get(self._classify(formula, result), "")
        self.store.log("consequence_checked", theory.id, theory.name, f"{theory.name} · {fmt_formula(formula)} · {mode}", "gray")
        self._saved()
        return ConsequenceReport(fmt_formula(formula), mode, proof.success, proof.message, credulous, skeptical, rows,
                                 result.extension_count, supporting, rejecting, self.version_number(theory), classification)

    def _classify(self, formula, result):
        from src.logic.default_reasoning.consequence_checker import classify_consequence
        return classify_consequence(formula, result).classification

    # --------------------------------------------------------- versions
    def _signature(self, theory, domain, interpretations):
        return {"facts": {fmt_formula(f) for f in theory.get_facts()},
                "defaults": {fmt_default(d) for d in theory.get_defaults()},
                "domain": set(domain), "interps": set(interpretations)}

    @staticmethod
    def _diff_label(previous, current):
        parts = []

        def one(kind, added, removed):
            for verb, items in (("Added", added), ("Removed", removed)):
                if len(items) == 1:
                    parts.append(f"{verb} {kind} {next(iter(items))}")
                elif items:
                    parts.append(f"{verb} {len(items)} {kind}s")

        one("fact", current["facts"] - previous["facts"], previous["facts"] - current["facts"])
        one("default", current["defaults"] - previous["defaults"], previous["defaults"] - current["defaults"])
        if current["domain"] != previous["domain"]:
            parts.append("Domain changed")
        one("interpretation", current["interps"] - previous["interps"], previous["interps"] - current["interps"])
        if not parts:
            return ""
        label = ", ".join(parts[:2])
        return label + (f" +{len(parts) - 2} more" if len(parts) > 2 else "")

    def versions(self, theory=None):
        """Newest first. The last saved snapshot that equals the live theory is merged with 'Current'."""
        theory = theory or self.require_current()
        cached = self._vcache.get(theory.id)
        if cached is not None:
            return cached
        snapshots = self.history_repo.get_theory_history(theory.id)
        sigs = [self._signature(s.theory, s.domain, s.interpretations) for s in snapshots]
        distinct = []
        for snapshot, sig in zip(snapshots, sigs):
            if distinct and distinct[-1][1] == sig:
                continue
            distinct.append((snapshot, sig))
        current_sig = self._signature(theory, self.ts._get_domain(theory), self.ts.get_interpretations(theory))
        merged = distinct and distinct[-1][1] == current_sig
        history = distinct[:-1] if merged else distinct
        rows = []
        previous = None
        for number, (snapshot, sig) in enumerate(history, 1):
            label = "Initial theory" if previous is None else (self._diff_label(previous, sig) or "Saved manually")
            rows.append(VersionRow(number, snapshot.version_id, label, len(snapshot.theory.get_facts()),
                                   len(snapshot.theory.get_defaults()), snapshot.created_at, False, snapshot))
            previous = sig
        label = "Initial theory" if previous is None else (self._diff_label(previous, current_sig) or "Saved manually")
        ctx = self.ts._persistence.get(theory.id) or {}
        rows.append(VersionRow(len(history) + 1, distinct[-1][0].version_id if merged else "", label,
                               len(theory.get_facts()), len(theory.get_defaults()),
                               ctx.get("created_at", datetime.now()), True, distinct[-1][0] if merged else None))
        rows.reverse()
        self._vcache[theory.id] = rows
        return rows

    def version_number(self, theory=None):
        try:
            return self.versions(theory)[0].number
        except Exception:
            return 1

    def save_version(self):
        theory = self.require_current()
        rows = self.versions(theory)
        if len(rows) > 1 and rows[0].snapshot is not None:
            raise ValueError(f"No changes since v{rows[0].number}: the current theory is already saved.")
        ctx = self.ts._persistence[theory.id]
        result = self.last_result(theory)
        version = TheoryVersion.create(
            theory_id=theory.id, theory=theory, created_at=ctx["created_at"],
            domain=self.ts._get_domain(theory), interpretations=self.ts.get_interpretations(theory),
            extensions=list(result.extensions) if result else [], traces=list(result.traces) if result else [])
        self.history_repo.save_version(version)
        self._vcache.pop(theory.id, None)
        number = self.version_number(theory)
        self.store.log("version_saved", theory.id, theory.name, f"{theory.name} · v{number}", "blue")
        self._saved()
        return number

    def restore_version(self, version_id):
        theory = self.require_current()
        target = next((r for r in self.versions(theory) if r.version_id == version_id), None)
        ctx = self.ts._persistence[theory.id]
        restored, _domain, _created, interps, extensions, traces = self.ts.restore_version(
            theory, version_id, self.history_repo, self.theory_repo,
            self.store.meta(theory.id)["file"], ctx["created_at"])
        self.entries[restored.id] = restored
        self.rs.invalidate_result(restored)
        self._run_info.pop(restored.id, None)
        if extensions and traces and len(extensions) == len(traces):
            self.rs._last_results[restored.id] = ReasoningResult(tuple(extensions), 0.0, "Restored", tuple(traces))
        meta = self.store.meta(restored.id)
        for name in [n for n in meta["interps"] if n not in interps]:
            meta["interps"].pop(name)
        for name, interp in interps.items():
            meta["interps"].setdefault(name, self._opaque_draft(interp))
        self._vcache.pop(restored.id, None)
        meta["edited_at"] = datetime.now().isoformat()
        label = f"v{target.number}" if target else "an earlier version"
        self.store.log("version_restored", restored.id, restored.name, f"{restored.name} · restored {label}", "blue")
        self._saved()
        return label

    # ------------------------------------------------------------ activity
    def activity(self, theory_name=None, category=None):
        events = []
        for event in reversed(self.store.data["activity"]):
            title, cat = EVENT_INFO.get(event["type"], (event["type"], "Edits"))
            if theory_name and theory_name != "All theories" and event.get("theory") != theory_name:
                continue
            if category and category != "All event types" and cat != category:
                continue
            events.append({**event, "title": title, "category": cat,
                           "when": datetime.fromisoformat(event["ts"])})
        return events

    def activity_theory_names(self):
        names = []
        for event in self.store.data["activity"]:
            if event.get("theory") and event["theory"] not in names:
                names.append(event["theory"])
        return names

    # ----------------------------------------------------- interpretations
    def interpretation_names(self, theory=None):
        theory = theory or self.require_current()
        return list(self.store.meta(theory.id)["interps"].keys())

    def _opaque_draft(self, interp):
        return {"domain": ", ".join(sorted(interp.domain)), "constants": dict(interp.constants),
                "predicates": {}, "functions": {}, "opaque": True, "saved": True}

    def new_interpretation(self, name):
        theory = self.require_current()
        name = (name or "").strip()
        if not name:
            raise ValueError("Give the interpretation a name.")
        meta = self.store.meta(theory.id)
        if name in meta["interps"]:
            raise ValueError(f"An interpretation called “{name}” already exists.")
        meta["interps"][name] = {"domain": ", ".join(self.domain_of(theory)), "constants": {},
                                 "predicates": {}, "functions": {}, "saved": False}
        self._auto_map_constants(theory, meta["interps"][name])
        self.store.save()
        return name

    def interpretation(self, name):
        theory = self.require_current()
        return self.store.meta(theory.id)["interps"][name]

    def remove_interpretation(self, name):
        theory = self.require_current()
        meta = self.store.meta(theory.id)
        draft = meta["interps"].pop(name, None)
        if draft and name in self.ts.get_interpretations(theory):
            self.ts.remove_interpretation(theory, name)
            self._changed(theory, "interpretation_removed", name, content=False)
        else:
            self.store.save()

    def symbols(self, theory=None):
        theory = theory or self.require_current()
        predicates = sorted(predicate_arities(theory).items())
        functions = sorted(theory.get_function_symbols())
        return predicates, _constant_names(theory), functions

    def _auto_map_constants(self, theory, draft):
        elements = [e.strip() for e in draft["domain"].split(",") if e.strip()]
        for constant in _constant_names(theory):
            if draft["constants"].get(constant) not in elements:
                draft["constants"][constant] = constant if constant in elements else (elements[0] if elements else "")

    def apply_interpretation_domain(self, name, text):
        theory = self.require_current()
        domain = parse_domain(text)
        draft = self.interpretation(name)
        draft["domain"] = ", ".join(sorted(domain))
        self._auto_map_constants(theory, draft)
        self.store.save()
        return draft

    def set_constant(self, name, constant, element):
        draft = self.interpretation(name)
        draft["constants"][constant] = element
        self.store.save()

    @staticmethod
    def stub(symbol, arity, is_function=False):
        params = ", ".join(PARAM_NAMES[:arity])
        body = f"return {PARAM_NAMES[0]}" if is_function and arity else ("return x" if is_function else "return False")
        return f"def {symbol}({params}):\n    {body}"

    def symbol_source(self, name, kind, symbol, arity):
        draft = self.interpretation(name)
        key = f"{symbol}/{arity}"
        source = draft[kind].get(key)
        if source is not None:
            return source, True
        return self.stub(symbol, arity, kind == "functions"), False

    @staticmethod
    def compile_symbol(source, symbol, arity):
        namespace = {"__name__": "__interpretation__"}
        try:
            exec(compile(source, f"<{symbol}>", "exec"), namespace)
        except SyntaxError as error:
            raise ValueError(f"Syntax error on line {error.lineno}: {error.msg}")
        except Exception as error:
            raise ValueError(f"{type(error).__name__}: {error}")
        function = namespace.get(symbol)
        if not callable(function):
            raise ValueError(f"Define a function named {symbol}.")
        try:
            parameters = [p for p in inspect.signature(function).parameters.values()
                          if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
            variadic = any(p.kind == p.VAR_POSITIONAL for p in inspect.signature(function).parameters.values())
        except (TypeError, ValueError):
            parameters, variadic = [], True
        if not variadic and len(parameters) != arity:
            raise ValueError(f"{symbol} must take {plural(arity, 'argument')}, but takes {len(parameters)}.")
        return function

    def _evaluate(self, function, symbol, arity, domain, is_function):
        results = []
        for count, values in enumerate(product(sorted(domain), repeat=arity)):
            if count >= MAX_TEST_CALLS:
                break
            try:
                value = function(*values)
            except Exception as error:
                raise ValueError(f"{symbol}({', '.join(values)}) raised {type(error).__name__}: {error}")
            if is_function:
                if value not in domain:
                    raise ValueError(f"{symbol}({', '.join(values)}) returned {value!r}, which is not in the domain.")
            elif not isinstance(value, bool):
                raise ValueError(f"{symbol}({', '.join(values)}) returned {value!r}; return True or False.")
            results.append((f"{symbol}({', '.join(values)})", value))
        return results

    def test_symbol(self, name, kind, symbol, arity, source):
        draft = self.interpretation(name)
        domain = set(e.strip() for e in draft["domain"].split(",") if e.strip())
        function = self.compile_symbol(source, symbol, arity)
        return self._evaluate(function, symbol, arity, domain, kind == "functions")

    def save_symbol(self, name, kind, symbol, arity, source):
        results = self.test_symbol(name, kind, symbol, arity, source)
        draft = self.interpretation(name)
        draft[kind][f"{symbol}/{arity}"] = source
        self.store.save()
        return results

    def defined_counts(self, name, theory=None):
        theory = theory or self.require_current()
        draft = self.interpretation(name)
        predicates, _c, _f = self.symbols(theory)
        saved = self.ts.get_interpretations(theory).get(name)
        defined = 0
        for symbol, arity in predicates:
            if f"{symbol}/{arity}" in draft["predicates"] or (saved and (symbol, arity) in saved.predicates):
                defined += 1
        return defined, len(predicates)

    def save_interpretation(self, name):
        theory = self.require_current()
        draft = self.interpretation(name)
        domain = parse_domain(draft["domain"])
        predicates, constants, functions = self.symbols(theory)
        saved = self.ts.get_interpretations(theory).get(name)
        mapping = {}
        for constant in constants:
            element = draft["constants"].get(constant)
            if element not in domain:
                raise ValueError(f"Choose a domain element for the constant {constant}.")
            mapping[constant] = element
        predicate_map, function_map = {}, {}
        for symbol, arity in predicates:
            source = draft["predicates"].get(f"{symbol}/{arity}")
            if source is not None:
                function = self.compile_symbol(source, symbol, arity)
                self._evaluate(function, symbol, arity, domain, False)
            elif saved and (symbol, arity) in saved.predicates:
                function = saved.predicates[(symbol, arity)]
            else:
                raise ValueError(f"Define and save the predicate {symbol}/{arity} first.")
            predicate_map[(symbol, arity)] = function
        for symbol, arity in functions:
            source = draft["functions"].get(f"{symbol}/{arity}")
            if source is not None:
                function = self.compile_symbol(source, symbol, arity)
                self._evaluate(function, symbol, arity, domain, True)
            elif saved and (symbol, arity) in saved.functions:
                function = saved.functions[(symbol, arity)]
            else:
                raise ValueError(f"Define and save the function {symbol}/{arity} first.")
            function_map[(symbol, arity)] = function
        interpretation = FirstOrderInterpretation(domain, mapping, function_map, predicate_map)
        existed = name in self.ts.get_interpretations(theory)
        if existed:
            self.ts._modify_theory(theory, lambda: self.ts._interpretations[theory.id].__setitem__(name, interpretation))
        else:
            self.ts.add_interpretation(theory, name, interpretation)
        draft["saved"] = True
        self._changed(theory, "interpretation_saved", name, content=False)

    # ----------------------------------------------------- validator scratch
    def scratch_domain(self):
        return parse_domain(self.scratch.domain_text)

    def scratch_apply_domain(self, text):
        parse_domain(text)
        self.scratch.domain_text = ", ".join(sorted(parse_domain(text)))
        self.scratch.touched = True

    def scratch_load_active(self):
        theory = self.require_current()
        scratch = self.scratch
        scratch.domain_text = ", ".join(self.domain_of(theory))
        scratch.facts = [row.formula for row in self.facts(theory)]
        scratch.defaults = [row.rule for row in self.defaults(theory)]
        scratch.draft, scratch.candidates = [], []
        scratch.touched = True

    def scratch_add_fact(self, text):
        formula = parse_formula(text, self.scratch_domain())
        if formula in self.scratch.facts:
            raise ValueError("This fact is already in the theory.")
        self.scratch.facts.append(formula)
        self.scratch.touched = True

    def scratch_edit_fact(self, index, text):
        formula = parse_formula(text, self.scratch_domain())
        if formula in self.scratch.facts and self.scratch.facts[index] != formula:
            raise ValueError("This fact is already in the theory.")
        self.scratch.facts[index] = formula

    def scratch_add_default(self, text):
        rule = parse_default(text, self.scratch_domain())
        if rule in self.scratch.defaults:
            raise ValueError("This default rule is already in the theory.")
        self.scratch.defaults.append(rule)
        self.scratch.touched = True

    def scratch_edit_default(self, index, text):
        rule = parse_default(text, self.scratch_domain())
        if rule in self.scratch.defaults and self.scratch.defaults[index] != rule:
            raise ValueError("This default rule is already in the theory.")
        self.scratch.defaults[index] = rule

    def scratch_add_formula(self, text):
        formula = parse_formula(text, self.scratch_domain())
        if formula in self.scratch.draft:
            raise ValueError("This formula is already in the draft.")
        self.scratch.draft.append(formula)

    def scratch_remove_fact(self, index):
        del self.scratch.facts[index]
        self.scratch.touched = True

    def scratch_remove_default(self, index):
        del self.scratch.defaults[index]
        self.scratch.touched = True

    def scratch_remove_formula(self, index):
        del self.scratch.draft[index]

    def scratch_remove_candidate(self, index):
        del self.scratch.candidates[index]

    def scratch_add_candidate(self):
        if not self.scratch.draft:
            raise ValueError("Add at least one formula before adding this candidate.")
        self.scratch.candidates.append(list(self.scratch.draft))
        self.scratch.draft = []

    def scratch_edit_candidate(self, index):
        self.scratch.draft = list(self.scratch.candidates.pop(index))

    def validate_submission(self):
        scratch = self.scratch
        domain = self.scratch_domain()
        theory = DefaultTheory(facts=scratch.facts, defaults=scratch.defaults, name="scratch")
        self.ts._domains[theory.id] = set(domain)
        reasoning = LogicalEntailment()
        if not scratch.candidates:
            raise ValueError("Add at least one extension to validate.")
        reports, valid_candidates = [], []
        domain_ok = True
        for i, formulas in enumerate(scratch.candidates, 1):
            label = f"E{i}"
            outside = sorted({c.name if hasattr(c, "name") else str(c)
                              for f in formulas for c in f.get_constants()} - set(domain))
            if outside:
                domain_ok = False
            try:
                extension = Extension(formulas=formulas)
                result = self.rs.validate_extensions(theory, [extension])[0]
            except Exception as error:
                reports.append(CandidateReport(label, None, "Error", friendly_error(error), formulas))
                continue
            if result.is_valid is True:
                reports.append(CandidateReport(label, True, "Correct", "Fixed-point condition satisfied", formulas))
                valid_candidates.append(extension)
            elif result.is_valid is None:
                reports.append(CandidateReport(label, None, "Inconclusive", "Search limit reached", formulas))
            else:
                failed = " ".join(result.failed_checks)
                if "inclusion" in failed:
                    missing = []
                    for fact in scratch.facts:
                        try:
                            if fact not in formulas and not reasoning.entails(DefaultTheory(facts=formulas), fact):
                                missing.append(fmt_formula(fact))
                        except RuntimeError:
                            pass
                    detail = ("Initial facts not preserved", f"{label} is missing the initial fact{'s' if len(missing) > 1 else ''} "
                              f"{', '.join(missing) or 'of the theory'}. Add {'them' if len(missing) > 1 else 'it'} and validate again.")
                elif "closure" in failed:
                    detail = ("Default rules not closed", f"{label} does not contain the conclusion of a default that applies to it.")
                else:
                    detail = ("Fixed-point condition not satisfied", f"{label} is not equal to what its own defaults generate.")
                reports.append(CandidateReport(label, False, "Incorrect", detail[0], formulas, detail[1]))
        correct = sum(1 for r in reports if r.valid is True)
        complete = None
        expected = 0
        try:
            real = self.rs.calculate_extensions(theory).extensions
            expected = len(real)
            complete = all(any(_same_theory(set(r.get_formulas()), set(c.get_formulas()), reasoning)
                               for c in valid_candidates) for r in real) and correct == len(reports)
        except Exception:
            complete = None
        problems = [r for r in reports if r.valid is not True]
        if problems:
            wrong = [r for r in problems]
            first = wrong[0].problem or wrong[0].detail
            headline = ("One candidate is not an extension." if len(wrong) == 1
                        else f"{len(wrong)} candidates are not extensions.")
            message, tone = first, "red"
        elif complete:
            headline, tone = "Correct submission.", "green"
            message = f"All {plural(len(reports), 'candidate')} are extensions and no extension is missing."
        else:
            headline, tone = "Some extensions are missing.", "amber"
            message = (f"Every candidate is correct, but the theory has {plural(expected, 'extension')} "
                       f"and you submitted {len(reports)}." if complete is False else "Every candidate is correct.")
        report = SubmissionReport(True, domain_ok, reports, correct, complete, headline, message, tone)
        theory_name = self.current.name if self.current else "Custom submission"
        self.store.log("extensions_checked", self.current.id if self.current else None, theory_name,
                       f"Custom submission · {correct} of {len(reports)} correct", "green" if tone == "green" else "red")
        self._saved()
        return report
