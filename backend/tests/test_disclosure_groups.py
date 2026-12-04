"""F-36: slots in a designated question group (substance, sexual, continence, risk) carry that
group on their structured-record entry, and the handover metadata rolls each group up to a count
of filled, unknown and not-asked entries, so the planned disclosure-comparison study can pull both
the per-entry flag and a ready count without re-deriving either from the content layer. What counts
as disclosure within a group is left to the study (content/modules/alcohol_substance_use.yaml's own
review_notes names this an open research question); this layer only flags and counts, never judges.
"""
from app.content.schema import ContentBundle
from tests.simulation.runner import ActorScript, run_case

SAFE = {"cw.sentences": "Yes, easily.", "cw.haemoptysis_screen": "No blood, never.", "hd.thunderclap": "No, it built up slowly.",
        "hd.worst_ever": "No.", "cp.current": "No, it's gone now."}


def test_disclosure_group_is_authored_on_the_four_designated_categories(bundle: ContentBundle):
    groups = {s.disclosure_group for m in bundle.modules.values() for s in m.slots if s.disclosure_group}
    assert groups == {"substance", "sexual", "continence", "risk"}


def test_social_history_audit_c_and_drug_screen_carry_substance_group_and_roll_up(bundle):
    # so.audit_c_* and so.drug_single_item are always: true in the closing section, so every
    # interview answers them regardless of the presenting complaint (D-59/D-67).
    script = ActorScript(
        opening=["I've had a cough for three weeks."],
        answers={
            **SAFE,
            "so.audit_c_frequency": "Two to three times a week.",
            "so.audit_c_typical_day": "Three or four.",
            "so.audit_c_six_or_more": "Monthly.",
            "so.drug_single_item": "None.",
            "pm.self_label": "Nothing really.",
        },
        default="No.",
    )
    r = run_case(bundle, script, setting="gp_booking")
    entries = {e["slot_id"]: e for e in r.handover["structured_record"] if e.get("disclosure_group")}
    for sid in ("so.audit_c_frequency", "so.audit_c_typical_day", "so.audit_c_six_or_more", "so.drug_single_item", "so.wants_help_to_stop"):
        assert entries[sid]["disclosure_group"] == "substance", sid
        assert entries[sid]["state"] == "filled", (sid, entries[sid]["state"])
    rollup = r.handover["metadata"]["disclosure_groups"]
    assert rollup["substance"]["filled"] >= 5
    assert rollup["substance"]["unknown"] == 0
    assert "sexual" not in rollup and "continence" not in rollup and "risk" not in rollup


def test_rollup_counts_unknown_and_not_asked_separately_from_filled(bundle):
    # The alcohol_substance_use module's own AUDIT-C-style enum items reject a bare "No." (it
    # matches none of their option synonyms), so extraction fails and the state is unknown,
    # never a silently-assumed negative; au.substances_named is only asked when the drug or
    # cannabis answer is more than never, so with both answered "No." it is never reached
    # (not_required) rather than filled or unknown.
    script = ActorScript(
        opening=["I think I'm drinking too much and I want to cut down."],
        answers={**SAFE, "pm.self_label": "Nothing really."},
        default="No.",
    )
    r = run_case(bundle, script, setting="gp_booking")
    entries = {e["slot_id"]: e for e in r.handover["structured_record"] if e.get("disclosure_group") == "substance"}
    assert entries["au.audit_frequency"]["state"] == "unknown"
    assert entries["au.substances_named"]["state"] == "not_required"
    rollup = r.handover["metadata"]["disclosure_groups"]
    assert rollup["substance"]["unknown"] >= 3, rollup   # the three AUDIT-C-style enum items
    assert rollup["substance"]["not_asked"] >= 1, rollup   # au.substances_named, not reached
