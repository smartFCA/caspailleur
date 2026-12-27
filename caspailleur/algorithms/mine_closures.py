from collections import deque
from collections.abc import Iterable, Callable, Hashable
from typing import TypeVar

from caspailleur.registries import MINER_ALGO_REGISTRY, register_miner_algorithm

T = TypeVar('T', bound=Hashable)

@register_miner_algorithm(
    name='CloseByOne',
    output='closure',
    direction='descending',
    traversal_type='depth',
)
def CbO(
        ground_set: Iterable[T],
        closure_func: Callable[[Iterable[T]], set[T]],
        canonicity_test_func: Callable[[tuple[T, ...]], bool] = None
) -> Iterable[set[T]]:
    # Preparation stage
    ground_list = list(ground_set)
    attr_indices = {m: idx for idx, m in enumerate(ground_list)}
    ground_len = len(ground_list)

    if canonicity_test_func is None:
        def canonicity_test_func(description: tuple[T,...]) -> bool:
            if not description: return True
            closure = closure_func(description)
            diff = set(closure)-set(description)
            return all(attr_indices[m] > attr_indices[description[-1]] for m in diff)

    # Main loop
    stack = deque([(tuple(), -1)])
    while stack:
        description, last_added = stack.pop()
        if not canonicity_test_func(description): continue
        closure = closure_func(description)
        yield closure

        nexts = ((i, ground_list[i]) for i in reversed(range(last_added+1, ground_len))
                 if ground_list[i] not in closure)
        closure = tuple(closure)
        stack.extend([(closure+(m,), i) for i, m in nexts])
