from collections import deque
from collections.abc import Iterable, Callable, Hashable
from typing import TypeVar, Optional

from caspailleur.registries import CASMINER_ALGORITHMS

T = TypeVar('T', bound=Hashable)
TObject = TypeVar('TObject', bound=Hashable)
TAttribute = TypeVar('TAttribute', bound=Hashable)

@CASMINER_ALGORITHMS.register(
    entry_name='CloseByOne',
    output='closure',
    direction='descending',
    traversal_type='depth',
)
def CbO(
        ground_set: Iterable[T],
        closure_func: Callable[[Iterable[T]], set[T]],
        canonicity_test_func: Callable[[tuple[T, ...]], bool] = None,
        support_func: Callable[[Iterable[T]], int] = None, min_support: int = None,
) -> Iterable[tuple[frozenset[T], dict]]:
    # Preparation stage
    ground_list = list(ground_set)
    attr_indices = {m: idx for idx, m in enumerate(ground_list)}
    ground_len = len(ground_list)
    test_support = support_func is not None and min_support is not None

    if canonicity_test_func is None:
        def canonicity_test_func(description: tuple[T,...]) -> bool:
            if not description: return True
            closure = closure_func(description)
            diff = set(closure)-set(description)
            return all(attr_indices[m] > attr_indices[description[-1]] for m in diff)

    # Main loop
    stack = deque([(tuple(), -1)])
    while stack:
        description, last_added = stack.pop()

        extra_data = dict()
        if test_support:
            extra_data['support'] = support_func(description)
            if extra_data['support'] < min_support:
                continue

        if not canonicity_test_func(description): continue
        closure = closure_func(description)
        yield frozenset(closure), extra_data

        nexts = ((i, ground_list[i]) for i in reversed(range(last_added+1, ground_len))
                 if ground_list[i] not in closure)
        closure = tuple(closure)
        stack.extend([(closure+(m,), i) for i, m in nexts])


@CASMINER_ALGORITHMS.register(
    entry_name='CloseByOne-Implications',
    output='closure',
    direction='descending',
    traversal_type='depth',
)
def CbOI(
        ground_set: Iterable[T],
        closure_func: Callable[[Iterable[T]], set[T]],
        binary_closure_func: Callable[[Iterable[T]], set[T]] = None,
        support_func: Callable[[Iterable[T]], int] = None, min_support: int = None,
) -> Iterable[tuple[frozenset[T], dict]]:
    # Preparation stage
    ground_list = list(ground_set)
    ground_len = len(ground_list)
    test_support = support_func is not None and min_support is not None

    if binary_closure_func is None:
        def binary_closure_func(description: Iterable[T]) -> set[T]:
            closure = set()
            for m in description:
                closure.update(closure_func([m]))
            return closure

    # Main loop
    # TODO: The algo can be optimised (from engineering perspective)
    stack = deque([(tuple(), set())])
    while stack:
        description, forbidden = stack.pop()

        extra_data = dict()
        if test_support:
            extra_data['support'] = support_func(description)
            if extra_data['support'] < min_support:
                continue

        closure = closure_func(description)
        is_canonic = closure.isdisjoint(forbidden)
        if not is_canonic:
            continue
        yield frozenset(closure), extra_data

        next_indices = set()
        stack_to_add = []
        for idx in range(ground_len):
            if idx in closure: continue
            if not binary_closure_func([idx]).isdisjoint(next_indices):
                continue
            next_indices.add(idx)

            stack_to_add.append((tuple(closure)+(ground_list[idx],), forbidden))
            forbidden = forbidden | {ground_list[idx]}

        stack.extend(stack_to_add[::-1])


