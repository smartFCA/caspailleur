import copy
from abc import ABC, abstractmethod
from collections.abc import Iterator
from functools import reduce
from typing import Self, Optional
from bitarray import bitarray
from bitarray.util import zeros as bazeros

from caspailleur.registries import POSET_BACKENDS

class PosetBackend(ABC):
    def __init__(self, leq_order: set[tuple[int, int]]) -> None:
        assert all(i <= j for i, j in leq_order)
        n_elements = max(max(pair) for pair in leq_order)+1 if leq_order else 0
        assert all((i, i) in leq_order for i in range(n_elements)) is not None

        self.leq_order = leq_order

    @property
    @abstractmethod
    def leq_order(self) -> set[tuple[int, int]]:
        raise NotImplementedError

    @leq_order.setter
    @abstractmethod
    def leq_order(self, value: set[tuple[int, int]]) -> None:
        raise NotImplementedError

    def clear(self) -> None:
        self.leq_order = set()

    def add_element(self, element: int) -> None:
        def increment(i):
            return i + 1 if i >= element else i
        self.leq_order = {(increment(i), increment(j)) for i, j in self.leq_order} | {(element, element)}


    def add(self, element: int, predecessors: set[int] = None, successors: set[int] = None) -> None:
        predecessors = predecessors if predecessors is not None else set()
        successors = successors if successors is not None else set()

        assert all(p <= element for p in predecessors)
        assert all(element <= s for s in successors)

        new_leq_order = self.leq_order
        new_leq_order |= {(p, element) for p in predecessors}
        new_leq_order |= {(element, s) for s in successors}
        self.leq_order = new_leq_order

    def remove(self, element: int) -> None:
        def decrement(i):
            return i - 1 if i >= element else i

        self.leq_order = {(decrement(i), decrement(j)) for i, j in self.leq_order if i != element and j != element}

    @property
    def n_elements(self) -> int:
        return max(max(pair) for pair in self.leq_order) + 1 if self.leq_order else 0

    @property
    def elements(self) -> set[int]:
        return set(range(self.n_elements))

    def is_leq(self, element: int, other: int) -> bool:
        return (element, other) in self.leq_order

    def predecessors(self, element: int, reflexive_output: bool = True) -> set[int]:
        return {i for i in range(element+int(reflexive_output)) if self.is_leq(i, element)}

    def successors(self, element: int, reflexive_output: bool = True) -> set[int]:
        return {i for i in range(element+1-int(reflexive_output), self.n_elements) if self.is_leq(element, i)}

    def __copy__(self):
        return type(self)(self.leq_order)

    def copy(self) -> Self:
        return self.__copy__()

    def __sub__(self, other: Self) -> Self:
        return type(self)(self.leq_order - other.leq_order)

    def direct_predecessors(self, element: int) -> set[int]:
        predecessors_to_process = self.predecessors(element, reflexive_output=False)
        directs = set()
        while predecessors_to_process:
            closest_pred = max(predecessors_to_process)
            directs.add(closest_pred)
            predecessors_to_process.remove(closest_pred)
            predecessors_to_process -= self.predecessors(closest_pred)
        return directs

    def direct_successors(self, element: int) -> set[int]:
        successors_to_process = self.successors(element, reflexive_output=False)
        directs = set()
        while successors_to_process:
            closest_succ = min(successors_to_process)
            directs.add(closest_succ)
            successors_to_process.remove(closest_succ)
            successors_to_process -= self.successors(closest_succ)
        return directs

    def greatest_common_predecessor(self, *elements: int) -> Optional[int]:
        common_predecessors = reduce(set.intersection, (self.predecessors(el) for el in elements), self.elements)
        if not common_predecessors:
            return None
        gcp = max(common_predecessors)
        if common_predecessors == self.predecessors(gcp):
            return gcp
        return None

    def smallest_common_successor(self, *elements: int) -> Optional[int]:
        common_successors = reduce(set.intersection, (self.successors(el) for el in elements), self.elements)
        if not common_successors:
            return None
        scs = min(common_successors)
        if common_successors == self.successors(scs):
            return scs
        return None

    def min(self, *elements: int) -> Optional[int]:
        elements = self.elements if not elements else set(elements)
        min_cand = min(elements)
        if elements <= self.successors(min_cand):
            return min_cand
        return None

    def max(self, *elements: int) -> Optional[int]:
        elements = self.elements if not elements else set(elements)
        max_cand = max(elements)
        if elements <= self.predecessors(max_cand):
            return max_cand
        return None

    def __len__(self) -> int:
        return self.n_elements

    @property
    def direct_predecessors_pairs(self) -> Iterator[tuple[int, int]]:
        return ((i, j) for i in range(self.n_elements) for j in self.direct_predecessors(i))

    @property
    def direct_successors_pairs(self) -> Iterator[tuple[int, int]]:
        return ((i, j) for i in range(self.n_elements) for j in self.direct_successors(i))

    @property
    def predecessors_pairs(self) -> Iterator[tuple[int, int]]:
        return ((i, j) for i in range(self.n_elements) for j in self.predecessors(i))

    @property
    def successors_pairs(self) -> Iterator[tuple[int, int]]:
        return ((i, j) for i in range(self.n_elements) for j in self.successors(i))

    def __iter__(self) -> Iterator[int]:
        return iter(range(self.n_elements))

    def __contains__(self, item: int | tuple[int, int]) -> bool:
        if isinstance(item, tuple) and len(item) == 2 and 0 <= item[0] < self.n_elements and 0 <= item[1] < self.n_elements:
            return self.is_leq(item[0], item[1])
        return 0 <= item < self.n_elements


