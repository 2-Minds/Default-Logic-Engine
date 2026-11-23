from src.models.default_rule import DefaultRule
from src.models.formulas import Truth
from src.parser.formula_parser import FormulaParser
from src.parser.tokenizer import TokenType


class DefaultParser:

    def __init__(self, tokenizer, domain=None):
        self.tokenizer = tokenizer
        self.domain = domain if domain is not None else set()

        # FormulaParser shares the same tokenizer.
        # This allows both parsers to advance the same token cursor.
        self.formula_parser = FormulaParser(tokenizer, self.domain)

    # Public method: parse one complete default rule
    def parse_default(self, name=None):
        # Check whether the input is empty
        if self.tokenizer.is_at_end():
            raise SyntaxError("Expected a default rule, got empty input at position 0")

        # Check whether the input wraps (prerequisite:justifications) in parentheses
        has_wrapper = self._has_serialized_wrapper()

        # Consume the opening parenthesis of the wrapper if present
        if has_wrapper:
            self.tokenizer.consume(TokenType.LPAREN)


        # Parse the prerequisite

        if self.tokenizer.match(TokenType.COLON):
            # An empty prerequisite is represented by Truth()
            prerequisite = Truth()
        else:
            try:
                prerequisite = self.formula_parser.parse_formula_until({TokenType.COLON})
            except SyntaxError:
                token = self.tokenizer.peek_token(0)
                raise SyntaxError(
                    f"Invalid prerequisite or missing ':' before '{token.value}' at position {token.position}"
                )
        # Consume the colon separating prerequisite and justifications
        self.tokenizer.consume(TokenType.COLON)


        # Parse the justifications
 
        justifications = []

        # With a wrapper, the justification section ends at ')'
        # Without a wrapper, it ends at '/'
        ending_token = (
            TokenType.RPAREN
            if has_wrapper
            else TokenType.SLASH
        )

        # Reject a leading comma right after ':'
        if self.tokenizer.match(TokenType.COMMA):
            token = self.tokenizer.peek_token(0)
            raise SyntaxError(
                f"Expected a justification before ',' at position {token.position}"
            )

        # An empty justification set is allowed
        while not self.tokenizer.match(ending_token):
            try:
                justification = self.formula_parser.parse_formula_until(
                    {TokenType.COMMA, ending_token}
                )
            except SyntaxError:
                token = self.tokenizer.peek_token(0)
                expected_str = "')'" if has_wrapper else "'/'"
                raise SyntaxError(
                    f"Expected ',' or {expected_str} after justification at position {token.position}"
                )
            
            justifications.append(justification)

            # If there is another justification, consume the comma
            if self.tokenizer.match(TokenType.COMMA):
                self.tokenizer.consume(TokenType.COMMA)

                # A comma must be followed by another formula
                if self.tokenizer.match(ending_token):
                    token = self.tokenizer.peek_token(0)
                    raise SyntaxError(
                        f"Expected a justification before '{token.value}' at position {token.position}"
                    )

                if self.tokenizer.match(TokenType.COMMA):
                    token = self.tokenizer.peek_token(0)
                    raise SyntaxError(
                        f"Expected a justification at position {token.position}"
                    )
            else:
                break

        # Consume the closing parenthesis of (prerequisite:justifications) if present
        if has_wrapper:
            self.tokenizer.consume(TokenType.RPAREN)


        # Parse the conclusion
 
        # Consume the slash separating the default body and conclusion
        self.tokenizer.consume(TokenType.SLASH)

        if self.tokenizer.is_at_end():
            token = self.tokenizer.peek_token(0)
            raise SyntaxError(
                f"Expected a conclusion formula after '/' at position {token.position}"
            )

        try:
            conclusion = self.formula_parser.parse_formula()
        except SyntaxError as e:
            raise SyntaxError(f"Invalid conclusion formula: {e}")

  
        # Construct the DefaultRule
        return DefaultRule(
            prerequisite=prerequisite,
            justifications=justifications,
            conclusion=conclusion,
            name=name
        )


    # Helper: detect outer parentheses around (prereq:justifs) if existe
    def _has_serialized_wrapper(self):

        # If the first token is not '(' there is no outer wrapper
        if not self.tokenizer.match(TokenType.LPAREN):
            return False

        depth = 0
        offset = 0

        # Look ahead without consuming tokens
        while True:

            try:
                token = self.tokenizer.peek_token(offset)
            except IndexError:
                return False

            if token.type == TokenType.EOF:
                return False

            if token.type == TokenType.LPAREN:
                depth += 1

            elif token.type == TokenType.RPAREN:
                depth -= 1

                # The initial parenthesis has been closed
                if depth == 0:

                    try:
                        next_token = self.tokenizer.peek_token(offset + 1)
                    except IndexError:
                        return False

                    # True if followed by '/'
                    return next_token.type == TokenType.SLASH

            elif token.type == TokenType.COLON and depth > 0:

                # A colon before the initial parenthesis closes
                # indicates the wrapped (prereq:justifs) structure
                return True

            offset += 1