@CASMINER_ALGORITHMS.register(
    entry_name='Lindig',
    output='closure',
    direction='ascending',
    traversal_type='depth',
)
def Lindig(
        objects: Iterable[TObject],
        attributes: Iterable[TAttribute],
        extent_func: Callable[[Iterable[TAttribute]], set[TObject]],
        intent_func: Callable[[Iterable[TObject]], set[TAttribute]]
) -> Iterable[tuple[frozenset[T], dict]]:
    # Preparation stage
    objects_list, attributes_list = list(objects), list(attributes)
    objects = set(objects_list)

    def upper_neighbours_func(closure: frozenset[T]) -> Iterable[frozenset[T]]:
        extent = extent_func(closure)
        min_ = objects - extent
        neighbours_ = set()
        for g in objects - extent:
            neigb_intent = intent_func(extent | {g})
            neigb_extent = extent_func(neigb_intent)
            added_extent = neigb_extent - extent - {g}
            if added_extent.isdisjoint(min_):
                neighbours_.add(frozenset(neigb_intent))
            else:
                min_.remove(g)
        return neighbours_

    def next_closure_func(intent_: frozenset[T]) -> Optional[frozenset[T]]:
        total_order = sorted(lattice_data, reverse=True)  # TODO: This order seems to be similar to lexical order of Ganter. But I'm not sure
        i = total_order.index(intent_)
        if i == len(total_order) - 1:
            return None
        return total_order[i + 1]

    # Main loop
    intent = frozenset(attributes)
    lattice_data = {intent: {'upper_neighbours': set(), 'lower_neighbours': set(), 'extent': extent_func(intent)}}  # TODO: Should be a search tree, not a dict

    traversal_order = []
    while True:
        traversal_order.append(intent)
        neighbours = upper_neighbours_func(intent)
        for neighbour in neighbours:
            if neighbour not in lattice_data:
                lattice_data[neighbour] = {'upper_neighbours': set(), 'lower_neighbours': set(), 'extent': extent_func(neighbour)}
            lattice_data[neighbour]['lower_neighbours'].add(intent)
            lattice_data[intent]['upper_neighbours'].add(neighbour)

        intent = next_closure_func(intent)
        if intent is None:
            break

    return ((intent, lattice_data[intent]) for intent in traversal_order)


@CASMINER_ALGORITHMS.register(
    entry_name='NextClosure',
    output='closure',
    direction='descending',
    traversal_type='lectic',
)
def NextClosure(
        ground_set: Iterable[T], closure_func: Callable[[Iterable[T]], set[T]]
) -> Iterable[tuple[frozenset[T], dict]]:
    """Implementation inspired by the one from Odis package: https://docs.rs/odis/latest/src/odis/algorithms/next_closure.rs.html#60"""
    # Preparation stage
    ground_list = list(ground_set)
    ground_len = len(ground_list)
    attr_index_map = {m: idx for idx, m in enumerate(ground_list)}

    def next_closure_func(closure_: frozenset[T]) -> Optional[frozenset[T]]:
        closure_new = set(closure_)
        for i in reversed(range(ground_len)):
            m = ground_list[i]
            if m in closure_:
                closure_new.remove(m)
                continue

            next_closure = closure_func(closure_new | {m})
            min_diff = min(map(attr_index_map.__getitem__, next_closure - closure_new))  # TODO: Can be optimised
            if min_diff >= i: return frozenset(next_closure)
        return None

    # Main loop
    intent = frozenset(closure_func([]))  # frozenset(ground_list)
    while intent is not None:
        yield intent, dict()
        intent = next_closure_func(intent)


@CASMINER_ALGORITHMS.register(
    entry_name='LCM@Skmine',
    output='closure',
    direction='descending',
)
def lcm_at_skmine(
        itemsets: Iterable[set[T]],
        min_support: int = 0
) -> Iterable[tuple[frozenset[T], dict]]:
    itemsets = list(map(list, itemsets))

    from packaging.version import Version
    import sklearn
    if Version(sklearn.__version__) >= Version('1.7.0'):
        raise EnvironmentError('`skmine` package uses _validate_data function that was removed since scikit-learn v1.7.0. '
                               'Downgrade your `scikit-learn` package to version 1.6.1 or below.')

    from skmine.itemsets import LCM
    lcm = LCM(min_supp=min_support if min_support > 0 else 1)
    df = lcm.fit_transform(list(itemsets))


    intents = []
    if df['support'].max() == len(itemsets):
        intents.append([frozenset(), {'support': len(itemsets)}])
    intents += [(frozenset(row.pop('itemset')), dict(row)) for _, row in df.iterrows()]
    if min_support == 0:
        all_attributes = frozenset({m for itemset in itemsets for m in itemset})
        intents.append((all_attributes, {'support': 0}))
    return intents


@CASMINER_ALGORITHMS.register(
    entry_name='NextClosure@odis',
    output='closure',
    direction='descending',
    traversal_type='lectic',
)
def next_closure_at_odis(named_itemsets: dict[str, set[str]]) -> Iterable[tuple[frozenset[str], dict]]:
    from odis import FormalContext

    objs_map, attrs_map = {}, {}
    for g, itemset in named_itemsets.items():
        objs_map[str(g)] = g
        for m in itemset:
            attrs_map[str(m)] = m

    context = FormalContext.from_dict({str(k): set(map(str, vs)) for k, vs in named_itemsets.items()})

    concepts = context.concepts(lazy=True)
    return ((frozenset(map(attrs_map.__getitem__, c.intent)), {'extent': set(map(objs_map.__getitem__, c.extent))})
            for c in concepts)
