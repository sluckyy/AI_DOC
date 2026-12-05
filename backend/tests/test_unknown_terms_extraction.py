"""D-39/F-17's three-way distinction ("none", "unknown", "not asked") for a text-type slot's
unknown_terms was authored on md.list and md.allergies (content/closing/10_medications.yaml) but
never implemented: RulesExtraction.propose only checked unknown_terms for yes_no slots, so a text
answer like "Not sure." was stored as the literal medicine list or allergy text, not flagged unknown
- exactly the "confidently wrong... worse than a flagged incomplete" failure md.list's own evidence
note warns against.

The fix is anchored to a short reply (<= 8 words): a long narrative that merely mentions not
knowing one detail ("metformin I think, and a little white one for my heart, I don't know the name
of it") is a partial answer and must keep the confidently-named part, never be discarded wholesale.
"""
from app.providers.extraction import RulesExtraction
from tests.simulation.runner import ActorScript, run_case

SAFE = {"cw.sentences": "Yes, easily.", "cw.haemoptysis_screen": "No blood, never.", "hd.thunderclap": "No, it built up slowly.",
        "hd.worst_ever": "No.", "cp.current": "No, it's gone now."}


def test_a_short_unsure_reply_is_unknown_not_a_literal_value(bundle):
    ex = RulesExtraction()
    slot = bundle.modules["medications"].slot("md.list")
    for text in ("Not sure.", "I can't remember.", "I don't know."):
        p = ex.propose(slot, text, "en")
        assert p is not None and p.state == "unknown" and p.value is None, (text, p)


def test_a_long_narrative_that_only_mentions_not_knowing_one_detail_keeps_its_content(bundle):
    ex = RulesExtraction()
    slot = bundle.modules["medications"].slot("md.list")
    text = "There's one for my sugar, metformin I think, and a little white one for my heart, I don't know the name of it."
    p = ex.propose(slot, text, "en")
    assert p is not None and p.state == "filled" and p.value == text


def test_allergy_unsure_reply_is_unknown(bundle):
    ex = RulesExtraction()
    slot = bundle.modules["medications"].slot("md.allergies")
    p = ex.propose(slot, "Don't know.", "en")
    assert p is not None and p.state == "unknown" and p.value is None


def test_end_to_end_unknown_medicine_list_reads_as_asked_not_a_literal_list(bundle):
    script = ActorScript(
        opening=["I've had a cough for three weeks."],
        answers={**SAFE, "md.list": "Not sure, I'd have to check.", "md.allergies": "No allergies that I know of.", "pm.self_label": "Nothing really."},
        default="No.",
    )
    r = run_case(bundle, script, setting="gp_booking")
    assert r.slot("md.list")["state"] == "unknown"
    assert r.slot("md.list")["value"] is None
    assert r.slot("md.list")["verbatim"] == "Not sure, I'd have to check."
    # medications is a closing-kind module: an unknown slot there reads "asked; the patient did not
    # know" (generate.py), never the verbatim text standing in as if it were the medicine list itself
    assert any("asked; the patient did not know" in line for line in r.handover["narrative"])
    narrative = " ".join(r.handover["narrative"])
    assert "Not sure, I'd have to check" not in narrative
