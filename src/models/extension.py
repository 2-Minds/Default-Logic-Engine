from src.models.formulas import Formula
from src.models.default_rule import DefaultRule


class Extension:
    def __init__(self,id=None, formulas=None, applied_defaults=None):
        self.id = id
        self._formulas = set()
        self._applied_default = set()

        #validate the extension id if provided
        if id is not None:
            if isinstance(id, bool) or not isinstance(id, int):
                raise TypeError("ID must be an integer or None")

            if id <= 0:
                raise ValueError("ID must be a positive integer")
        
        #Add initial formulas
        if formulas is not None:
            for formula in formulas:
                self.add_formula(formula)

        #Add initially applied defaults
        if applied_defaults is not None:
            for default in applied_defaults:
                self.add_applied_default(default)

    #add a formula to the extension
    def add_formula(self, formula):
        if  not isinstance(formula,Formula):
            raise TypeError("formula must be a Formula")
        self._formulas.add(formula)

    #remove a formula from the extension
    def remove_formula(self, formula):
        if  not isinstance(formula,Formula):
            raise TypeError("formula must be a Formula")
        self._formulas.discard(formula)


    #add an applied default rule
    def add_applied_default(self, default):
        if not isinstance(default,DefaultRule):
            raise TypeError("Default must be a DefaultRule")
        self._applied_default.add(default)

    #remove an applied default rule
    def remove_applied_default(self, default):
        if not isinstance(default,DefaultRule):
            raise TypeError("Default must be a DefaultRule")
        self._applied_default.discard(default)

    
    #return a safe  copy of formulas
    def get_formulas(self):
        return frozenset(self._formulas)

    #return a safe  copy of applied defaults
    def get_applied_defaults(self):
        return frozenset(self._applied_default)


    #check if the extension is empty
    def is_empty(self):
        return len(self._formulas) == 0

    #check whether a particular formula is already inside the extension.
    def contains(self, formula):
        if not isinstance(formula, Formula):
            raise TypeError("Formula must be a Formula")
        return formula in self._formulas

    #compares the formulas content for two extension independently of the IDs
    def has_same_content(self, other):
        if not isinstance(other, Extension):
            return False

        return self._formulas == other._formulas
    
    #display the extension
    def to_string(self):
        formulas_text = ", ".join(
            sorted(formula.to_string() for formula in self._formulas)
        )

        defaults_text = ", ".join(
            sorted(default.to_string() for default in self._applied_default)
        )

        return (
            f"Extension ID: {self.id  or ''}\n"
            f"E = {{{formulas_text}}}\n"
            f"Applied defaults = {{{defaults_text}}}"
        )

    def __str__(self):
        return self.to_string()

