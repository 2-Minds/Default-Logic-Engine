from src.models.formulas import Formula
from src.models.default_rule import DefaultRule

class DefaultTheory:
    def __init__(self,facts=None, defaults=None,name=None):
        self._facts = set()
        self._defaults = set()
        self.name = name

        #validate the theory name if provided
        if name  is not None:
            if not isinstance(name, str):
                raise TypeError("theory name must be a string")

            if not name.strip():
                raise ValueError("theory name must not be empty")

        #add initial facts
        if facts is not None:
            for fact in facts:
                self.add_fact(fact)

        #Add initial defaults
        if defaults is not None:
            for default in defaults:
                self.add_default(default)
    
    
    #add a fact to the theory  
    def add_fact(self, fact):
        if not isinstance(fact, Formula):
            raise TypeError("Fact must be a formula")

        self._facts.add(fact)    

    #remove a fact from the theory
    def remove_fact(self,fact):
        if not isinstance(fact,Formula):
            raise TypeError("Fact must be a formula ")

        self._facts.discard(fact)

    #add a default rule to the theory
    def add_default(self,default):
        if not isinstance(default,DefaultRule):
            raise TypeError("default must be a defaulRule")

        self._defaults.add(default)

    #remove a default rule from the theory
    def remove_default(self,default):
        if not isinstance(default, DefaultRule):
            raise TypeError("Default must be a DefaultRule")

        self._defaults.discard(default)    

    #return a safe copy of facts
    def get_facts(self):
        return frozenset(self._facts)

    #return a safe copy of defaults 
    def get_defaults(self):
        return frozenset(self._defaults)

    #check if the theory is empty
    def is_empty(self):
        return len(self._facts) == 0 and len(self._defaults)== 0

    #display the theory
    def to_string(self):
        facts_text = ", ".join(
            sorted(fact.to_string() for fact in self._facts)
        )

        defaults_text = ", ".join(
            sorted(default.to_string() for default in self._defaults)

        )

        return (
            f"Theory {self.name or ''}\n"
            f"W = {{{facts_text}}}\n"
            f"D = {{{defaults_text}}}"
        )


    def __str__(self):
        return self.to_string()

