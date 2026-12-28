from collections.abc import Iterator, Callable
from dataclasses import dataclass
from functools import reduce
from typing import TypeVar, Hashable, Self, TextIO, Union, Iterable, Literal, overload

import pandas as pd
from bitarray import bitarray

from caspailleur import io
from caspailleur.algorithms.base_functions import powerset
from caspailleur.registries import CLOSURE_ITERATOR_REGISTRY, FORMAL_CONTEXT_BACKENDS
from caspailleur.classes.formal_context_backend import FormalContextBackend
from caspailleur import fca_repo

TObject = TypeVar("TObject", bound=Hashable)
TAttribute = TypeVar("TAttribute", bound=Hashable)


@dataclass
class FormalContext:
    def __init__(
            self,
            objects: set[TObject] = None,
            attributes: set[TAttribute] = None,
            incidence: set[tuple[TObject, TAttribute]] = None,
            backend: Union[type(FormalContextBackend), FORMAL_CONTEXT_BACKENDS.typehint] = 'Naive'
    ):
        self.backend: FormalContextBackend = backend

        self._objects, self._attributes, self._incidence = [], [], set()
        self._object_index_map, self._attribute_index_map = {}, {}
        if objects is not None:
            for g in objects: self.add_object(g)
        if attributes is not None:
            for m in attributes: self.add_attribute(m)

        self.incidence = incidence

    @property
    def objects(self) -> set[TObject]:
        return set(self._objects)

    @property
    def attributes(self) -> set[TAttribute]:
        return set(self._attributes)

    @property
    def incidence(self) -> set[tuple[TObject, TAttribute]]:
        return {(self._objects[g_i], self._attributes[m_i]) for g_i, m_i in self.backend.incidence}

    @incidence.setter
    def incidence(self, value):
        value = set() if value is None else set(map(tuple, value))
        incidence_objects = {g for g, m in value}
        assert incidence_objects <= self.objects
        incidence_attributes = {m for g, m in value}
        assert incidence_attributes <= self.attributes

        self.backend.incidence = {(self._object_index_map[g], self._attribute_index_map[m]) for g, m in value}

    @property
    def itemsets(self) -> list[set[TAttribute]]:
        return [self._idxs2attrs(itemset) for itemset in self.backend.itemsets]

    @property
    def named_itemsets(self) -> dict[TObject, set[TAttribute]]:
        return {self._objects[g_idx]: self._idxs2attrs(itemset_idxs)
                for g_idx, itemset_idxs in self.backend.named_itemsets.items()}

    @property
    def backend(self) -> FormalContextBackend:
        return self._backend

    @backend.setter
    @overload
    def backend(self, value: FormalContextBackend) -> None: ...

    @backend.setter
    @overload
    def backend(self, value: type[FormalContextBackend]) -> None: ...

    @backend.setter
    @overload
    def backend(self, value: FORMAL_CONTEXT_BACKENDS.typehint) -> None: ...

    @backend.setter
    def backend(self, value) -> None:
        if hasattr(self, '_backend'):
            n_objs = self.backend.n_objects
            n_attrs = self.backend.n_attributes
            existing_incidence = set(self.backend.incidence)
        else:
            n_objs, n_attrs, existing_incidence = 0, 0, set()

        if isinstance(value, FormalContextBackend):
            new_backend = value.__class__(n_objs, n_attrs, existing_incidence) if existing_incidence else value
        elif isinstance(value, type) and issubclass(value, FormalContextBackend):
            new_backend = value(n_objs, n_attrs, existing_incidence)
        elif isinstance(value, str) and value in FORMAL_CONTEXT_BACKENDS:
            new_backend = FORMAL_CONTEXT_BACKENDS.get_entry(value)(n_objs, n_attrs, existing_incidence)
        else:
            raise ValueError(f"FormalContext backend {value} is not supported.")

        self._backend: FormalContextBackend = new_backend

    def _idxs2attrs(self, indices: Iterable[int]) -> set[TAttribute]:
        return {self._attributes[idx] for idx in indices}

    def _attrs2idxs(self, attributes: Iterable[TAttribute]) -> set[int]:
        return {self._attribute_index_map[attr] for attr in attributes}

    def _idxs2objs(self, indices: Iterable[int]) -> set[TObject]:
        return {self._objects[idx] for idx in indices}

    def _objs2idxs(self, objects: Iterable[TObject]) -> set[int]:
        return {self._object_index_map[g] for g in objects}

    #####################################################
    # Basic mathematical operations on a Formal Context #
    #####################################################
    def extent(self, description: set[TAttribute] = None) -> set[TObject]:
        description = set() if description is None else set(description)
        return self._idxs2objs(self.backend.extent(self._attrs2idxs(description)))

    def intent(self, objects: set[TObject] = None) -> set[TAttribute]:
        objects = set() if objects is None else set(objects)
        return self._idxs2attrs(self.backend.intent(self._objs2idxs(objects)))

    def attribute_closure(self, attributes: Iterable[TAttribute] = None) -> set[TAttribute]:
        attributes = set() if attributes is None else set(attributes)
        return self._idxs2attrs(self.backend.attribute_closure(self._attrs2idxs(attributes)))

    def object_closure(self, objects: Iterable[TObject] = None) -> set[TObject]:
        objects = set() if objects is None else set(objects)
        return self._idxs2objs(self.backend.object_closure(self._objs2idxs(objects)))

    def project(self, attributes: Iterable[TAttribute]) -> Self:
        attributes = list(attributes)
        assert set(attributes) <= self.attributes

        backend_proj = self.backend.project(self._attrs2idxs(attributes))
        incidence_proj = {(self._objects[g], attributes[m]) for g, m in backend_proj.incidence}
        return self.__class__(self.objects, list(attributes), incidence_proj, backend=backend_proj.__class__)

    def projection_chain(self, attributes_order: list[TAttribute] = None) -> Iterator[Self]:
        attributes_order = list(self.attributes) if attributes_order is None else attributes_order
        projection_chain = (self.project(attributes_order[:i]) for i in range(len(attributes_order)))
        return projection_chain


    #####################################################
    # Connections with Concept Lattice and Implications #
    #####################################################
    def lattice(self, algorithm: str = 'CbO-FW', use_tqdm: bool = False) -> 'ConceptLattice':
        from caspailleur import ConceptLattice
        return ConceptLattice.from_context(self, algorithm=algorithm, use_tqdm=use_tqdm)

    def implications(
            self, domain: Literal['objects', 'attributes'] = 'attributes', algorithm: str = None,
            use_tqdm: bool = False
    ):
        from caspailleur import ImplicationalSystem
        if domain == 'attributes':
            return ImplicationalSystem.from_context(self, min_support=0, use_tqdm=use_tqdm)
        if domain == 'objects':
            return ImplicationalSystem.from_context(self.T, min_support=0, use_tqdm=use_tqdm)
        raise ValueError(f"Domain {domain} is not supported. Possible domains: 'attributes', 'objects'.")

    def closure_system(self, domain: Literal['attributes', 'objects'] = 'attributes') -> 'ClosureSystem':
        from caspailleur.classes.closure_system import ClosureSystem
        return ClosureSystem.from_data(self, domain)

    ##########################
    # Input/output interface #
    ##########################
    @classmethod
    def from_pandas(cls, df: pd.DataFrame) -> Self:
        objects = set(df.index)
        attributes = set(df.columns)
        df = df.astype(bool)
        incidence = {(g, m) for g in objects for m in attributes if df.at[g, m]}
        return cls(objects, attributes, incidence)

    def to_pandas(self) -> pd.DataFrame:
        objects, attributes = list(self.objects), list(self.attributes)
        data = {g: [(g, m) in self.incidence for m in attributes] for g in objects}
        return pd.DataFrame.from_dict(data, orient='index', columns=attributes)

    @classmethod
    def from_named_itemsets(cls, data: dict[TObject, Iterable[TAttribute]]) -> Self:
        objects = set(data)
        attributes = set(reduce(set.union, map(set, data.values()), set()))
        incidence = {(g, m) for g, itemset in data.items() for m in itemset}
        return cls(objects, attributes, incidence)

    def to_named_itemsets(self) -> dict[TObject, set[TAttribute]]:
        return {g: {m for m in self.attributes if (g, m) in self.incidence} for g in self.objects}

    @classmethod
    def from_itemsets(cls, data: Iterable[Iterable[TAttribute]]) -> Self:
        objects, attributes, incidence = set(), set(), set()
        for object_idx, itemset in enumerate(data):
            itemset = set(itemset)
            objects.add(object_idx)
            attributes |= itemset
            incidence |= {(object_idx, m) for m in itemset}
        return cls(objects, attributes, incidence)

    def to_itemsets(self) -> list[set[TAttribute]]:
        return [{m for m in self.attributes if (g, m) in self.incidence} for g in self.objects]

    @classmethod
    def from_itemsets_ba(cls, data: Iterable[bitarray]) -> Self:
        objects, attributes, incidence = set(), set(), set()
        for object_idx, itemset_ba in enumerate(data):
            itemset = set(itemset_ba.search(True))
            objects.add(object_idx)
            attributes |= itemset
            incidence |= {(object_idx, m) for m in itemset}
        return cls(objects, attributes, incidence)

    def to_itemsets_ba(self, objects_order: list[TObject] = None, attributes_order: list[TAttribute] = None) -> list[bitarray]:
        objects = list(self.objects) if objects_order is None else objects_order
        attributes = list(self.attributes) if attributes_order is None else attributes_order
        bitarrays = []
        for g in objects:
            ba = bitarray([(g, m) in self.incidence for m in attributes])
            bitarrays.append(ba)
        return bitarrays

    @classmethod
    def from_attribute_extents_ba(cls, data: Iterable[bitarray]) -> Self:
        objects, attributes, incidence = None, set(), set()
        for attribute_idx, extent_ba in enumerate(data):
            objects = set(range(len(extent_ba))) if objects is None else objects
            attributes.add(attribute_idx)
            incidence |= {(g_idx, attribute_idx) for g_idx in extent_ba.search(True)}
        return cls(objects, attributes, incidence)

    def to_attribute_extents_ba(self, objects_order: list[TAttribute] = None, attributes_order: list[TAttribute] = None) -> list[bitarray]:
        objects_order = list(self.objects) if objects_order is None else objects_order
        attributes_order = list(self.attributes) if attributes_order is None else attributes_order
        return [bitarray([(g, m) in self.incidence for g in objects_order]) for m in attributes_order]

    @classmethod
    def from_fca_repo(cls, context_name: str) -> Self:
        return fca_repo.fetch_context(context_name)[0]

    @classmethod
    def read_csv(cls, filename: str, **kwargs) -> Self:
        """Read .csv file using Pandas read_csv function.

        Use `kwargs` to pass some parameters to this function if needed.
        """
        return cls.from_pandas(pd.DataFrame.read_csv(filename, **kwargs))

    def write_csv(self, file: Union[str, TextIO], **kwargs):
        """Write .csv file using Pandas to_csv function."""
        self.to_pandas().to_csv(file, **kwargs)

    @classmethod
    def read_cxt(cls, filename: str) -> Self:
        return cls.from_pandas(io.read_cxt(filename))

    def write_cxt(self, file: TextIO):
        return io.write_cxt(self.to_pandas(), file)


    ########################
    # Functions for mining #
    ########################
    @property
    def miners(self) -> dict[str, 'CASetMiner']:
        from caspailleur.classes.miner import CASetMiner, CAS_POSET
        return {cas: CASetMiner(data=self, cas=cas) for cas in CAS_POSET}

    def iterate_descriptions(self, attribute_order: list[TAttribute] = None) -> Iterator[set[TAttribute]]:
        attribute_order = list(self.attributes) if attribute_order is None else attribute_order
        return powerset(attribute_order)

    def iterate_attribute_closures(
            self,
            algorithm: Literal[tuple(CLOSURE_ITERATOR_REGISTRY)] = 'CbO-FW',
            antimonotone_constraint_func: Callable[[Iterable[TAttribute]], bool] = None
    ) -> Iterable[set[TAttribute]]:
        from caspailleur.algorithms.base_functions import extension, intention
        attrs_order = list(self.attributes)
        attrs_to_index = {m: idx for idx, m in enumerate(attrs_order)}
        attr_extents = self.to_attribute_extents_ba(attributes_order=attrs_order)
        def closure_func(attributes):
            extent_ba = extension((attrs_to_index[m] for m in attributes), attr_extents)
            intent_ba = intention(extent_ba, attr_extents)
            return {attrs_order[i] for i in intent_ba.search(True)}

        iterator = CLOSURE_ITERATOR_REGISTRY[algorithm](
            self.attributes, closure_func, antimonotone_constraint_func=antimonotone_constraint_func
        )
        return iterator

    #####################
    # Data manipulation #
    #####################
    def add_attribute(self, attribute: TAttribute, extent: set[TObject] = None):
        """Add new `attribute` to the context together with its `extent` (default extent is empty)"""
        extent = set() if extent is None else extent
        if attribute in self.attributes:
            assert self.extent({attribute}) == extent, f'Proposed attribute `{attribute}` already exists and has a different extent'

        if attribute not in self.attributes:
            self._attributes.append(attribute)
            self._attribute_index_map[attribute] = len(self._attributes)-1
            self.backend.add_attribute()
        self.incidence |= {(g, attribute) for g in extent}

    def remove_attribute(self, attribute: TAttribute):
        """Remove `attribute` from the context together with all its incidence relations"""
        assert attribute in self.attributes, f'Proposed attribute `{attribute}` does not exist'

        self.attributes.remove(attribute)
        self.incidence -= {(g, attribute) for g in self.extent({attribute})}

    def add_object(self, object_: TObject, intent: set[TAttribute] = None):
        """Add new `object_` to the context together with its `intent` (default intent is empty)"""
        intent = set() if intent is None else intent
        if object_ in self.objects:
            assert self.intent({object_}) == intent, f'Proposed object `{object_}` already exists and has a different intent'

        if object_ not in self.objects:
            self._objects.append(object_)
            self._object_index_map[object_] = len(self._objects)-1
            self.backend.add_object()
        #self.backend.incidence |= {(self._object_index_map[object_], self._attribute_index_map[m]) for m in intent}
        self.incidence |= {(object_, m) for m in intent}

    def remove_object(self, object_: TObject):
        """Remove `object_` from the context together with all its incidence relations"""
        assert object_ in self.objects, f'Proposed object `{object_}` does not exist'

        self.objects.remove(object_)
        self.incidence -= {(object_, m) for m in self.intent({object_})}


    ########################
    # Context manipulation #
    ########################
    def transpose(self) -> Self:
        """Transpose the context: change objects to attributes and vice versa

        A synonym for `self.T` and `self.dual()`.
        """
        return self.__class__(self.attributes, self.objects, {reversed(pair) for pair in self.incidence})

    @property
    def T(self) -> Self:
        """Transpose the context: change objects to attributes and vice versa

        A synonym for `self.dual()` and `self.transpose()`.
        """
        return self.transpose()

    def dual(self) -> Self:
        """Dual context: replace the context with objects changed for attributes and vice versa

        A synonym for `self.transpose()` and `self.T`.

        Source: B. Ganter, R. Wille, Formal Concept Analysis: Mathematical Foundations (2024), Springer Nature Switzerland
        """
        return self.transpose()

    def complement(self) -> Self:
        """Complement the context: replace every cross with empty space and vice versa.

        In other words, replace every attribute by its negation

        Source: B. Ganter, R. Wille, Formal Concept Analysis: Mathematical Foundations (2024), Springer Nature Switzerland
        """
        return self.__class__(
            self.objects, self.attributes,
            {(g, m) for g in self.objects for m in self.attributes if (g, m) not in self.incidence}
        )

    def __neg__(self) -> Self:
        return self.complement()

    def union(self, other: Self) -> Self:
        return self.__class__(
            frozenset(self.objects | other.objects), frozenset(self.attributes | other.attributes),
            frozenset(self.incidence | other.incidence)
        )

    def __or__(self, other: Self) -> Self:
        return self.union(other)


    ############################
    # Frequently used measures #
    ############################
    def support(self, description: set[TAttribute] = None) -> int:
        description = set() if description is None else description
        return len(self.extent(description))

    def frequency(self, description: set[TAttribute] = None) -> float:
        return self.support(description)/len(self.objects)
