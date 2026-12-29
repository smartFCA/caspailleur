from collections.abc import Iterator, Iterable, Callable
from functools import partial
from typing import Literal, Hashable, TypeVar, Any, Optional

from iterators import TimeoutIterator

from caspailleur.algorithms.cas_definitions import DEFINITIONS_REGISTRY
from caspailleur.classes.implicational_system import ImplicationalSystem, ImplicationalSystemBackend
from caspailleur.classes.closure_system import ClosureSystem
from caspailleur.registries import CASMINER_ALGORITHMS, Registry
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

    def __init__(
            self,
            data: DataFormat = None,
            cas: Literal[tuple(CAS_POSET)] = None,
            **constraints,
    ):
        self._parsed_data = self.parse_data(data)
        assert cas is None or cas in DEFINITIONS_REGISTRY
        self.cas = cas
        self.constraints = constraints

    def mine(
            self,
            algorithm: str,
            timebudget_seconds: int = None,
            cas: Literal[tuple(CAS_POSET)] = None,
            data: DataFormat = None,
            **constraints,
    ) -> Iterator[Iterable[T]]:
        cas = cas if cas is not None else self.cas
        assert cas is not None and cas in DEFINITIONS_REGISTRY

        constraints = self.constraints | constraints
        available_algos = self.algorithms(cas=cas, include_postfilter_algorithms=True, constraint_names=set(constraints))
        assert algorithm in available_algos

        algo_data = CASMINER_ALGORITHMS[algorithm.rstrip(self.PF_SUFFIX)]

        if data is not None:
            mining_kwargs, closure_func = self.parse_data(data, algorithm)
        else:
            mining_kwargs, closure_func = self._parsed_data
            mining_kwargs = {k: v for k, v in mining_kwargs.items() if k in algo_data['parameters']}

        for constraint in set(constraints) & algo_data['parameters']:
            mining_kwargs[constraint] = constraints.get(constraint)

        mine_func = algo_data['entry']
        output = self.timed_iterator(mine_func, mining_kwargs, timebudget_seconds)

        if algorithm.endswith(self.PF_SUFFIX):
            definition_check = partial(DEFINITIONS_REGISTRY[cas]['function'], closure_func=closure_func)
            output = ((description, metadata) for description, metadata in output if definition_check(description))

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
            include_postfilter_algorithms: bool = False,
            constraint_names: set[str] = None
    ) -> Registry:
        constraint_names = set(constraint_names) if constraint_names is not None else set(self.constraints)
        cas = cas if cas is not None else self.cas

        algos = {
            algname: algdata for algname, algdata in CASMINER_ALGORITHMS.items()
            if algdata['output'] == cas and constraint_names.issubset(algdata['parameters'])
        }
        if include_postfilter_algorithms:
            sub_cas = CAS_POSET.predecessors(cas, reflexive_output=True)
            postfilter_algos = {
                algname+self.PF_SUFFIX: algdata for algname, algdata in CASMINER_ALGORITHMS.items()
                if algdata['output'] in sub_cas and algname not in algos
            }
            algos |= postfilter_algos

        registry = Registry()
        for k, v in algos.items(): registry[k] = v
        return registry

    @staticmethod
    def parse_data(
            data: DataFormat, algorithm: CASMINER_ALGORITHMS.typehint = None
    ) -> tuple[dict[str, Iterable | Callable], Callable]:
        if algorithm is not None:
            params = CASMINER_ALGORITHMS[algorithm.rstrip('_func')]['parameters']
        else:
            params = set()
            for vals in CASMINER_ALGORITHMS.values():
                params |= vals['parameters']

        closys = data.closure_system() if not isinstance(data, ClosureSystem) else data
        closure_func = closys.closure

        mining_kwargs = {}
        for k in params:
            try: mining_kwargs[k] = data.__getattribute__(k.rstrip('_func'))
            except AttributeError: pass

            if k in mining_kwargs: continue

            try: mining_kwargs[k] = closys.__getattribute__(k.rstrip('_func'))
            except AttributeError: pass

        return mining_kwargs, closure_func
