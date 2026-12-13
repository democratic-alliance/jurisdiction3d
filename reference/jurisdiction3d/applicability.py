"""Applicability space S: factor conditions (TECH-SPEC §3.1.3, §2.2).

The condition grammar is positive-only Boolean: a bare factor atom, or a
record ``{"all_of": [...]}`` / ``{"any_of": [...]}`` over the same. Factor
atoms are independent predicates (TV-19): no exclusivity is inferred.

Internally a condition is converted to disjunctive normal form (a list of
conjunctions, each a frozenset of atoms). This gives exact membership,
containment and satisfiability while preserving equivalence; the public
`intersect` still returns the spec's ``all_of`` shape.
"""


def to_dnf(condition):
    """Return a list of frozensets (conjunctions of atoms) equivalent to `condition`."""
    if condition is None:
        return [frozenset()]
    if isinstance(condition, str):
        return [frozenset([condition])]
    if "all_of" in condition:
        terms = [to_dnf(c) for c in condition["all_of"]]
        result = [frozenset()]
        for t in terms:
            result = [a | b for a in result for b in t]
        return result
    if "any_of" in condition:
        return [c for alt in condition["any_of"] for c in to_dnf(alt)]
    raise ValueError("unsupported factor condition: %r" % (condition,))


def matches(condition, context):
    """Membership: the context's factors satisfy the condition (TV-15, TV-16, TV-19)."""
    factors = set(context.get("factors_holding", []))
    return any(conj <= factors for conj in to_dnf(condition))


def satisfiable(condition):
    """Every well-formed positive condition is satisfiable when its atoms hold (§3.1.3)."""
    return len(to_dnf(condition)) > 0


def contains(outer, inner):
    """``S_inner ⊆ S_outer``: every case satisfying inner satisfies outer (TV-17, TV-18)."""
    dnf_outer, dnf_inner = to_dnf(outer), to_dnf(inner)
    # Semantic check via DNF: each inner conjunction must admit an outer
    # conjunction that is implied by it (outer ⊆ inner as atom sets).
    return all(
        any(conj_o <= conj_i for conj_o in dnf_outer)
        for conj_i in dnf_inner
    )


def intersect_S(S_left, S_right):
    """§3.1.3: classes meet pairwise; factor condition is the ``all_of`` of both."""
    left_classes = set(S_left.get("subject_classes", []))
    right_classes = set(S_right.get("subject_classes", []))
    classes = sorted(left_classes & right_classes)

    left_cond = S_left.get("factor_condition")
    right_cond = S_right.get("factor_condition")
    if left_cond is None:
        condition = right_cond
    elif right_cond is None:
        condition = left_cond
    else:
        condition = {"all_of": [left_cond, right_cond]}

    empty = (not classes) or (not satisfiable(condition) if condition else False)
    return {
        "subject_classes": classes,
        "factor_condition": condition,
        "empty": empty,
    }
