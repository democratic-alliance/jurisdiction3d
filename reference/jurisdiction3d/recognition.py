"""Forum-level recognition of Authority status (TECH-SPEC §13.5, OI-4).

`status` is recorded, never adjudicated, by the protocol (§4.4, §6.3 note 2).
A forum expresses its acceptance rules through the ForumPolicy
``recognition_rules`` parameter:

``{"statuses": [{"status": s, "layers": [...], "powers": [...],
                 "min_status_evidence_weight": w}], "appeal_route": "ref:…"}``

Absent rules the default is permissive: every status passes the cascade
with a Σ flag. A forum MAY restrict, never upgrade: recognition never
extends an authority's R_de_jure, powers, or validity, and
``effective_control_only`` alone never satisfies the §5.2 root evidence
requirements (which are checked separately from status).
"""

RECOGNIZED = "recognized"

STATUSES = (RECOGNIZED, "partially_recognized", "disputed",
            "effective_control_only")


def status_flag(status):
    """The Σ flag an authority's status always carries, or None."""
    if status in (None, RECOGNIZED):
        return None
    return "authority_status:" + status


def admissible(status, rules, layer=None, powers=()):
    """Decide whether a rule issued under `status` is admissible at `layer`
    with `powers`, under the forum's ``recognition_rules`` (`rules`).

    Returns True when the status is recognized/absent (the §6.3 note 2
    default), or when the forum's rules admit the status for this layer and
    power set. Statuses absent from a published rules table are inadmissible.
    """
    if status in (None, RECOGNIZED) or rules is None:
        return True
    entries = [e for e in (rules.get("statuses") or [])
               if e.get("status") == status]
    if not entries:
        return False
    for entry in entries:
        layers = entry.get("layers")
        if layers and layer is not None and layer not in layers:
            continue
        required = entry.get("powers")
        if required and not set(powers or ()) & set(required):
            continue
        return True
    return False


def status_evidence_ok(authority):
    """§13.5 OI-4: a non-recognized status claim MUST reference status
    evidence (`status_evidence`, §4.7 shape)."""
    status = authority.get("status")
    if status in (None, RECOGNIZED):
        return True
    return bool(authority.get("status_evidence"))
