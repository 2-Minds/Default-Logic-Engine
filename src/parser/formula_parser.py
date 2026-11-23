from src.models.formulas import (
    PredicateOrProposition,
    Equality,
    Negation,
    Conjunction,
    Disjunction,
    Implication,
    Equivalence,
    ForAll,
    Exists
    ,Truth,
    Falsity,
)

from src.models.terms import Variable
from src.parser.tokenizer import TokenType
from src.parser.term_parser import TermParser


class FormulaParser:

    def __init__(self, tokenizer, domain):
        self.tokenizer = tokenizer
        self.term_parser = TermParser(tokenizer, domain)
        self.domain = domain

    # Public method: parse one complete formula
    
    def parse_formula(self):
    # Parse a complete formula (must reach EOF)
        return self.parse_formula_until({TokenType.EOF})
    
    # Equivalence: p <-> q
    def parse_equivalence(self):
        left = self.parse_implication()

        while self.tokenizer.match(TokenType.EQUIVALENT):
            self.tokenizer.consume(TokenType.EQUIVALENT)
            right = self.parse_implication()
            left = Equivalence(left, right)

        return left

    # Implication: p -> q
    # Right-associative: p -> q -> r means p -> (q -> r)
    def parse_implication(self):
        left = self.parse_disjunction()

        if self.tokenizer.match(TokenType.IMPLIES):
            self.tokenizer.consume(TokenType.IMPLIES)
            right = self.parse_implication()
            return Implication(left, right)

        return left

    # Disjunction: p | q
    def parse_disjunction(self):
        left = self.parse_conjunction()

        while self.tokenizer.match(TokenType.OR):
            self.tokenizer.consume(TokenType.OR)
            right = self.parse_conjunction()
            left = Disjunction(left, right)

        return left

    # Conjunction: p & q
    def parse_conjunction(self):
        left = self.parse_unary()

        while self.tokenizer.match(TokenType.AND):
            self.tokenizer.consume(TokenType.AND)
            right = self.parse_unary()
            left = Conjunction(left, right)

        return left

    # Negation and quantifiers
    def parse_unary(self):

        # Negation: ~p
        if self.tokenizer.match(TokenType.NOT):
            self.tokenizer.consume(TokenType.NOT)
            return Negation(self.parse_unary())

        # Universal quantifier: forall x ...
        if self.tokenizer.match(TokenType.FORALL):
            return self.parse_quantifier(ForAll)

        # Existential quantifier: exists x ...
        if self.tokenizer.match(TokenType.EXISTS):
            return self.parse_quantifier(Exists)

        return self.parse_atomic()

    # Parse forall x, y ... or exists x, y ...
    def parse_quantifier(self, quantifier_class):
        self.tokenizer.consume(
            TokenType.FORALL
            if quantifier_class is ForAll
            else TokenType.EXISTS
        )

        variables = []

        # At least one variable is required
        token = self.tokenizer.consume(TokenType.IDENTIFIER)
        if not token.value[0].islower():
            raise SyntaxError(
                f"Expected a lowercase variable after quantifier at position {token.position}, got '{token.value}'"
            )
        variables.append(Variable(token.value))

        # Additional variables separated by commas
        while self.tokenizer.match(TokenType.COMMA):
            self.tokenizer.consume(TokenType.COMMA)
            token = self.tokenizer.consume(TokenType.IDENTIFIER)
            if not token.value[0].islower():
                raise SyntaxError(
                    f"Expected a lowercase variable in quantifier at position {token.position}, got '{token.value}'"
                )

            variables.append(Variable(token.value))

        # The quantified formula follows the variables
        body = self.parse_unary()

        return quantifier_class(variables, body)

    # Atomic formulas: propositions, predicates, equality, parentheses
    def parse_atomic(self):

        # Parenthesized formula: (p -> q)
        if self.tokenizer.match(TokenType.LPAREN):
            self.tokenizer.consume(TokenType.LPAREN)
            formula = self.parse_equivalence()
            self.tokenizer.consume(TokenType.RPAREN)
            return formula
        
        # Truth constant: ⊤
        if self.tokenizer.match(TokenType.TRUE):
            self.tokenizer.consume(TokenType.TRUE)
            return Truth()

        # Falsity constant: ⊥
        if self.tokenizer.match(TokenType.FALSE):
            self.tokenizer.consume(TokenType.FALSE)
            return Falsity()
        
        token = self.tokenizer.peek_token(0)

        if token.type != TokenType.IDENTIFIER:
            raise SyntaxError(
                f"Expected a formula at position {token.position}"
            )

        # Uppercase identifier followed by '(' is a predicate:
        # Bird(x), Likes(x, y)
        if token.value[0].isupper() and self.tokenizer.peek_token(1).type == TokenType.LPAREN:
            return self.parse_predicate()

        # Otherwise, try to recognize an equality:
        # x = y, father(x) = y
        if self._looks_like_equality():
            return self.parse_equality()

        # Uppercase identifier without arguments:
        # Bird
        if token.value[0].isupper():
            # Reject domain constants used alone as formulas
            if token.value in self.domain:
                raise SyntaxError(
                    f"Constant '{token.value}' cannot be used as a formula"
                )
            self.tokenizer.consume(TokenType.IDENTIFIER)
            return PredicateOrProposition(token.value, [])
        raise SyntaxError(
            f"Invalid formula starting with '{token.value}' at position {token.position}. "
            "Propositions and predicates must start with an uppercase letter."
        )


    # Parse a predicate and its arguments
    def parse_predicate(self):
        token = self.tokenizer.consume(TokenType.IDENTIFIER)

        self.tokenizer.consume(TokenType.LPAREN)

        arguments = []

        # Empty argument list: Predicate()
        if self.tokenizer.match(TokenType.RPAREN):
            self.tokenizer.consume(TokenType.RPAREN)
            return PredicateOrProposition(token.value, arguments)

        arguments.append(self.term_parser.parse_term())

        while self.tokenizer.match(TokenType.COMMA):
            self.tokenizer.consume(TokenType.COMMA)
            arguments.append(self.term_parser.parse_term())

        self.tokenizer.consume(TokenType.RPAREN)

        return PredicateOrProposition(token.value, arguments)

    # Check whether the next expression has the structure of an equality
    def _looks_like_equality(self):
        first = self.tokenizer.peek_token(0)
        second = self.tokenizer.peek_token(1)

        # Lowercase identifier followed by '(' is a function term
        # in this context, for ex: father(x) = y
        if second.type == TokenType.LPAREN:
            return first.value[0].islower()

        # An identifier followed directly by '=' or '!='
        if second.type in (TokenType.EQUALS, TokenType.NOT_EQUALS):
            return True

        # A domain constant can be used in an equality
        return first.value in self.domain and second.type in (
            TokenType.EQUALS,
            TokenType.NOT_EQUALS,
        )

    # Parse equality: x = y or x != y
    def parse_equality(self):
        left = self.term_parser.parse_term()

        if self.tokenizer.match(TokenType.EQUALS):
            self.tokenizer.consume(TokenType.EQUALS)
            right = self.term_parser.parse_term()
            return Equality(left, right)

        if self.tokenizer.match(TokenType.NOT_EQUALS):
            self.tokenizer.consume(TokenType.NOT_EQUALS)
            right = self.term_parser.parse_term()
            return Negation(Equality(left, right))

        token = self.tokenizer.peek_token(0)
        raise SyntaxError(
            f"Expected '=' or '!=' at position {token.position}"
        )


    #parse a formula and leave the delimiter untouched
    def parse_formula_until(self, stop_tokens):
        formula = self.parse_equivalence()

        token = self.tokenizer.peek_token(0)

        if token.type not in stop_tokens:
            raise SyntaxError(
                f"Expected a delimiter, got '{token.value}' "
                f"at position {token.position}"
            )

        return formula


