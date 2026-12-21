"""A collection of algorithms for mining (and/or enumerating) all descriptions (i.e. subsets of attributes)"""
from collections import deque
from collections.abc import Hashable, Iterable, Iterator
from typing import TypeVar, Protocol, Literal

from caspailleur import CAS_POSET

T = TypeVar('T', bound=Hashable)
class MinerAlgoProtocol(Protocol):
    def __call__(
            self, elements: Iterable[T],
            #closure_func: Callable[[Iterable[T]], set[T]],
            /,
            # antimonotone_constraint_func: Callable[[Iterable[T]], bool] = None,
            **kwargs
    ) -> Iterator[tuple[T,...]]:
        ...

MINER_ALGO_REGISTRY: dict[str, dict] = dict()

def register_miner_algorithm(
        name: str, output: Literal[tuple(CAS_POSET)],
        direction: Literal['ascending', 'descending'] = None,
        traversal_type: Literal['depth', 'width', 'lectic', 'reverse_lectic'] = None,
):
    def decorator(func):
        #assert key not in CLOSURE_ITERATOR_REGISTRY
        MINER_ALGO_REGISTRY[name] = {'function': func, 'output': output}
        for k, v in [('direction', direction), ('traversal_type', traversal_type)]:
            MINER_ALGO_REGISTRY[name][k] = v if v is not None else '<UNSPECIFIED>'
        MINER_ALGO_REGISTRY[name]['convex_traversal'] = traversal_type in {'width', 'lectic', 'reverse_lectic'}
        return func

    return decorator

@register_miner_algorithm(
    name='depth_traversal',
    output='descriptions',
    direction='descending',
    traversal_type='depth'
)
def depth_traversal(ground_set: Iterable[T]) -> Iterator[tuple[T,...]]:
    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[T,...],int]] = deque([(tuple(),-1)])
    while stack:
        description, last_added = stack.pop()
        yield description
        next_indices = reversed(range(last_added+1, n_elements))
        stack.extend([(description+(ground_set[i],), i) for i in next_indices])

@register_miner_algorithm(
    name='width_traversal',
    output='descriptions',
    direction='descending',
    traversal_type='width'
)
def width_traversal(ground_set: Iterable[T]) -> Iterator[tuple[T,...]]:
    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    queue: deque[tuple[tuple[T,...], int]] = deque([(tuple(), -1)])
    while queue:
        description, last_added = queue.popleft()
        yield description
        next_indices = range(last_added+1, n_elements)
        queue.extend([ (description+(ground_set[i],), i) for i in next_indices])


@register_miner_algorithm(
    name='lectic_traversal',
    output='descriptions',
    direction='descending',
    traversal_type='lectic'
)
def lectic_traversal(ground_set: Iterable[T]) -> Iterator[tuple[T,...]]:
    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[T,...], int]] = deque([(tuple(), -1)])
    while stack:
        description, last_added = stack.pop()
        yield description
        next_indices = range(last_added+1, n_elements)
        stack.extend([ (description+(ground_set[i],), i) for i in next_indices])


@register_miner_algorithm(
    name='reverse_lectic_traversal',
    output='descriptions',
    direction='descending',
    traversal_type='reverse_lectic'
)
def reverse_lectic_traversal(ground_set: Iterable[T]) -> Iterator[tuple[T,...]]:
    ground_set: list[T] = list(ground_set)
    n_elements: int = len(ground_set)
    stack: deque[tuple[tuple[T,...], int]] = deque([(tuple(), n_elements)])
    while stack:
        description, last_added = stack.pop()
        yield description
        next_indices = reversed(range(last_added))
        stack.extend([ (description+(ground_set[i],), i) for i in next_indices])
