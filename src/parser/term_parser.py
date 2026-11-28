from src.models.terms import *
from src.parser.tokenizer import TokenType

# Parse terms: variables, constants and function terms
class TermParser:
    def __init__(self, tokenizer):
        self.tokenizer = tokenizer

    # Choose the right kind of term from the next tokens
    def parse_term(self):
        if self.tokenizer.is_at_end():
            raise SyntaxError("Unexpected end of input")
        term = self.tokenizer.peek_token(0)
        if self.tokenizer.match(TokenType.IDENTIFIER):
            next_token = self.tokenizer.peek_token(1)
            if next_token.type == TokenType.LPAREN:
                return self.parse_function_term()
            elif term.value.islower():
                return self.parse_variable()
            elif term.value[0].isupper():
                return self.parse_constant()
        raise SyntaxError("Expected a term")

    # Parse a variable (lowercase name)
    def parse_variable(self):
        token = self.tokenizer.consume(TokenType.IDENTIFIER)
        return Variable(token.value)

    # Parse a constant (uppercase name)
    def parse_constant(self):
        token = self.tokenizer.consume(TokenType.IDENTIFIER)
        return Constant(token.value)

    # Parse a function term such as f(x, A)
    def parse_function_term(self):
        token = self.tokenizer.consume(TokenType.IDENTIFIER)
        if self.tokenizer.match(TokenType.LPAREN):
            self.tokenizer.consume(TokenType.LPAREN)
            return FunctionTerm(token.value, self.parse_arguments())
        else:
            raise SyntaxError("Expected a function")

    # Parse a comma-separated argument list up to ')'
    def parse_arguments(self):
        arguments = []
        if self.tokenizer.peek_token(0).type == TokenType.RPAREN:
            self.tokenizer.consume(TokenType.RPAREN)
            return arguments
        arguments.append(self.parse_term())
        while self.tokenizer.peek_token(0).type == TokenType.COMMA:
            self.tokenizer.consume(TokenType.COMMA)
            arguments.append(self.parse_term())
        self.tokenizer.consume(TokenType.RPAREN)
        return arguments