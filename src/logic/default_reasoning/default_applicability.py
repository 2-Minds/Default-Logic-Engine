
from src.models.default_rule import DefaultRule
from src.models.extension import Extension
from src.models.formulas import Negation, Formula


#Check whether the prerequisite of a default belongs to the candidate extension
def check_prerequisite(default, candidate_extension):

    _validate_default_and_extension(default, candidate_extension)

    return candidate_extension.contains(default.prerequisite)

#Check whether all justifications are consistent with the candidate extension
def check_all_justifications(default, candidate_extension):
    _validate_default_and_extension(default, candidate_extension)
    for justification in default.justifications:
        if not check_justifications(justification, candidate_extension):
            return False

    return True

# Check whether a single justification is consistent with the candidate extension
def check_justifications(justification, candidate_extension):
    if not isinstance(candidate_extension, Extension):
        raise TypeError("candidate_extension must be an Extension")

    if isinstance(justification, DefaultRule):
        if not justification.justifications:
            return True
        justification = justification.justifications[0]

    if not isinstance(justification, Formula):
        raise TypeError("justification must be a Formula or DefaultRule")

    negated_justification = Negation(justification)
    return not candidate_extension.contains(negated_justification)

#Determine whether a default rule is applicable to a candidate extension
def is_applicable(default, candidate_extension):

    _validate_default_and_extension(default, candidate_extension)

    if not check_prerequisite(default, candidate_extension):
        return False

    if not check_all_justifications(default, candidate_extension):
        return False

    return True


#Validate type of the default rule and candidate extension
def _validate_default_and_extension(default, candidate_extension):

    if not isinstance(default, DefaultRule):
        raise TypeError("default must be a DefaultRule")

    if not isinstance(candidate_extension, Extension):
        raise TypeError("candidate_extension must be an Extension")
