"""Domain taxonomy operations (TECH-SPEC §3.1.1, §3.1.2).

A domain identifier is a dotted path such as ``D2.finance.crypto``. The
sub-domain relation is downward closure over path prefixes: roots are never
nested inside each other (TV-04).
"""

UNKNOWN = "Unknown"

# Evidence weight classes admitted by §5.2.
SUFFICIENT_WEIGHTS = frozenset({"cryptographic", "institutional"})


def is_sub(inner, outer):
    """``inner ⊑ outer``: identity or a strict descendant via ``.`` segments."""
    return inner == outer or inner.startswith(outer + ".")


#: Name used in the §3.2 reference pseudocode.
is_sub_domain = is_sub


def contains_D(D_outer, D_inner):
    """§3.1.1: ``D1 ⊆ D2  ⇔  ∀ d ∈ D1 : ∃ d' ∈ D2 : d ⊑ d'``."""
    return all(any(is_sub(d, o) for o in D_outer) for d in D_inner)


def intersect_D(D1, D2):
    """§3.1.2: keep elements contained in the other set, then antichain-normalise."""
    result = [d1 for d1 in D1 if any(is_sub(d1, d2) for d2 in D2)]
    result += [d2 for d2 in D2 if any(is_sub(d2, d1) for d1 in D1)]

    seen, unique = set(), []
    for d in result:
        if d not in seen:
            seen.add(d)
            unique.append(d)

    # Remove any element that is a strict sub-domain of another element.
    antichain = [
        d for d in unique
        if not any(o != d and is_sub(d, o) for o in unique)
    ]
    return antichain
