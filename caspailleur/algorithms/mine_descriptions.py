"""A collection of algorithms for mining (and/or enumerating) all descriptions (i.e. subsets of attributes)"""
from collections import deque
from collections.abc import Hashable, Iterable, Iterator
from typing import TypeVar

TElement = TypeVar('TElement', bound=Hashable)

def depth_traversal(ground_set: Iterable[TElement]) -> Iterator[tuple[TElement,...]]:
    ground_set: list[TElement] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[TElement,...],int]] = deque([(tuple(),-1)])
    while stack:
        description, last_added = stack.pop()
        yield description
        next_indices = reversed(range(last_added+1, n_elements))
        stack.extend([(description+(ground_set[i],), i) for i in next_indices])


def width_traversal(ground_set: Iterable[TElement]) -> Iterator[tuple[TElement,...]]:
    ground_set: list[TElement] = list(ground_set)
    n_elements: int = len(ground_set)
    queue: deque[tuple[tuple[TElement,...], int]] = deque([(tuple(), -1)])
    while queue:
        description, last_added = queue.popleft()
        yield description
        next_indices = range(last_added+1, n_elements)
        queue.extend([ (description+(ground_set[i],), i) for i in next_indices])


def lectic_traversal(ground_set: Iterable[TElement]) -> Iterator[tuple[TElement,...]]:
    ground_set: list[TElement] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[TElement,...], int]] = deque([(tuple(), -1)])
    while stack:
        description, last_added = stack.pop()
        yield description
        next_indices = range(last_added+1, n_elements)
        stack.extend([ (description+(ground_set[i],), i) for i in next_indices])


def reverse_lectic_traversal(ground_set: Iterable[TElement]) -> Iterator[tuple[TElement,...]]:
    ground_set: list[TElement] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[TElement,...], int]] = deque([(tuple(), n_elements)])
    while stack:
        description, last_added = stack.pop()
        yield description
        next_indices = reversed(range(last_added))
        stack.extend([ (description+(ground_set[i],), i) for i in next_indices])
