# RE#-Inspired Derivative-Based Regex Matcher (CS311 Phase 2)

## Project paper
Ian Erik Varatalu, Margus Veanes, and Juhan Ernits, **“RE#: High Performance
Derivative-Based Regex Matching with Intersection, Complement, and Restricted
Lookarounds,”** Proceedings of the ACM on Programming Languages (POPL), 2025.

- DOI: https://doi.org/10.1145/3704837
- Publisher/author paper page: https://www.microsoft.com/en-us/research/publication/re-high-performance-derivative-based-regex-matching-with-intersection-complement-and-restricted-lookarounds/

## What this implementation does
This project implements an educational, restricted derivative-based regular
expression matcher in Python. It follows the paper's central idea:

1. Parse a regular expression into an expression tree.
2. Read the input one character at a time.
3. Compute the derivative of the current expression for that character.
4. Treat each residual expression as a DFA state.
5. Cache transitions so a previously encountered state/character pair is reused.
6. After the final character, check whether the residual expression is nullable
   (whether it accepts the empty string).

The implementation avoids backtracking. It supports:
- Literals and escaped literal characters (`\\*`, `\\.` etc.)
- `.` for any one character
- Concatenation
- Alternation: `|`
- Intersection: `&`
- Complement: unary `~`
- Kleene star: `*`
- One-or-more: `+`
- Optional: `?`
- Parentheses

## Important scope and simplifications
This is an independent student implementation of a restricted fragment inspired
by the paper, **not a reproduction of the complete industrial RE# engine**.
In particular, it implements full-string matching and does not implement:
- The paper's location-based symbolic derivatives and full search algorithm
- Restricted lookahead/lookbehind
- Character predicates, anchors, Unicode-specific symbolic partitioning
- The .NET parser/runtime integration, vectorized prefilter, or benchmark suite

The complement operator is interpreted over the universe of Python characters.
The parser intentionally supports a small grammar; character classes and
brace quantifiers such as `{2,5}` are not included. These differences should be
mentioned when explaining the implementation.

For a fixed pattern, the matcher processes each input character once; the
transition cache avoids recomputing an already-seen state/character transition.
The number of reachable residual states can depend on the pattern, so this
student implementation should not be presented as a proof or reproduction of
all performance guarantees reported for RE#.

## Requirements
- Python 3.9 or later
- No external packages are required.

## How to run
From this folder:

```bash
python resharp_matcher.py "a(b|c)*d" "abccd"
```

Expected output:

```text
MATCH
DFA statistics: {'dfa_states_created': ..., 'cached_transitions': ...}
```

Try a non-matching input:

```bash
python resharp_matcher.py "a(b|c)*d" "abce"
```

Expected first line: `NO MATCH`.

## Run the test cases
```bash
python -m unittest -v
```

The tests cover:
- The example pattern `a(b|c)*d` used in the Phase 1 presentation
- Repetition and optional operators
- Intersection
- Complement
- Wildcard and escaped characters
- Transition-cache reuse

## Main functions
- `Parser`: converts the supported pattern syntax into an expression tree.
- `nullable(expression)`: checks whether an expression accepts the empty string.
- `derivative(expression, character)`: computes the Brzozowski derivative.
- `DerivativeMatcher.transition(state, character)`: creates or reuses a cached DFA transition.
- `DerivativeMatcher.fullmatch(text)`: checks whether the complete input matches.
- `DerivativeMatcher.stats()`: reports the number of states and cached transitions.

## Example inputs and outputs

| Pattern | Input | Expected result | Reason |
|---|---|---|---|
| `a(b|c)*d` | `abccd` | MATCH | `a`, then any number of `b`/`c`, then `d` |
| `a(b|c)*d` | `ad` | MATCH | Zero repetitions are allowed |
| `a(b|c)*d` | `abce` | NO MATCH | Final required `d` is missing |
| `a*b&ab*` | `ab` | MATCH | The string belongs to both languages |
| `a*b&ab*` | `aab` | NO MATCH | It does not satisfy `ab*` |
| `~a` | `b` | MATCH | `b` is not the single-character string `a` |
| `~a` | `a` | NO MATCH | The string is exactly `a` |

## GitHub submission checklist
Create an individual public or instructor-accessible GitHub repository and upload:
- `resharp_matcher.py`
- `test_resharp_matcher.py`
- `README.md`
- `requirements.txt`

Suggested repository name: `CS311-RE-Regex-Derivatives`.

After testing, use meaningful commits and create a GitHub Release or tag such as `v1.0`, as required by the project brief.
