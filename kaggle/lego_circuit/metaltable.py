"""A small rare-metal table for the metal "ticker" column (toy data from general knowledge: atomic numbers and the usual industry group). No prices, no advice.

Sigma-space cell: the same 8 x 6 grid as the seed cells: x = Z mod 8, y = (Z // 8) mod 6. It is a bookkeeping rule so each metal sits on the grid; it says nothing about the metal.
"""
METALS = (  # symbol, name, Z, group
    ("Li", "lithium", 3, "battery"), ("Co", "cobalt", 27, "battery"),
    ("Ga", "gallium", 31, "semiconductor"), ("Ge", "germanium", 32, "semiconductor"), ("In", "indium", 49, "semiconductor"),
    ("Nb", "niobium", 41, "refractory"), ("Ta", "tantalum", 73, "refractory"), ("W", "tungsten", 74, "refractory"), ("Re", "rhenium", 75, "refractory"),
    ("Pd", "palladium", 46, "platinum-group"), ("Ir", "iridium", 77, "platinum-group"), ("Pt", "platinum", 78, "platinum-group"),
    ("Nd", "neodymium", 60, "rare-earth"), ("Dy", "dysprosium", 66, "rare-earth"),
)
BY_SYMBOL = {m[0]: m for m in METALS}


def sigma_cell(z: int) -> tuple[int, int]:
    if not (isinstance(z, int) and not isinstance(z, bool) and 1 <= z <= 118):
        raise ValueError("atomic number must be 1..118")
    return z % 8, (z // 8) % 6


def table() -> list[dict]:
    return [{"symbol": s, "name": n, "z": z, "group": g, "cell": list(sigma_cell(z))} for s, n, z, g in METALS]
