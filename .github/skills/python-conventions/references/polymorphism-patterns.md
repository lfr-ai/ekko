# Polymorphism patterns

Loaded on demand from `python-conventions/SKILL.md` — read this only when
choosing how to model variation (multiple types/behaviors behind one call
site), reviewing an `isinstance`/type-tag chain, or adding a new port/adapter.

## Decision table

| Situation | Use | Why |
| --- | --- | --- |
| Adapters must satisfy a port (repository, client, store) | `Protocol` (structural) | No inheritance coupling; a `Fake*` test double satisfies it without subclassing (PEP 544) |
| Several implementations share real behavior, not just a signature | `ABC` + `@abstractmethod` | Only justified when there is common code to inherit — an interface alone stays `Protocol` |
| A closed set of variants (an enum or discriminated union you own) | `match` with `assert_never` for exhaustiveness; a dispatch table for simple lookup | No class per variant; a dictionary alone does not prove complete coverage |
| Dispatch on a type you don't own (stdlib/third-party) and can't add a method to | `functools.singledispatch` / `singledispatchmethod` | Extends behavior for a foreign type without monkeypatching or wrapping |
| Ad hoc interop with a foreign/dynamic object at a single call site, no repeated shape | `hasattr`/`getattr` runtime duck typing | A `Protocol` adds no value for one call site with no second user (PEP 544 calls the typed form "static duck-typing" — reach for it once the shape repeats) |
| Only one implementation exists and no second is planned | A plain function or class — no abstraction | Speculative generality (YAGNI); add the seam when a second implementation is real |

## Nominal vs structural typing

Python supports both; this codebase uses each deliberately (PEP 544 keeps them
complementary — it does not replace nominal typing):

- **Structural** (`Protocol` — PEP 544 "static duck typing") — compatibility is
  by *shape*: any object with matching members qualifies, with no import or base
  class. The default for **ports**, so a `Fake*` double or a third-party object
  satisfies the contract without subclassing it.
- **Nominal** (explicit `class Adapter(Port)`, `ABC`, `Enum`) — compatibility is
  by *declared identity* in the MRO. Use it when you need `isinstance`, shared
  executable code (an `ABC` template method), or a closed identity a checker can
  reason about exhaustively.

Adapters take **both**: a structural `Protocol` port *and* an explicit nominal
base (`class ChatClient(ChatClientPort)`) so the checker verifies the
implementation and `@override` guards every method. Mark a port
`@runtime_checkable` only when a real `isinstance` gate needs it — it checks
member *presence*, not signatures, and `issubclass` works only for method-only
(non-data) protocols (PEP 544).

## Structural polymorphism via `Protocol` (default in this codebase)

Every port in `core/ports/` is a `Protocol`; every adapter subclasses its port
explicitly and decorates each method `@override` (mechanical Liskov
Substitution signature check — a narrowed parameter fails type checking,
but exception contracts and runtime behavior require review/tests). See the `ddd` skill's
[`assets/service_port_protocol.py.template`](../../ddd/assets/service_port_protocol.py.template) +
[`assets/service_adapter.py.template`](../../ddd/assets/service_adapter.py.template),
and `ddd`'s [`check_port_adapter_binding.py`](../../ddd/scripts/check_port_adapter_binding.py), which enforces both the
`Protocol` base and the `@override` decorator.

```python
class ChatClientPort(Protocol):
    async def complete(self, *, prompt: str) -> str: ...


class ChatClient(ChatClientPort):
    @override
    async def complete(self, *, prompt: str) -> str: ...
```

Prefer `Protocol` over `ABC` for ports: it needs no shared `__init__`, a test
double satisfies it structurally, and it does not force every adapter into one
inheritance tree. Reach for `ABC` only when adapters genuinely share
executable code (a template-method base), never merely to declare a shape.

## Replace Conditional with Polymorphism

Behavioral `isinstance`/type-tag chains that require edits at multiple call
sites for each new type are an Open/Closed smell (see `solid-review`). Use
polymorphism when variation is real; keep dispatch in one composition seam:

```python
# Before: every new kind requires editing this function
def render(shape: object) -> str:
    if isinstance(shape, Circle):
        return f"circle r={shape.radius}"
    if isinstance(shape, Square):
        return f"square s={shape.side}"
    raise TypeError(f"Unsupported shape: {type(shape)!r}")


# After: adding Triangle only adds a class + a registry entry
class ShapeRendererPort(Protocol):
    def render(self) -> str: ...


class Circle(ShapeRendererPort):
    @override
    def render(self) -> str:
        return f"circle r={self.radius}"


class Square(ShapeRendererPort):
    @override
    def render(self) -> str:
        return f"square s={self.side}"


def render(shape: ShapeRendererPort) -> str:
    return shape.render()
```

Do not apply this refactor to a **closed** enum-driven set (see next
section) — a `match` on your own `StrEnum` is not the smell this fixes; the
smell is a chain that must be edited at multiple call sites every time a new
*type* appears.

## Closed variant sets: `match`/dispatch table over subclassing

When the set of variants is a `StrEnum`/`IntEnum` you own and rarely
changes, a `match` statement or a `dict[Enum, Callable]` is simpler than a
class per variant — `ty`/`ruff` cannot prove exhaustiveness across separate
classes. Use `typing.assert_never` in the fallback so the checker reports a
new unhandled member; a lookup table alone cannot establish exhaustiveness:

```python
from typing import assert_never


match strategy:
    case RagStrategy.LIGHT:
        return LightRetriever()
    case RagStrategy.DEEP:
        return DeepRetriever()
    case RagStrategy.GRAPH:
        return GraphRetriever()
    case _:
        assert_never(strategy)
```