if __name__ == "__main__":
    from src.parser.tokenizer import Tokenizer
    from src.parser.formula_parser import FormulaParser

    def test_formula(source, domain=None):
        print(f"Input:  {source}")
        try:
            tokenizer = Tokenizer(source)
            parser = FormulaParser(tokenizer, domain or [])
            result = parser.parse_formula()

            print(f"Output: {result!r}")
            print(f"String: {result.to_string()}")
            print("-" * 60)
            return result
        except (SyntaxError, ValueError) as e:
            print(f"Error:  {e}")
            print("-" * 60)
            return None

    def test_until(source, stop_tokens, domain=None):
        print(f"Input:      {source}  (stop at {[t.name for t in stop_tokens]})")
        try:
            tokenizer = Tokenizer(source)
            parser = FormulaParser(tokenizer, domain or [])
            result = parser.parse_formula_until(stop_tokens)
            next_tok = tokenizer.peek_token(0)

            print(f"Parsed:     {result.to_string()}")
            print(f"Stopped at: {next_tok.type.name} ('{next_tok.value}')")
            print("-" * 60)
            return result
        except (SyntaxError, ValueError) as e:
            print(f"Error:      {e}")
            print("-" * 60)
            return None

    print("=== 1. TRUTH & FALSITY CONSTANTS ===")
    test_formula("T")
    test_formula("F")
    test_formula("⊤")
    test_formula("⊥")
    test_formula("T -> Bird(x)")
    test_formula("Bird(x) & ~F")

    print("\n=== 2. PROPOSITIONS & PREDICATES ===")
    test_formula("Rain")
    test_formula("Bird()")
    test_formula("Bird(x)")
    test_formula("Likes(x, y)")
    test_formula("Bird(Tweety)", domain=["Tweety"])
    test_formula("Parent(father(x), mother(y))")
    test_formula("Ancestor(father(father(x)), Tweety)", domain=["Tweety"])

    print("\n=== 3. EQUALITY & INEQUALITY ===")
    test_formula("x = y")
    test_formula("x != y")
    test_formula("x != Tweety", domain=["Tweety"])
    test_formula("Tweety = x", domain=["Tweety"])
    test_formula("father(x) = mother(y)")

    print("\n=== 4. NEGATION & LOGICAL CONNECTIVES ===")
    test_formula("~Rain")
    test_formula("!Bird(x)")
    test_formula("¬Bird(x)")
    test_formula("~~Bird(x)")
    test_formula("Bird(x) & Flies(x)")
    test_formula("Bird(x) && Flies(x)")
    test_formula("Bird(x) | Penguin(x)")
    test_formula("Bird(x) || Penguin(x)")
    test_formula("Bird(x) -> Flies(x)")
    test_formula("Bird(x) <-> Feather(x)")
    test_formula("Bird(x) ∧ ¬Penguin(x) → Flies(x)")

    print("\n=== 5. PRECEDENCE & ASSOCIATIVITY ===")
    test_formula("P -> Q -> R")              # Right-associative: (P → (Q → R))
    test_formula("P <-> Q <-> R")            # Left-associative: ((P ↔ Q) ↔ R)
    test_formula("P & Q | R")                # AND binds tighter than OR: ((P ∧ Q) ∨ R)
    test_formula("P | Q -> R")               # OR binds tighter than IMPLIES: ((P ∨ Q) → R)
    test_formula("P & (Q -> R)")             # Parentheses override precedence
    test_formula("((P | Q) & ~R) <-> S")     # Deeply nested parentheses

    print("\n=== 6. QUANTIFIERS (FORALL & EXISTS) ===")
    test_formula("forall x Bird(x)")
    test_formula("exists x, y Parent(x, y)")
    test_formula("∀ x (Bird(x) -> Flies(x))")
    test_formula("∃ x (Bird(x) & ~Flies(x))")
    test_formula("forall x exists y Likes(x, y)")
    test_formula("forall x (Bird(x) -> exists y Parent(y, x))")

    print("\n=== 7. PARSE_FORMULA_UNTIL (DEFAULT RULE DELIMITERS) ===")
    # Simulating prerequisite stopping before ':'
    test_until("Bird(x) : Flies(x) / Flies(x)", {TokenType.COLON})
    # Simulating justification stopping before ',' or '/'
    test_until("Flies(x), ~Penguin(x) / Flies(x)", {TokenType.COMMA, TokenType.SLASH})
    # Simulating parenthesized default rule stopping before ':'
    test_until("(Bird(x) : Flies(x)) / Flies(x)", {TokenType.COLON, TokenType.RPAREN})
    # Error when stopping at unexpected token
    test_until("Bird(x) & Flies(x)", {TokenType.COLON})

    print("\n=== 8. INVALID FORMULAS (SHOULD PRINT CLEAN ERRORS) ===")
    test_formula("")                                   # Empty input
    test_formula("p")                                  # Lowercase standalone variable
    test_formula("Tweety", domain=["Tweety"])          # Domain constant used alone
    test_formula("father(x)")                          # Function term used alone
    test_formula("Bird(x")                             # Missing closing parenthesis
    test_formula("Bird(x))")                           # Extra closing parenthesis
    test_formula("Bird(x) ->")                         # Trailing operator
    test_formula("-> Bird(x)")                         # Leading binary operator
    test_formula("forall Bird(x)")                     # Uppercase name where variable expected
    test_formula("forall x, y, Bird(x)")               # Trailing comma in quantifier
    test_formula("forall x, x Bird(x)")                # Duplicate variable in quantifier


