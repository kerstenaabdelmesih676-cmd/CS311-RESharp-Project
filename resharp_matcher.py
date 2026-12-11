"""
Educational derivative-based regular-expression matcher inspired by RE#.

Supported syntax:
  literals, escaped literals, . (any character), concatenation, |, &, ~,
  parentheses, *, +, ?

This is an independent teaching implementation of a restricted fragment.
It is NOT the original RE# engine and does not implement symbolic locations,
lookarounds, Unicode character predicates, prefilters, or .NET integration.
"""
from functools import lru_cache

ZERO = ("zero",)
ONE = ("one",)
_UNIVERSE = ("star", ("any",))  # Sigma*: every finite string over the character universe


def _char(c):
    return ("char", c)


def _not(r):
    if r == ZERO:
        return _UNIVERSE
    if r == _UNIVERSE:
        return ZERO
    if r[0] == "not":
        return r[1]
    return ("not", r)


def _alt(*items):
    flat = []
    for r in items:
        if r == ZERO:
            continue
        flat.extend(r[1:] if r[0] == "alt" else (r,))
    if not flat:
        return ZERO
    unique = set(flat)
    if _UNIVERSE in unique:
        return _UNIVERSE
    result = tuple(sorted(unique, key=repr))
    return result[0] if len(result) == 1 else ("alt",) + result


def _and(*items):
    flat = []
    for r in items:
        if r == ZERO:
            return ZERO
        flat.extend(r[1:] if r[0] == "and" else (r,))
    if not flat:
        return _UNIVERSE
    unique = set(flat)
    if len(unique) == 1:
        return next(iter(unique))
    result = tuple(sorted(unique, key=repr))
    return ("and",) + result


def _cat(*items):
    flat = []
    for r in items:
        if r == ZERO:
            return ZERO
        flat.extend(r[1:] if r[0] == "cat" else (r,))
    flat = [r for r in flat if r != ONE]
    if not flat:
        return ONE
    return flat[0] if len(flat) == 1 else ("cat",) + tuple(flat)


def _star(r):
    if r in (ZERO, ONE):
        return ONE
    if r[0] == "star":
        return r
    return ("star", r)


@lru_cache(maxsize=None)
def nullable(r):
    """Return True if the regular expression accepts the empty string."""
    kind = r[0]
    if kind == "zero":
        return False
    if kind in ("one", "star"):
        return True
    if kind == "char":
        return False
    if kind == "any":
        return False
    if kind == "not":
        return not nullable(r[1])
    if kind == "alt":
        return any(nullable(x) for x in r[1:])
    if kind == "and":
        return all(nullable(x) for x in r[1:])
    if kind == "cat":
        return all(nullable(x) for x in r[1:])
    raise ValueError(f"Unknown expression node: {kind}")


@lru_cache(maxsize=None)
def derivative(r, ch):
    """Brzozowski derivative: the language remaining after consuming ch."""
    kind = r[0]
    if kind in ("zero", "one"):
        return ZERO
    if kind == "char":
        return ONE if r[1] == ch else ZERO
    if kind == "any":
        return ONE
    if kind == "not":
        return _not(derivative(r[1], ch))
    if kind == "alt":
        return _alt(*(derivative(x, ch) for x in r[1:]))
    if kind == "and":
        return _and(*(derivative(x, ch) for x in r[1:]))
    if kind == "star":
        return _cat(derivative(r[1], ch), r)
    if kind == "cat":
        # D(RS) = D(R)S | D(S) when R can match empty.
        terms = []
        parts = r[1:]
        for i, part in enumerate(parts):
            terms.append(_cat(derivative(part, ch), *parts[i + 1:]))
            if not nullable(part):
                break
        return _alt(*terms)
    raise ValueError(f"Unknown expression node: {kind}")


class Parser:
    """Recursive-descent parser with precedence: ~, repetition, concat, &, |."""
    def __init__(self, pattern):
        self.pattern = pattern
        self.i = 0

    def peek(self):
        return self.pattern[self.i] if self.i < len(self.pattern) else None

    def take(self):
        ch = self.peek()
        if ch is not None:
            self.i += 1
        return ch

    def parse(self):
        result = self.parse_alt()
        if self.peek() is not None:
            raise ValueError(f"Unexpected character {self.peek()!r} at position {self.i}")
        return result

    def parse_alt(self):
        items = [self.parse_intersection()]
        while self.peek() == "|":
            self.take()
            items.append(self.parse_intersection())
        return _alt(*items)

    def parse_intersection(self):
        items = [self.parse_concat()]
        while self.peek() == "&":
            self.take()
            items.append(self.parse_concat())
        return _and(*items)

    def parse_concat(self):
        items = []
        while self.peek() is not None and self.peek() not in ")|&":
            items.append(self.parse_repeat())
        return _cat(*items)

    def parse_repeat(self):
        node = self.parse_unary()
        while self.peek() in ("*", "+", "?"):
            op = self.take()
            if op == "*":
                node = _star(node)
            elif op == "+":
                node = _cat(node, _star(node))
            else:
                node = _alt(ONE, node)
        return node

    def parse_unary(self):
        if self.peek() == "~":
            self.take()
            return _not(self.parse_unary())
        return self.parse_atom()

    def parse_atom(self):
        ch = self.take()
        if ch is None:
            raise ValueError("Unexpected end of pattern")
        if ch == "(":
            node = self.parse_alt()
            if self.take() != ")":
                raise ValueError("Missing closing parenthesis")
            return node
        if ch == ".":
            return _UNIVERSE
        if ch == "\\":
            escaped = self.take()
            if escaped is None:
                raise ValueError("A trailing backslash is not a valid escape")
            return _char(escaped)
        if ch in ")|&*+?":
            raise ValueError(f"Unexpected operator {ch!r} at position {self.i - 1}")
        return _char(ch)


class DerivativeMatcher:
    """
    Lazy-DFA matcher. Each residual expression is a DFA state, and each
    (state, input-character) transition is cached and reused.
    """
    def __init__(self, pattern):
        self.pattern = pattern
        self.start_state = Parser(pattern).parse()
        self.transition_cache = {}
        self.states_seen = {self.start_state}

    def transition(self, state, ch):
        key = (state, ch)
        if key not in self.transition_cache:
            next_state = derivative(state, ch)
            self.transition_cache[key] = next_state
            self.states_seen.add(next_state)
        return self.transition_cache[key]

    def fullmatch(self, text):
        state = self.start_state
        for ch in text:
            state = self.transition(state, ch)
        return nullable(state)

    def stats(self):
        return {
            "dfa_states_created": len(self.states_seen),
            "cached_transitions": len(self.transition_cache),
        }


def fullmatch(pattern, text):
    """Convenience function: test whether the entire text matches pattern."""
    return DerivativeMatcher(pattern).fullmatch(text)


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser(description="Educational derivative-based regex matcher")
    cli.add_argument("pattern", help="Pattern using the supported syntax")
    cli.add_argument("text", help="Text to match against the whole pattern")
    args = cli.parse_args()
    matcher = DerivativeMatcher(args.pattern)
    print("MATCH" if matcher.fullmatch(args.text) else "NO MATCH")
    print("DFA statistics:", matcher.stats())
