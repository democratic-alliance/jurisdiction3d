"""D0 grant records: issuance and validation (TECH-SPEC §5.2.1, §13.5 OI-2d).

A root Authority whose region touches `D0.*` is valid only with an explicit
D0Grant record (SD-1). The steward of the D0 branch issues the grant; the
grant certifies that a legitimate normative process (statute, treaty, or
court order) exists — the steward never decides legal questions. The checks
below are fail-closed and ordered; any failure makes the Authority invalid
and is logged to Σ by the caller.
"""

BASES = ("statute", "treaty", "court_order")

LIFECYCLE_ACTIVE = "active"

D0_PREFIX = "D0"


def _covers(granted, d):
    """`d ⊑ g` for some granted domain path (prefix at a segment boundary)."""
    return any(d == g or d.startswith(g + ".") for g in granted)


def validate(grant, authority, as_of=None):
    """Validate a D0Grant record for a root Authority (§5.2.1).

    Returns (True, None) or (False, reason). `as_of` is the snapshot time;
    when it is None the validity check is skipped (the caller is expected to
    supply it — the reference resolver always does).
    """
    if not isinstance(grant, dict):
        return False, "d0_grant_malformed"
    if grant.get("lifecycle") != LIFECYCLE_ACTIVE:
        # draft is never read; superseded/revoked are unavailable (§13.6.2).
        return False, "d0_grant_unavailable"
    if grant.get("grantee") != authority.get("id"):
        return False, "d0_grant_mismatch"
    region_d = (authority.get("region") or {}).get("D") or []
    for d in region_d:
        if d == D0_PREFIX or d.startswith(D0_PREFIX + "."):
            if not _covers(grant.get("domains") or [], d):
                return False, "d0_grant_scope_mismatch"
    if as_of is not None:
        validity = grant.get("validity") or {}
        inside = validity.get("from") is not None and validity["from"] <= as_of \
            and (validity.get("to") is None or as_of < validity["to"])
        if not inside:
            return False, "d0_grant_not_in_force"
    if grant.get("basis") not in BASES or not grant.get("basis_evidence"):
        return False, "d0_grant_unsupported"
    return True, None
