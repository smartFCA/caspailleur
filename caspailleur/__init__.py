__version__ = '0.2.2'

from caspailleur.algorithms.order import inverse_order
from caspailleur.algorithms import order

from caspailleur.classes.formal_context import FormalContext
from caspailleur.classes.concept_lattice import ConceptLattice
from caspailleur.classes.implicational_system import ImplicationalSystem
from caspailleur.classes.closure_system import ClosureSystem
from caspailleur.classes.poset import Poset
from . import fca_repo
from caspailleur.classes.miner import CAS_POSET
from . import algorithms
