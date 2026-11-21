from dataclasses import dataclass, field
from typing import Optional, FrozenSet, Iterable

from src.models.formulas import Formula

## frozen=True makes instances immutable and hashable 
@dataclass(frozen=True)
class DefaultRule:
    prerequisite: Formula
    justifications: FrozenSet[Formula]
    conclusion: Formula

    name: Optional[str] = field(
        default=None,
        compare=False,
        hash=False
    )

    def __post_init__(self):
        #check that prerequisite is a valid formula
        if not isinstance(self.prerequisite,Formula):
            raise TypeError("Prerequisite must be a Formula")

        #check that conclusion is a valid formula
        if not isinstance(self.conclusion, Formula):
            raise TypeError("Conclusion must be a formula")

        #convert justification into an immutable set
        try:
            justifications = frozenset(self.justifications)
        except TypeError:
            raise TypeError("justifications must be iterable")

        #verify that every item inside justifiactions is a Formula 
        if not all(
            isinstance(item, Formula)
            for item in justifications
        ):
            raise TypeError(
                "Every justificaton mus be a formula"
            )

        #Bypass frozen=true immutability to store the converted frozenset during initialization
        object.__setattr__(
            self,
            "justifications",
            justifications
        )

        #validate the optional name if one was provided
        if self.name is not None:
            if not isinstance(self.name, str):
                raise TypeError("name must be a string")

            if not self.name.strip():
                raise ValueError("Name must not be empty")


    #Collect and return all unique free variables across the entire rule
    def get_variables(self) -> set:
        variables = set(
            self.prerequisite.get_free_variables()
        )

        for justification in self.justifications:
            variables.update(
                justification.get_free_variables()
            )

        variables.update(
            self.conclusion.get_free_variables()
        )

        return variables

    #Return True if the rule contains no free variables
    def is_ground(self) -> bool:
        return len(self.get_variables()) == 0


    #apply a substitution to the entire default rule
    def substitute(self, substitution):
        return DefaultRule(
            prerequisite=self.prerequisite.substitute(substitution),
            justifications=frozenset(
                justification.substitute(substitution)
                for justification in self.justifications
            ),
            conclusion=self.conclusion.substitute(substitution),
            name=self.name
        )

    
    #Format the rule into standard notation: (prerequisite:justifications)/(conclusion)
    def to_string(self) -> str:
        justifications = ",".join(
            sorted(
                item.to_string()
                for item in self.justifications
            )
        )

        return (
            f"({self.prerequisite.to_string()}:"
            f"{justifications})/"
            f"({self.conclusion.to_string()})"
        )

    def __str__(self) -> str:
        return self.to_string()
 


