from collections.abc import Hashable, Callable, Iterable, Iterator
from typing import TypeVar, Protocol, Literal

from caspailleur.algorithms.implication_bases import CLOSURE_ITERATOR_REGISTRY, register_closure_iterator
from caspailleur.classes.implicational_backends import IMPLICATIONAL_BACKEND_REGISTRY, register_implicational_backend
from caspailleur.algorithms.layouts import LINE_LAYOUT_REGISTRY, register_line_layout
from caspailleur.classes.poset_measures import POSET_MEASURE_REGISTRY, register_poset_measure
from caspailleur.classes.poset_backends import POSET_BACKEND_REGISTRY, register_poset_backend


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
        name: str, output,#: Literal[tuple(CAS_POSET)],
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