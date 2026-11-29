"""Check the published KitProof allocation examples using Python's standard library."""

from itertools import combinations


REQUIRED = {"A": 2, "B": 1}


def choose_halls(observed_units, reservations):
    stock = set(observed_units)
    if not set(reservations).issubset(stock):
        raise ValueError("Fixture reservations must refer to verified stock")

    feasible = []
    for size in range(len(REQUIRED) + 1):
        for halls in combinations(REQUIRED, size):
            free_units = stock.difference(reservations)
            needed = 0
            for hall in halls:
                held = sum(destination == hall for destination in reservations.values())
                needed += max(0, REQUIRED[hall] - held)
            if needed <= len(free_units):
                feasible.append(halls)

    return max(feasible, key=lambda halls: (len(halls), "A" in halls))


CASES = [
    ("No verified units", [], {}, ()),
    ("Two sightings of J17", ["J17", "J17"], {}, ("B",)),
    ("J18 verified", ["J17", "J18"], {}, ("A",)),
    ("B already holds J17", ["J17", "J18"], {"J17": "B"}, ("B",)),
    ("All three verified", ["J17", "J18", "J19"], {}, ("A", "B")),
]


if __name__ == "__main__":
    for description, units, reservations, expected in CASES:
        actual = choose_halls(units, reservations)
        if actual != expected:
            raise AssertionError(f"{description}: expected {expected}, got {actual}")
        print(f"{description}: {', '.join(actual) or 'neither'}")
    print(f"{len(CASES)} example cases passed.")
