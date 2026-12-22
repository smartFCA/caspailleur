from caspailleur import ImplicationalSystem

CAS_POSET = ImplicationalSystem({
    tuple(): ['Description'],
    ('Smallest Generator',): ['Minimal Generator'],
    ('Concise Generator',): ['Smallest Generator'],
    ('Proper Premise',) : ['Minimal Generator'],
    ('Pseudo Closure',): ['Quasi Closure'],
    ('Closure',): ['Quasi Closure']
}).base_poset
