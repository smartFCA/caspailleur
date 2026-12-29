from collections.abc import Hashable
from typing import NamedTuple, TypeVar, Literal, Iterable

from matplotlib import pyplot as plt

from caspailleur.classes.poset import Poset
from caspailleur.classes.formal_context import FormalContext
from caspailleur.classes.implicational_system import ImplicationalSystem
from caspailleur.registries import CLOSURE_ITERATOR_REGISTRY, LINE_LAYOUTS

from tqdm.notebook import tqdm

TObject = TypeVar('TObject', bound=Hashable)
TAttribute = TypeVar('TAttribute', bound=Hashable)
Concept = NamedTuple('FormalConcept', [('extent', frozenset[TObject]), ('intent', frozenset[TAttribute])])


class ConceptLattice(Poset):
    ##########################################################
    # Connections to Formal Context and Implicational System #
    ##########################################################
    def context(self, use_tqdm: bool = False) -> FormalContext:
        objects = set(self.max().extent)
        attributes = set(self.min().intent)

        incidence = set()
        # TODO: Optimise the context construction
        for concept in tqdm(self, total=len(self), disable=not use_tqdm, unit_scale=True, desc='Iterate concepts'):
            for object_ in concept.extent:
                for attribute in concept.intent:
                    incidence.add((object_, attribute))
        return FormalContext(objects, attributes, incidence)

    def implications(self, domain: Literal['objects', 'attributes'] = 'attributes', use_tqdm: bool = False) -> ImplicationalSystem:
        return ImplicationalSystem.from_concept_lattice(self, domain, use_tqdm=use_tqdm)

    def closure_system(self, domain: Literal['attributes', 'objects'] = 'attributes') -> 'ClosureSystem':
        from caspailleur.classes.closure_system import ClosureSystem
        return ClosureSystem.from_data(self, domain)

    ###################
    # Other functions #
    ###################
    @classmethod
    def from_context(cls, context: FormalContext, algorithm: tuple(CLOSURE_ITERATOR_REGISTRY) = 'CbO-FW', use_tqdm: bool = False):
        algo_func = CLOSURE_ITERATOR_REGISTRY[algorithm]
        attr_closure = lambda description: context.intent(context.extent(description))
        concepts = {Concept(frozenset(context.extent(intent)), frozenset(intent))
                    for intent in tqdm(algo_func(context.attributes, attr_closure), desc='Mine concepts', disable=not use_tqdm)}
        order = {(c1, c2) for c1 in concepts for c2 in concepts if c1[0] <= c2[0] }
        return cls(concepts, order)

    @property
    def intents(self) -> Poset:
        return self.__class__({c.intent for c in self}, {(c_big.intent, c_small.intent) for (c_small, c_big) in self.leq_order} )

    @property
    def extents(self) -> Poset:
        return self.__class__({c.extent for c in self}, {(c_small.extent, c_big.extent) for (c_small, c_big) in self.leq_order} )

    def extent(self, description: set[TAttribute]) -> set[TObject]:
        assert description.issubset(self.attributes)

        concepts_to_meet = [self.attribute_concept(m) for m in description]
        meet = self.infimum(*concepts_to_meet)
        return meet.extent

    def intent(self, objects: set[TObject]) -> set[TAttribute]:
        assert objects.issubset(self.objects)

        concepts_to_join = [self.object_concept(g) for g in objects]
        join = self.supremum(*concepts_to_join)
        return join.intent

    def object_closure(self, objects: Iterable[TObject] = None) -> set[TObject]:
        objects = set() if objects is None else set(objects)
        return min([c for c in self if objects <= c.extent], key=lambda c: len(c.extent)).extent

    def attribute_closure(self, attributes: Iterable[TAttribute]) -> set[TAttribute]:
        attributes = set() if attributes is None else set(attributes)
        return min([c for c in self if attributes <= c.intent], key=lambda c: len(c.intent)).intent

    @property
    def objects(self) -> set[TObject]:
        return self.max().extent

    @property
    def attributes(self) -> set[TAttribute]:
        return self.min().intent

    @property
    def itemsets(self) -> list[set[TAttribute]]:
        return [self.intent({g}) for g in self.objects]

    @property
    def named_itemsets(self) -> dict[TObject, set[TAttribute]]:
        return {g: self.intent({g}) for g in self.objects}

    def support(self, description: set[TAttribute]) -> int:
        return len(self.extent(description))

    def object_concept(self, object_: TObject) -> Concept:
        # TODO: optimise (a lot)
        return min([c for c in self if object_ in c.extent], key=lambda c: len(c.extent))

    def attribute_concept(self, attribute: TAttribute) -> Concept:
        # TODO: optimise (a lot)
        return min([c for c in self if attribute in c.intent], key=lambda c: len(c.intent))

    @property
    def object_concepts(self) -> dict[TObject, Concept]:
        return {g: self.object_concept(g) for g in self.objects}

    @property
    def attribute_concepts(self) -> dict[TAttribute, Concept]:
        # TODO: optimise (a lot)
        return {m: self.attribute_concept(m) for m in self.attributes}

    @property
    def OAPoset(self) -> Poset:
        concepts = set(self.object_concepts.values()) | set(self.attribute_concepts.values())
        return Poset.from_functional_order(concepts, leq_func=lambda a,b: a.extent <= b.extent)


    def reduced_extent(self, concept: Concept) -> set[TObject]:
        red_extent = concept.extent
        for predecessor in self.direct_predecessors(concept):
            red_extent = red_extent - predecessor.extent
        return red_extent

    def reduced_intent(self, concept: Concept) -> set[TAttribute]:
        red_intent = concept.intent
        for successor in self.direct_successors(concept):
            red_intent = red_intent - successor.intent
        return red_intent

    def reduced_label(self, concept: Concept) -> str:
        return '\n'.join(map(str, self.reduced_intent(concept)))+'\n\n'+'\n'.join(map(str, self.reduced_extent(concept)))

    def draw(self, layout_type: LINE_LAYOUTS.typehint = 'odis-sugiyama', ax: plt.Axes = None, **draw_kwargs) -> None:
        if 'labels' not in draw_kwargs:
            draw_kwargs['labels'] = {concept: self.reduced_label(concept) for concept in self}
        super().draw(ax=ax, layout_type=layout_type, **draw_kwargs)

    @property
    def miners(self) -> dict[str, 'CASetMiner']:
        from caspailleur.classes.miner import CASetMiner, CAS_POSET
        return {cas: CASetMiner(data=self, cas=cas) for cas in CAS_POSET}
