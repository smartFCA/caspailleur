from collections.abc import Hashable, Callable, Iterator
from typing import TypeVar, Generic, Self, Literal

from tqdm.auto import tqdm

from caspailleur.classes.poset import Poset
from caspailleur.algorithms.base_functions import powerset


T = TypeVar('T', bound=Hashable)


class ClosureSystem(Generic[T]):
    def __init__(self, ground_set: set[T], closure_func: Callable[[set[T]], set[T]]):
        self._ground_set = ground_set
        self._closure_func = closure_func

    @property
    def ground_set(self) -> set[T]:
        return self._ground_set

    @property
    def closure_func(self) -> Callable[[set[T]], set[T]]:
        return self._closure_func

    def closure(self, subset: set[T]) -> set[T]:
        assert all(element in self.ground_set for element in subset)
        return self._closure_func(subset)

    def binclosure(self, subset: set[T]) -> set[T]:
        binclosure = set()
        for element in subset:
            binclosure |= self.closure({element})
        return binclosure

    def __contains__(self, item: set[T]) -> bool:
        return self.closure(item) == item

    def __eq__(self, other: 'ClosureSystem[T]') -> bool:
        if self.ground_set != other.ground_set:
            return False

        return self.ground_set == other.ground_set and self.lattice() == other.lattice()

    @classmethod
    def from_data(cls, data, domain: Literal['objects', 'attributes'] = 'attributes') -> Self:
        from caspailleur.classes.formal_context import FormalContext
        from caspailleur.classes.concept_lattice import ConceptLattice

        if isinstance(data, (FormalContext, ConceptLattice)) :
            if domain == 'objects':
                return cls(data.objects, data.object_closure)
            if domain == 'attributes':
                return  cls(data.attributes, data.attribute_closure)

        from caspailleur.classes.formal_context_backend import FormalContextBackend

        if isinstance(data, FormalContextBackend):
            if domain == 'objects':
                return cls(set(range(data.n_objects)), data.object_closure)
            if domain == 'attributes':
                return cls(set(range(data.n_attributes)), data.attribute_closure)

        from caspailleur.classes.implicational_system import ImplicationalSystem
        if isinstance(data, ImplicationalSystem):
            return cls(data.base_set, data.saturate)
        from caspailleur.classes.implicational_backends import ImplicationalSystemBackend
        if isinstance(data, ImplicationalSystemBackend):
            return cls(set(range(data.base_set_len)), data.saturate)

        raise ValueError('Invalid data type')

    ################################################
    # Access all closed sets of the closure system #
    ################################################
    def closure_iterator(self, use_tqdm: bool = False) -> Iterator[set[T]]:
        found_closures = set()
        for subset in tqdm(powerset(self.ground_set), disable=not use_tqdm, desc='Compute closures (bruteforce)',):
            closure = self.closure(subset)
            if frozenset(closure) in found_closures:
                continue
            found_closures.add(frozenset(closure))
            yield closure

    def closures(self, use_tqdm=False) -> set[frozenset[T]]:
        return set(map(frozenset, self.closure_iterator(use_tqdm=use_tqdm)))

    def lattice(self, use_tqdm=False):# -> Poset[frozenset[T]]:
        return Poset.from_subsets(self.closures(use_tqdm=use_tqdm), use_tqdm=use_tqdm)


    ###################################
    # All sorts of minimal generators #
    ###################################
    def minimal_generators(self, closed_set: set[T]) -> Iterator[set[T]]:
        generators = (subset for subset in powerset(closed_set) if self.closure(subset) == closed_set)
        found_mingens = []
        for gen in generators:
            if any(found_mingen <= gen for found_mingen in found_mingens):
                continue
            found_mingens.append(gen)
            yield gen

    def shortest_generators(self, closed_set: set[T]) -> Iterator[set[T]]:
        mingens = list(self.minimal_generators(closed_set))
        minsize = min(map(len, mingens))
        return (mingen for mingen in mingens if len(mingen) == minsize)

    def concise_generators(self, closed_set: set[T]) -> Iterator[set[T]]:
        shortgens = list(self.shortest_generators(closed_set))
        binclosures = {frozenset(gen): self.binclosure(gen) for gen in shortgens}
        max_binclosure_size = max(map(len, binclosures.values()))
        return (set(gen) for gen, binclosure in binclosures.items() if len(binclosure) == max_binclosure_size)

    ##################
    # Dunder methods #
    ##################
    def __iter__(self) -> Iterator[set[T]]:
        return self.closure_iterator()

    def __call__(self, subset: set[T]) -> set[T]:
        return self.closure(subset)

    ##################
    # Mining methods #
    ##################
    @property
    def miners(self) -> dict[str, 'CASetMiner']:
        from caspailleur.classes.miner import CASetMiner, CAS_POSET
        return {cas: CASetMiner(data=self, cas=cas) for cas in CAS_POSET}
