import inspect
from collections.abc import Hashable, Callable

from typing import TypeVar, Literal, Union, Any
import pandas as pd

from caspailleur.algorithms.implication_bases import CLOSURE_ITERATOR_REGISTRY, register_closure_iterator

class Registry(dict):
    _registries = dict()

    def __init__(self, registry_name: str = None, required_params: dict[str, Any] = None, optional_params: dict[str, Any] = None):
        super().__init__()
        self._registry_name = registry_name
        self._required_params = required_params if required_params is not None else dict()
        self._optional_params = optional_params if optional_params is not None else dict()
        assert 'entry_name' not in self.required_params and 'entry_name' not in self.optional_params
        assert set(self.required_params).isdisjoint(set(self.optional_params))

    @property
    def name(self) -> str:
        return self._registry_name

    @property
    def required_params(self):
        return self._required_params

    @property
    def optional_params(self):
        return self._optional_params

    def __new__(cls, registry_name: str = None, required_params: dict[str, Any] = None, optional_params: dict[str, Any] = None):
        if registry_name is None:
            return super().__new__(cls)

        if registry_name not in cls._registries:
            cls._registries[registry_name] = super().__new__(cls)
        return cls._registries[registry_name]

    def register(self, entry_name: str, force_register: bool = False, **params) -> Union[type, Callable]:
        def decorator(func_or_class):
            assert set(self.required_params) <= set(params), \
                f"The following required parameters are missing: {set(self.required_params)-set(params)}"
            assert set(params) <= set(self.required_params) | set(self.optional_params), \
                f"The following provided parameters are neither `required` nor `optional`: {set(params)-set(self.required_params)-set(self.optional_params)}"

            entry = {'entry': func_or_class} | params
            if isinstance(func_or_class, Callable):
                signature = inspect.signature(func_or_class)
                entry['parameters'] = set(signature.parameters)
                entry['required_parameters'] = {p for p, v in signature.parameters.items() if v.default is inspect._empty}
                entry['optional_parameters'] = entry['parameters']-entry['required_parameters']
                entry['default_values'] = {p: signature.parameters[p].default for p in entry['optional_parameters']}

            if entry_name in self and force_register:
                new_ = {k: inspect.getsource(v) if isinstance(v, Callable) else v for k, v in entry.items()}
                old_ = {k: inspect.getsource(v) if isinstance(v, Callable) else v for k, v in self[entry_name].items()}
                if set(new_) < set(old_):
                    raise AssertionError(f"Entry {entry_name} already exists and has additional parameters: {set(old_)-set(new_)}")
                if set(old_) < set(new_):
                    raise AssertionError(f"Entry {entry_name} already exists and misses additional parameters: {set(new_)-set(old_)}")
                assert old_ == new_, f"Entry {entry_name} already exists and has differing parameters {[k for k in new_ if new_[k] != old_[k]]}"
            self[entry_name] = entry
            return func_or_class
        return decorator

    def get_entry(self, entry_name: str) -> Union[Callable, type]:
        if entry_name not in self:
            raise KeyError(f"Entry {entry_name} does not exist")
        return self[entry_name]['entry']

    @property
    def as_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(self).T

    @property
    def typehint(self):
        return Literal[tuple(self)]


CASMINER_ALGORITHMS = Registry(
    "CASMINER_ALGORITHMS",
    required_params={
        'output': str
    }, #tuple(CAS_POSET)]},
    optional_params={
        'direction': Literal['ascending', 'descending'],
        'traversal_type': Literal['depth', 'width', 'lectic', 'reverse_lectic']
    },
)

FORMAL_CONTEXT_BACKENDS = Registry('FORMAL_CONTEXT_BACKENDS')
POSET_BACKENDS = Registry('POSET_BACKENDS')
IMPLICATIONAL_BACKENDS = Registry('IMPLICATIONAL_BACKENDS')
POSET_MEASURES = Registry('POSET_MEASURES')
LINE_LAYOUTS = Registry('LINE_LAYOUTS')



T = TypeVar('T', bound=Hashable)
