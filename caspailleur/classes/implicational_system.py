import warnings
from collections.abc import Iterable, Iterator
from copy import deepcopy
from numbers import Number
from typing import Literal, Union, overload, Callable, Self, Optional

from tqdm.auto import tqdm

from caspailleur.algorithms.implication_bases import iter_proper_premises_for_closure
from caspailleur.classes.formal_context import TAttribute, FormalContext
from caspailleur.classes.implicational_backends import ImplicationalSystemBackend
from caspailleur.registries import IMPLICATIONAL_BACKENDS, CLOSURE_ITERATOR_REGISTRY


class ImplicationalSystem:
    def __init__(
            self,
            implications: dict[frozenset[TAttribute], set[TAttribute]] = None,
            backend_class: Union[type[ImplicationalSystemBackend], IMPLICATIONAL_BACKENDS.typehint] = 'Naive',
            attributes_list: list[TAttribute] = None
    ):
        implications = implications if implications is not None else dict()
        self.backend = backend_class

        self._attributes_order, self._attribute_index_map = [], dict()
        attributes_order = list(attributes_list) if attributes_list is not None else []
        for attr in attributes_order:
            self._add_attribute(attr)

        for premise, conclusion in implications.items():
            self.add(premise, conclusion)

    @property
    def implications(self) -> dict[frozenset[TAttribute], set[TAttribute]]:
        return {frozenset(self._idxs2attrs(premise)): set(self._idxs2attrs(conclusion))
                for premise, conclusion in self.backend.implications.items()}

    @implications.setter
    def implications(self, value: dict[frozenset[T], set[T]]) -> None:
        self.clear()
        for premise, conclusion in value.items():
            self.add(premise, conclusion)

    @property
    def unit_implications(self) -> list[tuple[frozenset[TAttribute], TAttribute]]:
        unit_implications = []
        for premise_idxs, unit_conclusion_idx in self.backend.unit_implications:
            premise = frozenset(self._idxs2attrs(premise_idxs))
            unit_conclusion = next(iter(self._idxs2attrs([unit_conclusion_idx])))
            unit_implications.append((premise, unit_conclusion))
        return unit_implications

    #########################################
    # Connection with contexts and lattices #
    #########################################
    def lattice(self, algorithm='CbO-FW', use_tqdm=False):
        from caspailleur import Poset
        closures = list(tqdm(self.iterate_closures(algorithm=algorithm), desc='Iterate closures', disable=not use_tqdm))
        return Poset.from_subsets(closures, use_tqdm=use_tqdm)

    @classmethod
    def from_context(
            cls, context: FormalContext,
            domain: Literal['attributes', 'objects'] = 'attributes',
            min_support: Union[int, float] = 0,
            use_tqdm: bool = False,
    ) -> Self:
        min_support = int(min_support * len(context.objects)) if 0 < min_support < 1 else min_support

        if domain == 'attributes':
            elements = list(context.attributes)
            closure_func = context.attribute_closure
        elif domain == 'objects':
            elements = list(context.objects)
            closure_func = context.object_closure
        else:
            raise ValueError(f'Unknown domain: {domain}. Possible domains: "attributes", "objects"')

        if min_support and domain=='attributes':
            support_constraint = lambda description: context.support(description) >= min_support
        else:
            support_constraint = None

        impls_iterator = tqdm(iter_proper_premises_for_closure(
            elements, closure_func, antimonotone_constraint_func=support_constraint),
            disable=not use_tqdm, desc='Mine proper premises')
        implications = {ppremise: conclusion - ppremise for ppremise, conclusion in impls_iterator}
        return cls(implications, attributes_list=list(elements))


    @classmethod
    def from_concept_lattice(
            cls, lattice: 'ConceptLattice',
            domain: Literal['attributes', 'objects'] = 'attributes',
            use_tqdm: bool = False,
    ) -> Self:
        if domain == 'attributes':
            elements = list(lattice.attributes)
            closure_func = lattice.attribute_closure
        elif domain == 'objects':
            elements = list(lattice.objects)
            closure_func = lattice.object_closure
        else:
            raise ValueError(f'Unknown domain: {domain}. Possible domains: "attributes", "objects"')

        impls_iterator = tqdm(iter_proper_premises_for_closure(
            elements, closure_func),
            disable=not use_tqdm, desc='Mine proper premises', unit_scale=True)
        implications = {ppremise: conclusion - ppremise for ppremise, conclusion in impls_iterator}
        return cls(implications, attributes_list=elements)

    def closure_system(self) -> 'ClosureSystem':
        from caspailleur.classes.closure_system import ClosureSystem
        return ClosureSystem.from_data(self)

    ########################
    # Backend manipulation #
    ########################
    @property
    def backend(self) -> ImplicationalSystemBackend:
        return self._backend

    @backend.setter
    @overload
    def backend(self, value: ImplicationalSystemBackend) -> None: ...

    @backend.setter
    @overload
    def backend(self, value: type[ImplicationalSystemBackend]) -> None: ...

    @backend.setter
    @overload
    def backend(self, value: IMPLICATIONAL_BACKENDS.typehint) -> None: ...

    @backend.setter
    def backend(self, value) -> None:
        existing_implications = self.backend.implications if hasattr(self, '_backend') else dict()

        if isinstance(value, ImplicationalSystemBackend):
            new_backend = value.__class__(existing_implications) if existing_implications else value
        elif isinstance(value, type) and issubclass(value, ImplicationalSystemBackend):
            new_backend = value(existing_implications)
        elif isinstance(value, str) and value in IMPLICATIONAL_BACKENDS:
            new_backend = IMPLICATIONAL_BACKENDS.get_entry(value)(existing_implications)
            pass
        else:
            raise ValueError(f"Implicational system backend {value} is not supported.")

        self._backend: ImplicationalSystemBackend = new_backend

    def reorder_attributes(self, attributes_order: list[TAttribute]) -> None:
        assert set(attributes_order) == set(self._attributes_order)
        implications = dict(self.implications)

        self.clear()
        for attr in attributes_order:
            self._add_attribute(attr)
        for premise, conclusion in implications.items():
            self.add(premise, conclusion)

    #####################
    # Mining algorithms #
    #####################
    @property
    def miners(self) -> dict[str, 'CASetMiner']:
        from caspailleur.classes.miner import CASetMiner, CAS_POSET
        return {cas: CASetMiner(data=self, cas=cas) for cas in CAS_POSET}

    def saturate(self, description: set[T], single_pass: bool = False) -> set[T]:
        return self._idxs2attrs(self.backend.saturate(self._attrs2idxs(description), single_pass=single_pass))

    def __call__(self, description: set[TAttribute]) -> set[TAttribute]:
        return self._idxs2attrs(self.backend(self._attrs2idxs(description)))

    def __contains__(self, item: set[TAttribute]) -> bool:
        return self.backend.__contains__(self._attrs2idxs(item))

    def add(self, premise: Iterable[TAttribute], conclusion: Iterable[TAttribute]):
        premise, conclusion = set(premise), set(conclusion)
        for attr in premise | conclusion:
            self._add_attribute(attr)

        return self.backend.add(self._attrs2idxs(premise), self._attrs2idxs(conclusion))

    def remove(self, premise: Iterable[TAttribute], conclusion: Iterable[TAttribute]):
        premise, conclusion = set(premise), set(conclusion)
        for attr in premise | conclusion:
            self._add_attribute(attr)

        self.backend.remove(self._attrs2idxs(premise), self._attrs2idxs(conclusion))

        legacy_attributes = premise | conclusion
        for p, c in self.implications.items():
            legacy_attributes -= p | c
        for attr in legacy_attributes:
            self._remove_attribute(attr)

    def add_definition(self, premise: Iterable[TAttribute], conclusion: Iterable[TAttribute]):
        """Add two implications `premise` => `conclusion` and `conclusion` => `premise`"""
        self.add(premise, conclusion)
        self.add(conclusion, premise)

    def clear(self) -> None:
        self.backend.clear()
        self._attributes_order = []
        self._attribute_index_map = dict()

    def __len__(self) -> int:
        return self.backend.__len__()

    def size(self) -> int:
        return self.backend.size()

    @property
    def base_set(self) -> set[TAttribute]:
        return set(self._attributes_order)

    @property
    def base_poset(self) -> 'Poset[TAttribute]':
        from caspailleur import Poset
        return Poset(self.base_set, {(b,a) for a in self.base_set for b in self.saturate([a])})

    def iterate_closures(
            self,
            algorithm: Literal[tuple(CLOSURE_ITERATOR_REGISTRY)] = 'CbO-FW',
            antimonotone_constraint_func: Callable[[Iterable[TAttribute]], bool] = None,
            single_saturation_pass: bool = False,
    ) -> Iterable[set[TAttribute]]:
        if antimonotone_constraint_func is not None:
            indexed_antimonotone_constraint_func = lambda idxs: antimonotone_constraint_func(self._idxs2attrs(idxs))
        else:
            indexed_antimonotone_constraint_func = None
        closure_iterator = self.backend.iterate_closures(algorithm, antimonotone_constraint_func=indexed_antimonotone_constraint_func, single_saturation_pass=single_saturation_pass)
        return map(self._idxs2attrs, closure_iterator)

    def count_closures(
            self,
            use_tqdm: bool = False,
            iteration_algorithm: Literal[tuple(CLOSURE_ITERATOR_REGISTRY)] = 'CbO-FW',
            antimonotone_constraint_func: Callable[[Iterable[TAttribute]], bool] = None,
            single_saturation_pass: bool = False,
    ) -> int:
        return self.backend.count_closures(use_tqdm, iteration_algorithm, antimonotone_constraint_func=antimonotone_constraint_func, single_saturation_pass=single_saturation_pass)

    def _idxs2attrs(self, indices: Iterable[int]) -> set[TAttribute]:
        return {self._attributes_order[idx] for idx in indices}

    def _attrs2idxs(self, attributes: Iterable[TAttribute]) -> set[int]:
        return {self._attribute_index_map[attr] for attr in attributes}

    def _add_attribute(self, attr: TAttribute) -> None:
        if attr in self._attribute_index_map:
            return

        idx = len(self._attributes_order)
        self._attributes_order.append(attr)
        self._attribute_index_map[attr] = idx
        self.backend.add_attribute()

    def _remove_attribute(self, attr: TAttribute) -> None:
        if attr not in self._attribute_index_map:
            return

        idx = self._attribute_index_map[attr]
        self._attributes_order.pop(idx)
        self._attribute_index_map.pop(attr)
        self.backend.remove_attribute(idx)

    def union(self, other: Self) -> Self:
        copy = deepcopy(self)
        for p, c in other.implications.items():
            copy.add(p, c)
        return copy

    def __or__(self, other: Self) -> Self:
        return self.union(other)

    def minimal_generators(self, closure: set[TAttribute]) -> list[set[TAttribute]]:
        return [self._idxs2attrs(mingen) for mingen in self.backend.minimal_generators(self._attrs2idxs(closure))]

    def minimal_generator(self, closure: set[TAttribute]) -> Optional[set[TAttribute]]:
        mingen = None
        for mingen_idxs in self.backend.minimal_generators(self._attrs2idxs(closure)):
            if mingen is None:
                mingen = self._idxs2attrs(mingen_idxs)
            else:
                return None
        return mingen

    def shortest_generators(self, closure: set[TAttribute]) -> Iterable[set[TAttribute]]:
        return [self._idxs2attrs(shortgen) for shortgen in self.backend.shortest_generators(self._attrs2idxs(closure))]

    def shortest_generator(self, closure: set[TAttribute]) -> Optional[set[TAttribute]]:
        shortgen = None
        for shortgen_idxs in self.backend.shortest_generators(self._attrs2idxs(closure)):
            if shortgen is None:
                shortgen = self._idxs2attrs(shortgen_idxs)
            else:
                return None
        return shortgen

    def canonical_generators(self, closure: set[TAttribute]) -> Iterable[set[TAttribute]]:
        return [self._idxs2attrs(dgen) for dgen in self.backend.canonical_generators(self._attrs2idxs(closure))]

    def canonical_generator(self, closure: set[TAttribute]) -> Optional[set[TAttribute]]:
        canonical_generator = None
        for gen_idxs in self.backend.canonical_generators(self._attrs2idxs(closure)):
            if canonical_generator is None:
                canonical_generator = self._idxs2attrs(gen_idxs)
            else:
                return None
        return canonical_generator

    def shortest_canonical_generators(self, closure: set[int]) -> Iterable[set[int]]:
        return [self._idxs2attrs(dgen) for dgen in self.backend.shortest_canonical_generators(self._attrs2idxs(closure))]

    def shortest_canonical_generator(self, closure: set[TAttribute]) -> Optional[set[TAttribute]]:
        scgen = None
        for scgen_idxs in self.backend.shortest_canonical_generators(self._attrs2idxs(closure)):
            if scgen is None:
                scgen = self._idxs2attrs(scgen_idxs)
            else:
                return None
        return scgen

    def extremes(self, closure: set[TAttribute]) -> Iterable[TAttribute]:
        return {m for m in closure if self.saturate(closure-{m}) != closure}

    def minmax_generators(self, closure: set[TAttribute]) -> Iterable[set[TAttribute]]:
        return [self._idxs2attrs(gen) for gen in self.backend.minmax_generators(self._attrs2idxs(closure))]

    def minmax_generator(self, closure: set[TAttribute]) -> Optional[set[TAttribute]]:
        mmgen = None
        for mmgen_idxs in self.backend.minmax_generators(self._attrs2idxs(closure)):
            if mmgen is None:
                mmgen = self._idxs2attrs(mmgen_idxs)
            else:
                return None
        return mmgen

    def shortmax_generators(self, closure: set[TAttribute]) -> Iterable[set[TAttribute]]:
        return [self._idxs2attrs(gen) for gen in self.backend.shortmax_generators(self._attrs2idxs(closure))]

    def shortmax_generator(self, closure: set[TAttribute]) -> Optional[set[TAttribute]]:
        smgen = None
        for smgen_idxs in self.backend.shortmax_generators(self._attrs2idxs(closure)):
            if smgen is None:
                smgen = self._idxs2attrs(smgen_idxs)
            else:
                return None
        return smgen

    def concise_generators(self, closure: set[TAttribute]) -> Iterable[set[TAttribute]]:
        return self.shortmax_generators(closure)

    def concise_generator(self, closure: set[TAttribute]) -> Optional[set[TAttribute]]:
        return self.shortmax_generator(closure)

    def change_basis(
            self,
            basis_name: Literal['Proper Premise', 'ACDUB', 'Pseudo Intent', 'Proper Pattern Premise', 'Pattern ACDUB', 'Pseudo Pattern Intent'],
            background_system: "ConciseImplicationalSystem" = None,
            use_tqdm: bool = False
    ) -> Self:
        if basis_name == 'Proper Premise':
            impls_iterator = list(tqdm(iter_proper_premises_for_closure(
                set(range(self.backend.base_set_len)), self.backend.saturate),
                disable=not use_tqdm, desc='Mine proper premises'
            ))
            return self.__class__(
                {frozenset(self._idxs2attrs(p)): set(self._idxs2attrs(q - p))
                 for p, q in impls_iterator},
                backend_class=self.backend.__class__, attributes_list=list(self._attributes_order)
            )

        if basis_name == 'ACDUB':
            pp_basis = self.change_basis('Proper Premise', use_tqdm=use_tqdm)

            cduab_basis = ImplicationalSystem(attributes_list=list(pp_basis._attributes_order))
            for premise, conclusion in tqdm(pp_basis.implications.items(), total=len(pp_basis), disable=not use_tqdm, desc='Reduce conclusions'):
                subpremises = [premise - {m} for m in premise]
                for m in conclusion:
                    if not any(m in self.saturate(subpremise) for subpremise in subpremises):
                        cduab_basis.add(premise, {m})
            return cduab_basis

        if basis_name == 'Pseudo Intent':
            pibase = self.saturate_conclusions()
            for premise, full_conclusion in tqdm(list(pibase.implications.items()), disable=not use_tqdm, desc='Find pseudo intents'):
                pibase.remove(premise, full_conclusion)
                saturated = pibase.saturate(premise)
                if saturated != full_conclusion:
                    pibase.add(saturated, full_conclusion)
            return pibase.remove_trivial_implications()

        if basis_name == 'Proper Pattern Premise':
            common_basis = self | background_system
            pp_basis = self.change_basis('Proper Premise', use_tqdm=use_tqdm).saturate_conclusions()
            ppp_base = ImplicationalSystem(attributes_list=list(common_basis._attributes_order))

            for premise, conclusion_full in tqdm(pp_basis.implications.items(), disable=not use_tqdm, desc='Filter background'):
                saturated_premise = background_system.saturate(premise)
                for m in list(saturated_premise):
                    saturated_premise |= ppp_base.saturate(premise - {m})
                if saturated_premise != conclusion_full:
                    ppp_base.add(premise, conclusion_full)
            return ImplicationalSystem(
                {frozenset(background_system.concise_generator_fix(p)): background_system.concise_generator_fix(c) - background_system.saturate(p)
                 for p, c in tqdm(ppp_base.implications.items(), desc='turn concise')},
                attributes_list=list(self._attributes_order))

        if basis_name == 'Pattern ACDUB':
            common_basis = self | background_system
            acdub = self.change_basis('ACDUB', use_tqdm=use_tqdm)

            pacdub = ImplicationalSystem(attributes_list=list(common_basis._attributes_order))
            for premise in tqdm(sorted(acdub.implications, key=len), disable=not use_tqdm, desc='filter background'):
                conclusion = acdub.implications[premise]
                saturated = background_system.saturate(premise)
                for m in list(saturated):
                    saturated |= pacdub.saturate(premise - {m})
                if conclusion - saturated:
                    pacdub.add(premise, conclusion-saturated)

            return ImplicationalSystem(
                {frozenset(background_system.concise_generator_fix(p)): background_system.concise_generator_fix(c) - background_system.saturate(p)
                 for p, c in tqdm(pacdub.implications.items(), desc='turn concise')},
                attributes_list=list(pacdub._attributes_order))

        if basis_name == 'Pseudo Pattern Intent':
            common_basis = self | background_system
            dg = self.change_basis('Pseudo Intent', use_tqdm=use_tqdm)

            pdg = ImplicationalSystem(dg.implications, attributes_list=common_basis._attributes_order)
            for premise, conclusion in tqdm(list(pdg.implications.items()), desc='filter background', disable=not use_tqdm):
                pdg.remove(premise, conclusion)
                full_conclusion = common_basis.saturate(conclusion)
                saturated = pdg.saturate(background_system.saturate(premise))
                if saturated != full_conclusion:
                    pdg.add(saturated, full_conclusion)

            return ImplicationalSystem({
                frozenset(background_system.concise_generator_fix(p)): background_system.concise_generator_fix(c) - background_system.saturate(p)
                 for p, c in tqdm(pdg.implications.items(), desc='turn concise', disable=not use_tqdm)},
                attributes_list=list(self._attributes_order))

        raise ValueError('Unknown basis')

    def saturate_conclusions(self) -> Self:
        return ImplicationalSystem({p: self.saturate(p) for p in self.implications}, attributes_list=list(self._attributes_order))

    def remove_trivial_implications(self) -> Self:
        "I.e. remove all implications of the form: P => Q"
        return ImplicationalSystem({p: q-p for p, q in self.implications.items()}, attributes_list=list(self._attributes_order))

    def concise_generator_fix(self, closure: set[TAttribute]) -> frozenset[TAttribute]:
        attr_closures = {m: self.saturate([m]) for m in closure}
        warnings.warn('Dont use this in production')

        extremes = sorted(closure, key=lambda attr: len(attr_closures[attr]), reverse=True)
        for i in range(len(extremes)):
            if i >= len(extremes): break

            attr = extremes[i]
            extremes[i+1:] = [other for other in extremes[i+1:] if other not in attr_closures[attr]]
        return frozenset(extremes)


    def print_implications(self, attributes_order: list[str] = None, n_first: int = None, premise_priority: Callable[[set[TAttribute]], Number] = None):
        attributes_order = self._attributes_order if attributes_order is None else attributes_order
        n_first = len(self.implications) if n_first is None else n_first

        premises = list(self.implications) if premise_priority is None else sorted(self.implications, key=premise_priority, reverse=True)
        for premise in premises[:n_first]:
            conclusion = self.implications[premise]
            print(', '.join(sorted(premise, key=attributes_order.index)), '=>',
                  ', '.join(sorted(conclusion, key=attributes_order.index)))

    def __deepcopy__(self, memo):
        return ImplicationalSystem({p: q for p, q in self.implications.items()}, backend_class=self.backend.__class__, attributes_list=list(self._attributes_order))

    def __iter__(self) -> Iterator[tuple[set[TAttribute], set[TAttribute]]]:
        return ((set(p), set(q)) for p, q in self.implications.items())


    def __eq__(self, other):
        if not all(q <= self.saturate(p) for p, q in other.implications.items()):
            return False
        if not all(q <= other.saturate(p) for p, q in self.implications.items()):
            return False
        return True

    def project(self, attributes: set[TAttribute]) -> Self:
        return ImplicationalSystem({
            p & attributes: q & attributes
            for p, q in self.saturate_conclusions().implications.items()
            if p == set() or p & attributes})
