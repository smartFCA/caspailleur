from caspailleur import ImplicationalSystem

CAS_POSET = ImplicationalSystem({
    tuple(): ['Descriptions'],
    ('ShortGens',): ['MinGens'],
    ('ConciseGens',): ['ShortGens'],
    ('Proper Premises',) : ['MinGens'],
    ('Pseudo Closures',): [],
    ('Closures',): [],
    ('Frequent Closures',): ['Closures'],
    ('Stable Closures',): ['Frequent Closures']
}).base_poset
