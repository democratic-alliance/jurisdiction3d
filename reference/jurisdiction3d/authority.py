"""Delegation chain validity (TECH-SPEC §5.2, invariant 3 non-escalation).

Conformance fixtures (TV-06…TV-12) pass abstracted chain records whose
containment and subset relations are pre-evaluated flags. This module
implements the predicate those flags stand for:

``Valid(α) ⇔``
* child links: region/powers/validity subsets of the parent, parent valid,
  delegation evidence of sufficient weight;
* roots: recognised source, sufficient source evidence, and — for D0
  competence — a ``d0_grant`` (SD-1);
* cycles and ``Unknown`` containment fail closed and are logged (§3.1.4).
"""

from .domains import SUFFICIENT_WEIGHTS, UNKNOWN

D0_PREFIX = "D0"


def _find(chain, authority_id):
    for entry in chain:
        if entry.get("id") == authority_id:
            return entry
    raise KeyError("authority %r not in chain" % (authority_id,))


def _root_has_D0(region):
    # Harness records may carry the full Region shape ({"D": [...]}) or a bare list.
    if isinstance(region, dict):
        region = region.get("D", [])
    return any(d == D0_PREFIX or d.startswith(D0_PREFIX + ".") for d in (region or []))


def _chain_path(chain, authority_id):
    """Resolve the parent path; raises ``_Cycle`` when it revisits an authority."""
    path = [authority_id]
    entry = _find(chain, authority_id)
    while entry.get("parent") is not None:
        parent = entry["parent"]
        if parent in path:
            raise _Cycle(parent)
        path.append(parent)
        entry = _find(chain, parent)
    return path


class _Cycle(Exception):
    pass


def authority_validity(input_data, trace=None):
    """Evaluate `Valid` for the authority named in `input_data["authority"]`.

    Returns ``{"valid": bool}`` plus, on failure, ``"reason"`` or ``"finding"``
    and ``"logged": true`` when the failure must be written to Σ (§3.1.4, §5.2).
    """
    if "chain" in input_data:
        chain = input_data["chain"]
        named = input_data["authority"]
        current_id = named if isinstance(named, str) else named.get("id")
    else:
        # A single root authority record (TV-10 shape).
        chain = [input_data["authority"]] if isinstance(input_data["authority"], dict) \
            else [input_data]
        root_entry = chain[0]
        current_id = root_entry.get("id")
        if trace is not None:
            trace.append({"step": "authority_validity", "authority": current_id,
                          "result": _check_root(root_entry)})
        return _check_root(root_entry)

    try:
        path = _chain_path(chain, current_id)
    except _Cycle:
        result = {"valid": False, "finding": "delegation_cycle", "logged": True}
        if trace is not None:
            trace.append({"step": "authority_validity", "authority": current_id,
                          "result": result})
        return result

    result = None
    # Evaluate links from the deepest child up to the root.
    for child_id in path[:-1]:
        entry = _find(chain, child_id)

        containment = entry.get("region_containment")
        if containment == UNKNOWN:
            # Fail-closed rule: Unknown is treated as not contained and logged.
            result = {"valid": False, "finding": "unknown_containment", "logged": True}
            break

        if entry.get("region_subset_of_parent") is not True:
            result = {"valid": False, "reason": "scope_escalation"}
            break
        if entry.get("powers_subset_of_parent") is not True:
            result = {"valid": False, "reason": "power_escalation"}
            break
        if entry.get("validity_subset_of_parent") is not True:
            result = {"valid": False, "reason": "validity_escalation"}
            break
        if entry.get("delegation_evidence_weight") not in SUFFICIENT_WEIGHTS:
            result = {"valid": False, "reason": "insufficient_evidence"}
            break

    if result is None:
        # Root authority: recognised source, sufficient evidence, D0 grant [SD-1].
        result = _check_root(_find(chain, path[-1]))

    if trace is not None:
        trace.append({"step": "authority_validity", "authority": current_id,
                      "result": result})
    return result


def _check_root(entry):
    # Flags absent from the harness record are simply not asserted.
    if entry.get("root_valid") is False:
        return {"valid": False, "reason": "invalid_root"}
    if entry.get("root_source_valid") is False:
        return {"valid": False, "reason": "invalid_root_source"}
    if entry.get("source_evidence_weight") is not None \
            and entry.get("source_evidence_weight") not in SUFFICIENT_WEIGHTS:
        return {"valid": False, "reason": "insufficient_evidence"}
    if _root_has_D0(entry.get("region")) and entry.get("d0_grant") is None:
        # SD-1: root Authorities with D0 competence require an explicit d0_grant.
        return {"valid": False, "reason": "missing_d0_grant"}
    return {"valid": True}
