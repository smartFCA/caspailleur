from collections.abc import Iterator, Iterable, Callable
from functools import partial
from typing import Literal, Hashable, TypeVar, Any, Optional

from iterators import TimeoutIterator

from caspailleur.algorithms.cas_definitions import DEFINITIONS_REGISTRY
from caspailleur.classes.implicational_system import ImplicationalSystem, ImplicationalSystemBackend
from caspailleur.classes.closure_system import ClosureSystem
from caspailleur.algorithms.mine_descriptions import MINER_ALGO_REGISTRY
from caspailleur.classes.poset import Poset
from caspailleur.classes.formal_context import FormalContext, FormalContextBackend
from caspailleur.classes.concept_lattice import ConceptLattice

CAS_POSET: Poset = ImplicationalSystem({
    tuple(): ['description'],
    ('smallest generator',): ['minimal generator'],
    ('concise generator',): ['smallest generator'],
    ('proper premise',) : ['minimal generator'],
    ('pseudo closure',): ['quasi closure'],
    ('closure',): ['quasi closure']
}).base_poset

T = TypeVar('T', bound=Hashable)
DataFormat = FormalContext | FormalContextBackend | ConceptLattice | ImplicationalSystem | ImplicationalSystemBackend | ClosureSystem


class CASetMiner:
    PF_SUFFIX = '_POSTFILTER'

    def __init__(self, data: DataFormat = None, cas: Literal[tuple(CAS_POSET)] = None):
        self.closys, self.back_front_mapping = self.parse_data(data) if data is not None else (None, None)
        assert cas is None or cas in DEFINITIONS_REGISTRY
        self.cas = cas

    def mine(
            self,
            algorithm: str,
            timebudget_seconds: int = None,
            cas: Literal[tuple(CAS_POSET)] = None,
            data: DataFormat = None,
    ) -> Iterator[Iterable[T]]:
        cas = cas if cas is not None else self.cas
        assert cas is not None and cas in DEFINITIONS_REGISTRY

        available_algos = self.algorithms(cas=cas, include_postfilter_algorithms=True)
        assert algorithm in available_algos

        closys, back_front_mapping = self.parse_data(data) if data is not None else (self.closys, self.back_front_mapping)
        algo_entry = MINER_ALGO_REGISTRY[algorithm.rstrip(self.PF_SUFFIX)]

        mine_func = algo_entry['function']

        mining_kwargs = {}
        for k in algo_entry['parameters']:
            try: mining_kwargs[k] = closys.__getattribute__(k.rstrip('_func'))
            except AttributeError: pass
        output = self.timed_iterator(mine_func, mining_kwargs, timebudget_seconds)

        if algorithm.endswith(self.PF_SUFFIX):
            definition_check = partial(DEFINITIONS_REGISTRY[cas]['function'], closure_func=closys.closure_func)
            output = filter(definition_check, output)

        if back_front_mapping is not None:
            output = map(back_front_mapping, output)

        return output

    def timed_iterator(self, mining_func: Callable, mining_kwargs: dict, timebudget_seconds: int = None):
        if timebudget_seconds is None:
            return mining_func(**mining_kwargs)

        def timed_miner():
            sentinel = object()
            for D in TimeoutIterator(mining_func(**mining_kwargs), timebudget_seconds):
                if D == sentinel:
                    raise TimeoutError()
                yield D
        return timed_miner()

    def algorithms(
            self,
            cas: Literal[tuple(CAS_POSET)] = None,
            include_postfilter_algorithms: bool = False
    ) -> dict[str, dict]:
        cas = cas if cas is not None else self.cas
        algos = {
            algname: algdata for algname, algdata in MINER_ALGO_REGISTRY.items()
            if algdata['output'] == cas
        }
        if include_postfilter_algorithms:
            sub_cas = CAS_POSET.predecessors(cas, reflexive_output=False)
            algos |= {
                algname+self.PF_SUFFIX: algdata for algname, algdata in MINER_ALGO_REGISTRY.items()
                if algdata['output'] in sub_cas
            }
        return algos

    @staticmethod
    def parse_data(data: DataFormat) -> tuple[ClosureSystem, Optional[Callable[[Any], Any]]]:
        if isinstance(data, ClosureSystem):
            return data, None

        if isinstance(data, (FormalContext, ImplicationalSystem)):
            return data.backend.closure_system(), data._idxs2attrs

        if isinstance(data, ConceptLattice):
            return data.closure_system(), None

        if isinstance(data, (FormalContextBackend, ImplicationalSystemBackend)):
            return data.closure_system(), None

        raise ValueError('Invalid data type')
