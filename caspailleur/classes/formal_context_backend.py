from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator
from typing import Self, Literal

from caspailleur.registries import FORMAL_CONTEXT_BACKENDS

class FormalContextBackend(ABC):
    def __init__(self, n_objects, n_attributes, incidence: Iterator[tuple[int, int]]):
        incidence = set(incidence)
        assert max((g for g, m in incidence), default=-1) < n_objects
        assert max((m for g, m in incidence), default=-1) < n_attributes

        self.incidence = incidence

        if self.n_objects < n_objects:
            for _ in range(n_objects-self.n_objects): self.add_object()
        if self.n_attributes < n_attributes:
            for _ in range(n_attributes-self.n_attributes): self.add_attribute()

    @property
    @abstractmethod
    def n_objects(self) -> int:
        pass

    @property
    @abstractmethod
    def n_attributes(self) -> int:
        pass
    
    @property
    @abstractmethod
    def incidence(self) -> Iterator[tuple[int, int]]:
        pass
    
    @incidence.setter
    @abstractmethod
    def incidence(self, value: Iterator[tuple[int, int]]):
        pass

    def closure_system(self, domain: Literal['attributes', 'objects'] = 'attributes') -> 'ClosureSystem':
        from caspailleur.classes.closure_system import ClosureSystem
        return ClosureSystem.from_data(self, domain)

    @property
    def objects(self) -> set[int]:
        return set(range(self.n_objects))

    @property
    def attributes(self) -> set[int]:
        return set(range(self.n_attributes))

    @property
    def itemsets(self) -> list[set[int]]:
        return [self.intent([i]) for i in range(self.n_objects)]

    @property
    def named_itemsets(self) -> dict[int, set[int]]:
        return {i: self.intent([i]) for i in range(self.n_objects)}

    @property
    def miners(self) -> dict[str, 'CASetMiner']:
        from caspailleur.classes.miner import CASetMiner, CAS_POSET
        return {cas: CASetMiner(data=self, cas=cas) for cas in CAS_POSET}

    #####################################################
    # Basic mathematical operations on a Formal Context #
    #####################################################
    def extent(self, description: Iterable[int]) -> set[int]:
        raise NotImplementedError

    def intent(self, objects: Iterable[int]) -> set[int]:
        raise NotImplementedError

    def attribute_closure(self, attributes: Iterable[int]) -> set[int]:
        return self.intent(self.extent(attributes))

    def object_closure(self, objects: Iterable[int]) -> set[int]:
        return self.extent(self.intent(objects))

    def project(self, attributes: Iterable[int]) -> Self:
        attributes = list(attributes)

        projected_incidence = ((g, attributes.index(m)) for g, m in self.incidence if m in attributes)
        return self.__class__(self.n_objects, len(attributes), projected_incidence)

    def projection_chain(self, attributes_order: list[int] = None) -> Iterator[Self]:
        attributes_order = list(range(self.n_attributes)) if attributes_order is None else attributes_order
        projection_chain = (self.project(attributes_order[:i]) for i in range(len(attributes_order)))
        return projection_chain

    def support(self, description: Iterable[int]) -> int:
        return len(self.extent(description))

    #####################
    # Data manipulation #
    #####################
    def add_attribute(self, extent: set[int] = None):
        """Add new attribute to the context together with its `extent` (default extent is empty)"""
        raise NotImplementedError

    def remove_attribute(self, attribute: int):
        """Remove `attribute` from the context together with all its incidence relations"""
        assert attribute < self.n_attributes, f'Proposed attribute `{attribute}` does not exist'

        raise NotImplementedError

    def add_object(self, intent: set[int] = None):
        """Add new object_ to the context together with its `intent` (default intent is empty)"""
        raise NotImplementedError

    def remove_object(self, object_: int):
        """Remove `object_` from the context together with all its incidence relations"""
        assert object_ < self.n_objects, f'Proposed object `{object_}` does not exist'

        raise NotImplementedError


@FORMAL_CONTEXT_BACKENDS.register('Naive')
class NaiveContextBackend(FormalContextBackend):
    def __init__(self, n_objects: int, n_attributes: int, incidence: Iterator[tuple[int, int]]):
        self._n_objects, self._n_attributes, self._incidence = 0, 0, set()
        super().__init__(n_objects, n_attributes, incidence)

    @property
    def n_objects(self) -> int:
        return self._n_objects

    @property
    def n_attributes(self) -> int:
        return self._n_attributes

    @property
    def incidence(self) -> Iterator[tuple[int, int]]:
        return ((g, m) for g, m in self._incidence)

    @incidence.setter
    def incidence(self, value: Iterator[tuple[int, int]]):
        self._incidence = set(map(tuple, value))

    #####################################################
    # Basic mathematical operations on a Formal Context #
    #####################################################
    def extent(self, description: Iterable[int]) -> set[int]:
        return {g for g in range(self._n_objects) if all((g, m) in self._incidence for m in description)}

    def intent(self, objects: Iterable[int]) -> set[int]:
        return {m for m in range(self._n_attributes) if all((g, m) in self._incidence for g in objects)}

    #####################
    # Data manipulation #
    #####################
    def add_attribute(self, extent: set[int] = None):
        """Add new attribute to the context together with its `extent` (default extent is empty)"""
        extent = set() if extent is None else extent

        self._n_attributes += 1
        last_added = self._n_attributes - 1
        for g in extent:
            self._incidence.add((g, last_added))

    def remove_attribute(self, attribute: int):
        """Remove `attribute` from the context together with all its incidence relations"""
        assert attribute < self.n_attributes, f'Proposed attribute `{attribute}` does not exist'

        self._n_attributes -= 1
        self._incidence = {(g, m - int(m > attribute)) for g, m in self._incidence if m != attribute}

    def add_object(self, intent: set[int] = None):
        """Add new object_ to the context together with its `intent` (default intent is empty)"""
        intent = set() if intent is None else intent

        self._n_objects += 1
        last_added = self._n_objects - 1
        for m in intent:
            self._incidence.add((last_added, m))

    def remove_object(self, object_: int):
        """Remove `object_` from the context together with all its incidence relations"""
        assert object_ < self.n_objects, f'Proposed object `{object_}` does not exist'

        self._n_objects -= 1
        self._incidence = {(g - int(g > object_)) for g, m in self._incidence if g != object_}
