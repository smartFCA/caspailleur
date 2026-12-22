from caspailleur import ImplicationalSystem

CAS_POSET = ImplicationalSystem({
    tuple(): ['Description'],
    ('SmallGen',): ['MinGen'],
    ('ConciseGen',): ['SmallGen'],
    ('Proper Premise',) : ['MinGen'],
    ('Pseudo Closure',): ['Quasi Closure'],
    ('Closure',): ['Quasi Closure'],
    ('Frequent Closure',): ['Closure'],
    ('Stable Closure',): ['Frequent Closure'],
}).base_poset