@POSET_BACKENDS.register('Naive')
class NaivePosetBackend(PosetBackend):
    def __init__(self, leq_order: set[tuple[int, int]]) -> None:
        self._leq_order = leq_order
        super().__init__(leq_order)

    @property
    def leq_order(self) -> set[tuple[int, int]]:
        return self._leq_order

    @leq_order.setter
    def leq_order(self, value: set[tuple[int, int]]) -> None:
        self._leq_order = set(map(tuple, value))


@POSET_BACKENDS.register('BitLeq')
class BitLeqPosetBackend(PosetBackend):
    def __init__(self, leq_order: set[tuple[int, int]]) -> None:
        super().__init__(leq_order)

    @property
    def leq_order(self) -> set[tuple[int, int]]:
        return {(i, j) for j, downset in enumerate(self._downsets) for i in downset.search(True)}

    @leq_order.setter
    def leq_order(self, value: set[tuple[int, int]]) -> None:
        n_elements = max(max(pair) for pair in value) + 1 if value else 0
        downsets = [bazeros(n_elements) for _ in range(n_elements)]
        for i, j in value:
            downsets[j][i] = True

        self._downsets: list[bitarray] = downsets

    def add_element(self, element: int) -> None:
        self._downsets.insert(element, bazeros(self.n_elements))
        for downset in self._downsets:
            downset.insert(element, False)
        self._downsets[element][element] = True

    def add(self, element: int, predecessors: set[int] = None, successors: set[int] = None) -> None:
        predecessors = predecessors if predecessors is not None else set()
        successors = successors if successors is not None else set()

        assert all(p <= element for p in predecessors)
        assert all(element <= s for s in successors)

        for p in predecessors:
            self._downsets[element] |= self._downsets[p]
        for s in successors:
            self._downsets[s] |= self._downsets[element]

    def remove(self, element: int) -> None:
        self._downsets.pop(element)
        for downset in self._downsets:
            downset.pop(element)

    @property
    def n_elements(self) -> int:
        return len(self._downsets)

    @property
    def elements(self) -> set[int]:
        return set(range(self.n_elements))

    def is_leq(self, element: int, other: int) -> bool:
        return self._downsets[other][element] == True

    def predecessors(self, element: int, reflexive_output: bool = True) -> set[int]:
        return set(self._downsets[element].search(True, 0, element+int(reflexive_output)))

    def successors(self, element: int, reflexive_output: bool = True) -> set[int]:
        return set(i for i in range(element+1-int(reflexive_output), self.n_elements) if self._downsets[i][element])

    def __copy__(self):
        cpy = type(self)(set())
        cpy._downsets = copy.deepcopy(self._downsets)
        return cpy

    def direct_predecessors(self, element: int) -> set[int]:
        predecessors_to_process = bitarray(self._downsets[element])
        predecessors_to_process[element] = False
        directs = set()

        closest_pred = element
        while predecessors_to_process.any():
            closest_pred = predecessors_to_process.find(True, 0, closest_pred, right=True)
            directs.add(closest_pred)
            predecessors_to_process &= ~self._downsets[closest_pred]
        return directs

    def greatest_common_predecessor(self, *elements: int) -> Optional[int]:
        common_predecessors = ~bazeros(self.n_elements)
        for element in elements:
            common_predecessors &= self._downsets[element]
        if not common_predecessors.any():
            return None

        gcp = common_predecessors.find(True, right=True)
        if common_predecessors == self._downsets[gcp]:
            return gcp
        return None
