"""Taxonomy stewardship and cross-version mapping (TECH-SPEC §2.1, §13.5 OI-2).

A Region MAY reference the taxonomy version it uses:
``"taxonomy": {"taxonomy_id": "…", "version": 2}``. Containment between
regions that use different taxonomy versions is governed by a signed
``TaxonomyMapping`` record; an unmapped pair is ``Unknown`` — treated as not
contained (fail-closed, §3.1.4) and logged by the caller.
"""

UNKNOWN = "Unknown"

EQUIVALENT = "equivalent"
NARROWER = "narrower"   # a ⊑ b
WIDER = "wider"         # a ⊒ b
DISJOINT = "disjoint"

RELATIONS = (EQUIVALENT, NARROWER, WIDER, DISJOINT)

_INVERSE = {EQUIVALENT: EQUIVALENT, NARROWER: WIDER, WIDER: NARROWER,
            DISJOINT: DISJOINT}

_SUBSUMES = (EQUIVALENT, NARROWER)


def mapped_relation(mapping, a, b):
    """Return the mapped relation between `a` (from) and `b` (to), or None.

    Looks up a pair in either orientation; ``narrower`` (a ⊑ b) inverts to
    ``wider`` when read in the opposite direction.
    """
    for pair in mapping.get("pairs", []):
        if pair.get("a") == a and pair.get("b") == b:
            return pair.get("relation")
        if pair.get("a") == b and pair.get("b") == a:
            relation = pair.get("relation")
            return _INVERSE.get(relation)
    return None


def taxonomy_ref(region):
    """Return ``(taxonomy_id, version)`` declared by the region, or None.

    The region record carries ``{"taxonomy": {"id": …, "version": n}}``
    (§3.2); ``taxonomy_id`` is accepted as an alias.
    """
    ref = region.get("taxonomy") or {}
    tid = ref.get("taxonomy_id") or ref.get("id")
    if tid and ref.get("version") is not None:
        return (tid, ref["version"])
    return None


def _ref_key(ref):
    if isinstance(ref, dict):
        return (ref.get("taxonomy_id") or ref.get("id"), ref.get("version"))
    return ref


def mapping_for(mappings, region_outer, region_inner):
    """Return the mapping record relating the two regions' taxonomy versions.

    Returns None when either side declares no version, the refs coincide
    (plain prefix containment applies), or no record covers the pair — the
    caller cannot distinguish the last case from the first, so cross-version
    containment must go through :func:`region_contains_cross`, which treats a
    None mapping between differing refs as ``Unknown``.
    """
    from_ref, to_ref = taxonomy_ref(region_inner), taxonomy_ref(region_outer)
    if from_ref is None or to_ref is None or from_ref == to_ref:
        return None
    for m in mappings or []:
        if _ref_key(m.get("from")) in (from_ref, to_ref) \
                and _ref_key(m.get("to")) in (from_ref, to_ref) \
                and _ref_key(m.get("from")) != _ref_key(m.get("to")):
            return m
    return None


def find_mapping(snapshot, region_outer, region_inner):
    """Return the mapping record relating the two regions' taxonomy versions."""
    return mapping_for(snapshot.get("taxonomy_mappings"), region_outer, region_inner)


def contains_D_cross(D_outer, D_inner, mapping):
    """§2.1: containment of `D_inner` under `D_outer` via a TaxonomyMapping.

    Returns True, False (definite, via mapped ``wider``/``disjoint``), or
    ``UNKNOWN`` (some pair is unmapped — the caller treats it as not
    contained and logs).
    """
    if mapping is None:
        return UNKNOWN
    for d in D_inner:
        contained = definite = False
        for o in D_outer:
            relation = mapped_relation(mapping, d, o)
            if relation in _SUBSUMES:
                contained = True
                break
            if relation in (WIDER, DISJOINT):
                definite = True
        if not contained:
            return UNKNOWN if not definite else False
    return True


def additive_compatible(old_nodes, new_nodes):
    """§2.1 compatibility policy: a new version MUST NOT redefine an existing
    ⊑ relation between published nodes.

    With dotted-path semantics the `⊑` relation between two surviving nodes is
    structural, so a redefinition can only manifest as an implicitly
    reparented node: a published ancestor of a surviving node was removed.
    Returns a list of violations (empty means compatible).
    """
    old, new = set(old_nodes), set(new_nodes)
    violations = []
    for a in sorted(old & new):
        parent = a.rsplit(".", 1)[0] if "." in a else None
        if parent and parent in old and parent not in new:
            violations.append({
                "node": a,
                "reason": "published_ancestor_removed",
                "removed_ancestor": parent,
            })
    return violations


def region_contains_cross(region_outer, region_inner, mapping):
    """Region containment across taxonomy versions: D via the mapping; S and
    Sc containment is taxonomy-independent and is checked by the caller.

    Returns True, False (definite), or ``UNKNOWN`` (unmapped pair, §3.1.4).
    """
    from .domains import contains_D

    outer_ref, inner_ref = taxonomy_ref(region_outer), taxonomy_ref(region_inner)
    if outer_ref is None or inner_ref is None or outer_ref == inner_ref:
        # Same (or undeclared) taxonomy: plain prefix containment.
        return contains_D(region_outer.get("D", []), region_inner.get("D", []))
    return contains_D_cross(region_outer.get("D", []),
                            region_inner.get("D", []), mapping)
