from src.models.formulas import Formula
from src.models.extension import Extension
from src.logic.reasoning_result import ReasoningResult, ConsequenceClassification, ConsequenceResult

# Validate the inputs and accept a ReasoningResult
def _check_formula_and_extensions(extensions, formula):
    if not isinstance(formula, Formula):
        raise TypeError("Expected a Formula object")
    if isinstance(extensions, ReasoningResult):
        extensions = extensions.extensions
    elif not isinstance(extensions, (list, set, tuple)):
        raise TypeError("Expected a collection of Extension objects or a ReasoningResult")
    for extension in extensions:
        if not isinstance(extension, Extension):
            raise TypeError("Expected an Extension object")
    return extensions

# Shared check for credulous and skeptical entailment
def _is_credulously_or_skeptically_entailed(formula, extensions, credulous_or_skeptical):
    extensions = _check_formula_and_extensions(extensions, formula)
    if credulous_or_skeptical not in ["credulously", "skeptically"]: raise ValueError(f"Expected \"credulously\" or \"skeptically\".")
    if not extensions:
        return False
    for extension in extensions:
        if (extension.contains(formula)) == (credulous_or_skeptical == "credulously"):
            return "credulously" == credulous_or_skeptical
    return "credulously" != credulous_or_skeptical

# True if the formula is in at least one extension
def is_credulously_entailed(formula, extensions):
    return _is_credulously_or_skeptically_entailed(formula, extensions, "credulously")

# True if the formula is in every extension
def is_skeptically_entailed(formula, extensions):
    return _is_credulously_or_skeptically_entailed(formula, extensions, "skeptically")

# Shared filter for extensions with or without the formula
def _get_extensions_containing_or_rejecting(formula, extensions, contain_reject):
    extensions = _check_formula_and_extensions(extensions, formula)
    if contain_reject not in ["containing", "rejecting"]: raise ValueError(f"Expected \"containing\" or \"rejecting\".")
    result = set()
    for extension in extensions:
        if (extension.contains(formula)) == (contain_reject == "containing"):
            result.add(extension)
    return result

# Extensions that contain the formula
def get_extensions_containing(formula, extensions):
    return _get_extensions_containing_or_rejecting(formula, extensions, "containing")

# Extensions that do not contain the formula
def get_extensions_rejecting(formula, extensions):
    return _get_extensions_containing_or_rejecting(formula, extensions, "rejecting")

# Classify the formula as skeptical, credulous or rejected
def classify_consequence(formula, extensions):
    extensions = _check_formula_and_extensions(extensions, formula)
    supporting = get_extensions_containing(formula, extensions)
    rejecting = get_extensions_rejecting(formula, extensions)
    if not extensions:
        classification = ConsequenceClassification.NO_EXTENSIONS
    elif not rejecting:
        classification = ConsequenceClassification.SKEPTICAL
    elif supporting:
        classification = ConsequenceClassification.CREDULOUS
    else:
        classification = ConsequenceClassification.REJECTED

    return ConsequenceResult(
        formula=formula,
        classification=classification,
        supporting_extensions=tuple(supporting),
        rejecting_extensions=tuple(rejecting)
    )