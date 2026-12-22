from collections.abc import Iterator, Iterable
from functools import partial
from typing import Literal, Hashable, TypeVar

from caspailleur.algorithms.cas_definitions import DEFINITIONS_REGISTRY
from caspailleur.classes.implicational_system import ImplicationalSystem
from caspailleur.classes.closure_system import ClosureSystem
from caspailleur.algorithms.mine_descriptions import MINER_ALGO_REGISTRY
from caspailleur.classes.poset import Poset


CAS_POSET: Poset = ImplicationalSystem({
    tuple(): ['description'],
    ('smallest generator',): ['minimal generator'],
    ('concise generator',): ['smallest generator'],
    ('proper premise',) : ['minimal generator'],
    ('pseudo closure',): ['quasi closure'],
    ('closure',): ['quasi closure']
}).base_poset

T = TypeVar('T', bound=Hashable)


class Miner:
    PF_SUFFIX = '_POSTFILTER'

    def __init__(self, cas: Literal[tuple(CAS_POSET)]):
        assert cas in DEFINITIONS_REGISTRY
        self.cas = cas

    def mine(
            self,
            data: ClosureSystem[T],
            algorithm: str,
            cas: Literal[tuple(CAS_POSET)] = None,
    ) -> Iterator[Iterable[T]]:
        cas = cas if cas is not None else self.cas
        available_algos = self.algorithms(cas=cas, include_postfilter_algorithms=True)
        assert algorithm in available_algos

        closys: ClosureSystem = data

        mine_func = MINER_ALGO_REGISTRY[algorithm.rstrip(self.PF_SUFFIX)]['function']
        output = mine_func(closys.ground_set)
        if algorithm.endswith(self.PF_SUFFIX):
            definition_check = partial(DEFINITIONS_REGISTRY[cas]['function'], closure_func=closys.closure_func)
            output = (descr for descr in output if definition_check(descr))
        return output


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