`assert_never` raises if reached; it is not external-input validation.

## Type narrowing

Type annotations are not runtime validation. Parse/validate external data once
with the existing boundary validator; do not recheck an internally guaranteed
type just because it has an annotation. Keep checks for genuine unions,
optional values, domain invariants, and untrusted inputs. A narrowing check
is not an Open/Closed violation by itself.

| Need | Use |
| --- | --- |
| Distinguish runtime classes or remove `None` | Inline `isinstance(value, Class)` or `value is not None`; no wrapper for a trivial check |
| Reuse a compound predicate with a target assignable to its input | `TypeIs[T]`: true branch intersects with `T`; false branch excludes `T`; return true **iff** the value is a `T` |
| Deliberately narrow incompatible invariant containers, or accept only some valid `T` values | `TypeGuard[T]`: true branch becomes `T`; false branch stays unchanged; every true result must establish `T` |
| A fixed dictionary shape | `TypedDict` for static keys/values; validate required keys and value types at the boundary, never `isinstance(value, SomeTypedDict)` |
| A behavioral contract | `Protocol` for static structural typing, not dictionary validation; `@runtime_checkable` checks member presence, not signatures or member types |

Import from stdlib `typing` when supported by the declared Python floor
(`TypeIs`: 3.13; `TypeGuard`: 3.10; `assert_never`: 3.11). “istype” is not a
stdlib narrowing API: use `isinstance` or `TypeIs`, not a new `istype`/`typeguard`
dependency. `isinstance` includes subclasses (`bool` is an `int`); use exact
type identity only when the boundary contract explicitly excludes subclasses.
Parameterized generics such as `list[str]` are not valid `isinstance` targets.

```python
from typing import TypeGuard, TypeIs


def is_pair(value: tuple[str, ...], /) -> TypeIs[tuple[str, str]]:
    return len(value) == 2  # Fixed tuple arity, not a configurable threshold.


def is_str_list(value: list[object], /) -> TypeGuard[list[str]]:
    return all(isinstance(item, str) for item in value)
```

Bad: `TypeIs[int]` returning `isinstance(value, int) and value > 0` wrongly
excludes nonpositive integers in the false branch. Use ordinary `bool` when no
type refinement is needed, or `TypeGuard` for intentional positive-only
narrowing. Do not copy `TypeGuard`'s invariant-container pattern where an
immutable/covariant view or parsed copy suffices: aliases can mutate the
original and invalidate the guarantee. Shared mutation, callbacks, and `await`
can invalidate either predicate's narrowing; neither freezes the input.
Test predicate acceptance/rejection and edge cases; checkers trust their
declared result and cannot prove that the implementation is sound.

Sources: [Python typing guide](https://typing.python.org/en/latest/guides/type_narrowing.html),
[stdlib typing](https://docs.python.org/3/library/typing.html),
[isinstance](https://docs.python.org/3/library/functions.html#isinstance), and
[exhaustiveness](https://typing.python.org/en/latest/guides/unreachable.html).

## `functools.singledispatch` for foreign types

Use `singledispatch`/`singledispatchmethod` only when the variation is on a
type you cannot add a method to (stdlib types, third-party DTOs) — never as a
substitute for `Protocol` on your own ports:

```python
from functools import singledispatch


@singledispatch
def to_jsonable(value: object) -> object:
    raise TypeError(f"Unsupported type: {type(value)!r}")


@to_jsonable.register
def _(value: Decimal) -> str:
    return str(value)


@to_jsonable.register
def _(value: datetime) -> str:
    return value.isoformat()
```

## Anti-patterns

- **Speculative interface** — introducing a `Protocol`/`ABC`/Strategy for a
  single call site with no second implementation planned (see the
  `solid-review` agent's own anti-pattern list and the `ponytail`/minimalism
  skill). Add the abstraction when the second real implementation exists.
- **Inheritance for code reuse only** — subclassing purely to share a helper
  method with no "is-a"/substitutability relationship. Extract the helper
  into a module function or compose it instead.
- **`isinstance` chain that keeps growing** — a strong signal a `Protocol` +
  `@override` pair belongs here instead (see "Replace Conditional with
  Polymorphism" above).
- **Breaking a subtype's contract** — an override that accepts a narrower
  input or raises a broader exception than its `Protocol`/`ABC` declares
  breaks Liskov Substitution even though `@override` alone cannot detect a
  narrowed *runtime* precondition — review call sites, not just signatures.

## `@final` / `@override` placement

Import both from `typing`, never `typing_extensions`. Order: `@final` directly
above `class`, `@override` directly above `def`.

| Symbol | Apply to | Skip on |
| --- | --- | --- |
| `@final` | Composed service classes (handlers, orchestrators, services, clients, repositories, stores, managers, configs, the container) and any method subclasses must not override | An `ABC`, `Protocol`, or extension base others deliberately subclass; data types; edge adapters; `_`-prefixed classes |
| `@override` | Every concrete override of a base/`ABC`/`Protocol` member the class explicitly subclasses | `__init__`/`__new__`/`__post_init__`; a new `@abstractmethod`; data types; edge adapters; `_`-prefixed classes |

`@final` seals a class against subclassing and a method against override;
`@override` is a mechanical Liskov check the type checker verifies against the
declared base. A class is often both (`@final` on the class, `@override` on the
port methods it implements). Never `@final` a type designed as an extension
point, and never `@override` a method whose base does not declare it.
