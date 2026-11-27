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
