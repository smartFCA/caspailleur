from caspailleur import ImplicationalSystem

CAS_POSET = ImplicationalSystem({
    tuple(): ['Description'],
    ('ShortGen',): ['MinGen'],
    ('ConciseGen',): ['ShortGen'],
    ('Proper Premise',) : ['MinGen'],
    ('Pseudo Closure',): [],
    ('Closure',): [],
    ('Frequent Closure',): ['Closure'],
    ('Stable Closure',): ['Frequent Closure']
}).base_poset
