"""
This module contains functions to test whether
a set of attributes belongs to a given characteristic attribute set class
(e.g. pseudo-intents, minimal generators, etc.)
"""
from collections.abc import Hashable, Iterable, Callable
from itertools import combinations
from typing import TypeVar, Protocol, Literal

#from caspailleur import CAS_POSET
from caspailleur.algorithms.base_functions import powerset

T = TypeVar('T', bound=Hashable)

class DefinitionProtocol(Protocol):
    def __call__(
            self, elements: Iterable[T],
            closure_func: Callable[[Iterable[T]], Iterable[T]],
            /,
            **kwargs
    ) -> bool:
        ...

DEFINITIONS_REGISTRY: dict[str, dict] = dict()

def register_definition(name):# Literal[tuple(CAS_POSET)]):
    def decorator(func: DefinitionProtocol) -> DefinitionProtocol:
        #assert key not in CLOSURE_ITERATOR_REGISTRY
        DEFINITIONS_REGISTRY[name] = {'function': func}
        return func
    return decorator


@register_definition('description')
def is_description(description: Iterable[T], closure_func: Callable[[Iterable[T]], Iterable[T]] = None) -> bool:
    return True

@register_definition('closure')
def is_closed(description: Iterable[T], closure_func: Callable[[Iterable[T]], Iterable[T]]) -> bool:
    description = set(description)
    return set(closure_func(description)) == description


@register_definition('quasi closure')
def is_quasi_closed(description: Iterable[T], closure_func: Callable[[Iterable[T]], Iterable[T]]) -> bool:
    description = set(description)
    closure_ = set(closure_func(description))
    subsets_to_test = (subset for subset in powerset(description) if subset < description)
    for subset in subsets_to_test:
        subclosure_ = set(closure_func(subset))
        if subclosure_ != closure_ and not subclosure_.issubset(description):
            return False
    return True


@register_definition('pseudo closure')
def is_pseudo_closed(description: Iterable[T], closure_func: Callable[[Iterable[T]], Iterable[T]]) -> bool:
    # From M.Wild (2017), Theoretical Computer Science 658, 2017:
    # Pseudoclosed set is the minimal properly quasiclosed set
    # where "properly quasiclosed" = "quasiclosed" and not "closed"
    description = set(description)
    if is_closed(description, closure_func):
        return False
    if not is_quasi_closed(description, closure_func):
        return False

    closure_ = set(closure_func(description))
    for m in description:
        if set(closure_func(description-{m})) != closure_: continue

        if is_quasi_closed(description-{m}, closure_func):
            return False
    return True


@register_definition('proper premise')
def is_proper_premise(description: Iterable[T], closure_func: Callable[[Iterable[T]], Iterable[T]]) -> bool:
    description = set(description)
    closure = set(closure_func(description))
    if closure == description:
        return False

    subclosure = set(description)
    for m in description:
        subclosure |= set(closure_func(description-{m}))
    if subclosure == closure:
        return False
    return True

@register_definition('minimal generator')
def is_minimal_generator(description: Iterable[T], closure_func: Callable[[Iterable[T]], Iterable[T]]) -> bool:
    description = set(description)
    closure_ = set(closure_func(description))
    for m in description:
        if set(closure_func(description-{m})) == closure_:
            return False
    return True

@register_definition('smallest generator')
def is_smallest_generator(description: Iterable[T], closure_func: Callable[[Iterable[T]], Iterable[T]]) -> bool:
    """Also known as Passkey and Minimum generator"""
    description = set(description)
    if not is_minimal_generator(description, closure_func):
        return False

    closure_ = set(closure_func(description))
    for passkey_cand in combinations(closure_, len(description)-1):
        if set(closure_func(passkey_cand)) == description:
            return False
    return True


@register_definition("concise generator")
def is_concise_generator(description: Iterable[T], closure_func: Callable[[Iterable[T]], Iterable[T]]) -> bool:
    def binclosure(descr: set[T]) -> set[T]:
        binclos = set(descr)
        for m in descr:
            binclos |= set(closure_func({m}))
        return binclos

    description = set(description)
    if not is_smallest_generator(description, closure_func):
        return False

    closure_ = set(closure_func(description))
    binclosure_ = set(binclosure(description))

    congen_candidates = (set(subset) for subset in combinations(closure_, len(description))
                         if closure_func(subset)==closure_)
    return all(len(binclosure(candidate)) <= len(binclosure_) for candidate in congen_candidates)