# ==================================================
# SELF-TEST SUITE
# ==================================================
if __name__ == "__main__":
    from src.parser.tokenizer import Tokenizer

    def test_default(source, domain=None, name=None):
        print(f"Input:  {source}")
        try:
            tokenizer = Tokenizer(source)
            parser = DefaultParser(tokenizer, domain or [])
            rule = parser.parse_default(name=name)

            print(f"Output: {rule!r}")
            print(f"String: {rule.to_string()}")
            print("-" * 60)
            return rule
        except (SyntaxError, ValueError, TypeError) as e:
            print(f"Error:  {e}")
            print("-" * 60)
            return None

    print("=== 1. ALL THREE VALID RULE FORMATS ===")
    test_default("Bird(x) : Flies(x) / Flies(x)")
    test_default("(Bird(x) : Flies(x)) / Flies(x)")
    test_default("(Bird(x) : Flies(x)) / (Flies(x))")
    test_default("(Bird(x) : Flies(x)) / (Flies(x) & HasWings(x))")

    print("\n=== 2. MULTIPLE JUSTIFICATIONS & COMPLEX PREREQUISITES ===")
    test_default("Bird(x) : Flies(x), ~Penguin(x) / Flies(x)")
    test_default("(Bird(x) & Healthy(x)) : Flies(x) / Flies(x)")
    test_default("Bird(Tweety) : Flies(Tweety) / Flies(Tweety)", domain=["Tweety"])
    test_default("(∀ x Bird(x) : Flies(x)) / CanFly")

    print("\n=== 3. EMPTY PREREQUISITE OR EMPTY JUSTIFICATIONS ===")
    test_default(": Flies(x) / Flies(x)")
    test_default("(: Flies(x)) / Flies(x)")
    test_default("Bird(x) : / Animal(x)")
    test_default("(Bird(x) :) / (Animal(x))")
    test_default(": / Rain")

    print("\n=== 4. ROUND-TRIP TEST (PARSE -> TO_STRING -> PARSE AGAIN) ===")
    original = test_default("Bird(x) : Flies(x), ~Wounded(x) / Flies(x)")
    if original:
        reparsed = test_default(original.to_string())
        assert original == reparsed
        print("[PASS] Round-trip serialization matches original rule!")
        print("-" * 60)

    print("\n=== 5. INVALID DEFAULT RULES (SHOULD PRINT CLEAN ERRORS) ===")
    test_default("")
    test_default("Bird(x) Flies(x) / Flies(x)")
    test_default("Bird(x) : Flies(x)")
    test_default("Bird(x) : Flies(x) /")
    test_default("Bird(x) : Flies(x), / Flies(x)")
    test_default("Bird(x) : , Flies(x) / Flies(x)")
