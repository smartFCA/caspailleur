import inspect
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
        entry_data = {'function': func, 'output': output}
        for k, v in [('direction', direction), ('traversal_type', traversal_type)]:
            entry_data[k] = v if v is not None else '<UNSPECIFIED>'
        entry_data['convex_traversal'] = traversal_type in {'width', 'lectic', 'reverse_lectic'}

        signature = inspect.signature(func)
        entry_data['parameters'] = set(signature.parameters)
        entry_data['return_annotation'] = str(signature.return_annotation)

        if name in MINER_ALGO_REGISTRY:
            new_entry = entry_data.copy()
            new_entry['function'] = inspect.getsource(entry_data['function'])
            old_entry = MINER_ALGO_REGISTRY[name]
            old_entry['function'] = inspect.getsource(old_entry['function'])
            diff = {k for k in set(new_entry)|set(old_entry) if new_entry.get(k)!=old_entry.get(k)}
            new_diff, old_diff = {k: new_entry[k] for k in diff}, {k: old_entry[k] for k in diff}
            assert not diff, f"Existing algo entry mentions {old_diff} that contradicts the new entry data: {new_diff}"
        MINER_ALGO_REGISTRY[name] = entry_data
        return func

    return decorator