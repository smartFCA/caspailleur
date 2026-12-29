"""A collection of algorithms for mining (and/or enumerating) all descriptions (i.e. subsets of attributes)"""
from collections import deque
from collections.abc import Iterable, Iterator, Callable
from caspailleur.registries import CASMINER_ALGORITHMS, T


@CASMINER_ALGORITHMS.register(
    entry_name='depth_traversal',
    output='description',
    direction='descending',
    traversal_type='depth'
)
def depth_traversal(
        ground_set: Iterable[T],
        support_func: Callable[[Iterable[T]], int] = None, min_support: int = None
) -> Iterator[tuple[frozenset[T], dict]]:
    test_support = support_func is not None and min_support is not None

    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[T,...],int]] = deque([(tuple(),-1)])
    while stack:
        description, last_added = stack.pop()
        extra_data = dict()
        if test_support:
            extra_data['support'] = support_func(description)
            if extra_data['support'] < min_support:
                continue

        yield frozenset(description), extra_data
        next_indices = reversed(range(last_added+1, n_elements))
        stack.extend([(description+(ground_set[i],), i) for i in next_indices])


@CASMINER_ALGORITHMS.register(
    entry_name='width_traversal',
    output='description',
    direction='descending',
    traversal_type='width'
)
def width_traversal(
        ground_set: Iterable[T],
        support_func: Callable[[Iterable[T]], int] = None, min_support: int = None
) -> Iterator[tuple[frozenset[T], dict]]:
    test_support = support_func is not None and min_support is not None

    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    queue: deque[tuple[tuple[T,...], int]] = deque([(tuple(), -1)])
    while queue:
        description, last_added = queue.popleft()
        extra_data = dict()
        if test_support:
            extra_data['support'] = support_func(description)
            if extra_data['support'] < min_support:
                continue

        yield frozenset(description), extra_data
        next_indices = range(last_added+1, n_elements)
        queue.extend([ (description+(ground_set[i],), i) for i in next_indices])


@CASMINER_ALGORITHMS.register(
    entry_name='lectic_traversal',
    output='description',
    direction='descending',
    traversal_type='lectic'
)
def lectic_traversal(
        ground_set: Iterable[T],
        support_func: Callable[[Iterable[T]], int] = None, min_support: int = None
) -> Iterator[tuple[frozenset[T], dict]]:
    test_support = support_func is not None and min_support is not None

    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[T,...], int]] = deque([(tuple(), -1)])
    while stack:
        description, last_added = stack.pop()
        extra_data = dict()
        if test_support:
            extra_data['support'] = support_func(description)
            if extra_data['support'] < min_support:
                continue

        yield frozenset(description), extra_data
        next_indices = range(last_added+1, n_elements)
        stack.extend([ (description+(ground_set[i],), i) for i in next_indices])


@CASMINER_ALGORITHMS.register(
    entry_name='reverse_lectic_traversal',
    output='description',
    direction='descending',
    traversal_type='reverse_lectic'
)
def reverse_lectic_traversal(
        ground_set: Iterable[T],
        support_func: Callable[[Iterable[T]], int] = None, min_support: int = None
) -> Iterator[tuple[frozenset[T], dict]]:
    test_support = support_func is not None and min_support is not None

    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[T,...], int]] = deque([(tuple(), n_elements)])
    while stack:
        description, last_added = stack.pop()
        extra_data = dict()
        if test_support:
            extra_data['support'] = support_func(description)
            if extra_data['support'] < min_support:
                continue

        yield frozenset(description), extra_data
        next_indices = reversed(range(last_added))
        stack.extend([ (description+(ground_set[i],), i) for i in next_indices])
