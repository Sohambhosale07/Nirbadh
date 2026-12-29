"""Synthetic input from VALIDATION_AND_DEMO.md, independent of city data."""

from dataclasses import replace

from nirbadh.routing import Edge, Facility, Failure, Origin, Study


def hand_case():
    edges = []
    for a, b, cost, asset in [
        ("A", "H", 2, "AH"), ("A", "B", 4, "G"),
        ("B", "C", 5, "R"), ("B", "M", 3, "BM"),
        ("A", "TA", 1, "walk-A"), ("B", "TB", 1, "walk-B"),
    ]:
        for u, v in ((a, b), (b, a)):
            edges.append(Edge(f"{u}-{v}", u, v, cost, asset))

    # U's supplied total is two minutes. The 1 + 1 split is synthetic.
    for a, b, service, wait, ride in [("TA", "TB", "T", 2, 6), ("B", "S", "U", 1, 1)]:
        for u, v in ((a, b), (b, a)):
            pattern = f"{service}-{u}-{v}"
            edges.extend((
                Edge(pattern + "-board", u, pattern + "0", wait, service, "board"),
                Edge(pattern + "-ride", pattern + "0", pattern + "1", ride, service, "ride"),
                Edge(pattern + "-exit", pattern + "1", v, 0, service, "alight"),
            ))
    return Study(
        tuple(edges), tuple(Origin(o, o, o) for o in "ABC"),
        (Facility("H", "hospital", ("H",)), Facility("M", "market", ("M",)),
         Facility("S", "school", ("S",))),
        tuple(Failure("closed-" + a, a) for a in "GRU"),
    )


OUTAGE = ("closed-G", "closed-R", "closed-U")


def six_action_case():
    """Synthetic upper-bound search with six distinct targets and no conflicts."""
    return replace(hand_case(), failures=tuple(
        Failure("closed-" + a, a) for a in ("G", "R", "U", "T", "AH", "BM")
    ))
