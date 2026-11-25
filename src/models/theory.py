from src.models.formulas import Formula
from src.models.default_rule import DefaultRule


class DefaultTheory:
    def __init__(self,id=None ,facts=None, defaults=None,name=None):
        self.id = id
        self._facts = set()
        self._defaults = set()
        self.name = name

        #validate the theory id if provided
        if id is not None:
            if isinstance(id, bool) or not isinstance(id, int):
                raise TypeError("ID must be an integer or None")

            if id <= 0:
                raise ValueError("ID must be a positive integer")
        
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

    #remove all facts and defaults from the teory
    def clear(self):
        self._facts.clear()
        self._defaults.clear()

    #Returns all the predicate symbols used in the theory
    def get_predicates(self) -> set:
        predicates = set()

        # Collect predicates from facts
        for fact in self._facts:
            predicates.update(fact.get_predicates_or_propositions())

        # Collect predicates from default rules
        for default in self._defaults:
            predicates.update(default.prerequisite.get_predicates_or_propositions())

            for justification in default.justifications:
                predicates.update(justification.get_predicates_or_propositions())

            predicates.update(default.conclusion.get_predicates_or_propositions())

        return predicates
            

    #Returns all constant symbols used in the theory
    def get_constants(self) -> set:
        constants = set() 
        # Collect constants from facts
        for fact in self._facts:
            constants.update(fact.get_constants())

        # Collect constants from default rules
        for default in self._defaults:
            constants.update(default.prerequisite.get_constants())

            for justification in default.justifications:
                constants.update(justification.get_constants())

            constants.update(default.conclusion.get_constants())

        return constants
    
    #Returns all variables appearing in the theory.
    def get_variables(self) -> set:
        variables = set()

        # Collect variables from facts
        for fact in self._facts:
            variables.update(fact.get_variables())

        # Collect variables from default rules
        for default in self._defaults:
            variables.update(default.prerequisite.get_variables())
            for justification in default.justifications:
                variables.update(justification.get_variables())

            variables.update(default.conclusion.get_variables())
        return variables
        
    #Returns all functions symbols appearing in the theory
    def get_function_symbols(self):
        function_symbols = set()

        # Collect functions symbols from facts
        for fact in self._facts:
            function_symbols.update(fact.get_function_symbols())

        # Collect functions symbols from default rules
        for default in self._defaults:
            function_symbols.update(default.prerequisite.get_function_symbols())

            for justification in default.justifications:
                function_symbols.update(justification.get_function_symbols())

            function_symbols.update(default.conclusion.get_function_symbols())

        return function_symbols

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

