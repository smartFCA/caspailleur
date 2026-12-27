"""A collection of algorithms for mining (and/or enumerating) all descriptions (i.e. subsets of attributes)"""
from collections import deque
from collections.abc import Hashable, Iterable, Iterator
from typing import TypeVar, Protocol, Literal
from caspailleur.registries import MINER_ALGO_REGISTRY, register_miner_algorithm
#from caspailleur import CAS_POSET

T = TypeVar('T', bound=Hashable)

@register_miner_algorithm(
    name='depth_traversal',
    output='description',
    direction='descending',
    traversal_type='depth'
)
def depth_traversal(ground_set: Iterable[T]) -> Iterator[tuple[frozenset[T], dict]]:
    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[T,...],int]] = deque([(tuple(),-1)])
    while stack:
        description, last_added = stack.pop()
        yield frozenset(description), dict()
        next_indices = reversed(range(last_added+1, n_elements))
        stack.extend([(description+(ground_set[i],), i) for i in next_indices])

@register_miner_algorithm(
    name='width_traversal',
    output='description',
    direction='descending',
    traversal_type='width'
)
def width_traversal(ground_set: Iterable[T]) -> Iterator[tuple[frozenset[T], dict]]:
    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    queue: deque[tuple[tuple[T,...], int]] = deque([(tuple(), -1)])
    while queue:
        description, last_added = queue.popleft()
        yield frozenset(description), dict()
        next_indices = range(last_added+1, n_elements)
        queue.extend([ (description+(ground_set[i],), i) for i in next_indices])


@register_miner_algorithm(
    name='lectic_traversal',
    output='description',
    direction='descending',
    traversal_type='lectic'
)
def lectic_traversal(ground_set: Iterable[T]) -> Iterator[tuple[frozenset[T], dict]]:
    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[T,...], int]] = deque([(tuple(), -1)])
    while stack:
        description, last_added = stack.pop()
        yield frozenset(description), dict()
        next_indices = range(last_added+1, n_elements)
        stack.extend([ (description+(ground_set[i],), i) for i in next_indices])


@register_miner_algorithm(
    name='reverse_lectic_traversal',
    output='description',
    direction='descending',
    traversal_type='reverse_lectic'
)
def reverse_lectic_traversal(ground_set: Iterable[T]) -> Iterator[tuple[frozenset[T], dict]]:
    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[T,...], int]] = deque([(tuple(), n_elements)])
    while stack:
        description, last_added = stack.pop()
        yield frozenset(description), dict()
        next_indices = reversed(range(last_added))
        stack.extend([ (description+(ground_set[i],), i) for i in next_indices])
