"""F-5: state survives a dropped call for a configurable window (call_back_window_s); a call-back
inside that window resumes the same interview with the authored line in content/phrasings/
invitations.yaml ("Thanks for calling back. We got as far as {topic}. Shall we pick up there?"),
never by starting over. The window and the resume line both existed before this change; neither
was ever wired into the controller or the API.
"""
from app.content.loader import get_bundle
from app.control.controller import Controller, new_state

from tests.test_controller import SETTLED_OPEN

CONSENT = {"ai_disclosure": True, "tone_adaptation": True, "summary_to_clinician": True}


def _through_capability(client, cid):
    for line in ["Yes.", "Yes I can hear you.", "English is fine.", "No, just me.", "No, I'm fine."]:
        r = client.post(f"/conversations/{cid}/turns", json={"transcript": line})
        assert r.status_code == 200, r.text
    return r


def test_resume_is_refused_when_nothing_was_dropped(client):
    r = client.post("/conversations", json={"setting": "ed", "language": "en"})
    cid = r.json()["conversation_id"]
    r = client.post(f"/conversations/{cid}/resume")
    assert r.status_code == 409
    assert "not left by a dropped call" in r.json()["detail"]


def test_resume_mid_module_continues_the_same_pending_question(client):
    r = client.post("/conversations", json={"setting": "ed", "language": "en"})
    cid = r.json()["conversation_id"]
    _through_capability(client, cid)
    for line in SETTLED_OPEN:
        r = client.post(f"/conversations/{cid}/turns", json={"transcript": line})
    for _ in range(6):
        if r.json()["phase"] == "module":
            break
        r = client.post(f"/conversations/{cid}/turns", json={"transcript": "That's all really."})
    assert r.json()["phase"] == "module", r.json()
    pending_slot = r.json()["agent_turns"][-1]["slot_id"]

    cl = client.post(f"/conversations/{cid}/contact-lost")
    assert cl.status_code == 200 and cl.json()["phase"] == "ended"
    assert client.post(f"/conversations/{cid}/turns", json={"transcript": "hello?"}).status_code == 409

    res = client.post(f"/conversations/{cid}/resume")
    assert res.status_code == 200, res.text
    assert res.json()["phase"] == "module"
    moves = [t["move"] for t in res.json()["agent_turns"]]
    assert moves[0] == "resume"
    resume_text = res.json()["agent_turns"][0]["caption"]
    assert "calling back" in resume_text.lower() and "chest pain" in resume_text.lower()
    assert "reask" in moves
    reask = next(t for t in res.json()["agent_turns"] if t["move"] == "reask")
    assert reask["slot_id"] == pending_slot

    nxt = client.get(f"/conversations/{cid}")
    assert nxt.json()["state"]["phase"] == "module"
    assert client.post(f"/conversations/{cid}/turns", json={"transcript": "No, it's gone now."}).status_code == 200


def test_resume_refused_once_the_window_has_closed(client, monkeypatch):
    r = client.post("/conversations", json={"setting": "ed", "language": "en"})
    cid = r.json()["conversation_id"]
    _through_capability(client, cid)
    client.post(f"/conversations/{cid}/contact-lost")
    monkeypatch.setattr(get_bundle().parameters, "call_back_window_s", 0)
    r = client.post(f"/conversations/{cid}/resume")
    assert r.status_code == 409
    assert "window" in r.json()["detail"]


def test_resume_refused_when_the_interview_had_already_ended_for_another_reason(client):
    # the immediate-tier alert closes a gp_booking interview itself (D-64: continue_after_immediate_alert
    # is false there); a dropped line reported after that is not this call-back's to undo.
    r = client.post("/conversations", json={"setting": "gp_booking", "language": "en"})
    cid = r.json()["conversation_id"]
    for line in ["Yes.", "Yes I can hear you.", "English is fine.", "No, just me.", "No, I'm fine.",
                 "I've got a tight pain in my chest right now.", "No.", "No.", "No.", "No.", "Yes that's right."]:
        r = client.post(f"/conversations/{cid}/turns", json={"transcript": line})
        if r.json()["phase"] == "ended":
            break
    assert r.json()["phase"] == "ended"
    cl = client.post(f"/conversations/{cid}/contact-lost")
    assert cl.status_code == 200
    res = client.post(f"/conversations/{cid}/resume")
    assert res.status_code == 409
    assert "cannot be resumed" in res.json()["detail"]


def test_fired_alert_is_unaffected_by_a_resume(bundle):
    ctrl = Controller(bundle)
    state = new_state("ed", "en", CONSENT)
    ctrl.start(state)
    state["module_queue"] = ["chest_pain"]
    state["active_module"] = "chest_pain"
    state["phase"] = "module"
    state["current_slot"] = "cp.current"
    slot = ctrl._module("chest_pain").slot("cp.current")
    ctrl._write(state, "chest_pain", slot, "yes", "still got it", "t1")
    ctrl._evaluate_rules(state, "t1")
    assert state["alerts"] and state["alerts"][0]["tier"] == "immediate"
    ctrl.contact_lost(state)
    assert state["alerts"][0]["contact_lost"] is True
    ctrl.resume(state)
    assert state["alerts"][0]["contact_lost"] is True, "a call-back never retracts or hides that contact was lost"
    assert len(state["alerts"]) == 1


def test_resume_topic_falls_back_when_no_module_is_active_yet(bundle):
    ctrl = Controller(bundle)
    state = new_state("ed", "en", CONSENT)
    ctrl.start(state)
    state["phase"] = "open"
    ctrl.contact_lost(state)
    assert state["phase_before_contact_lost"] == "open"
    turns = ctrl.resume(state)
    assert turns[0].move == "resume"
    assert "start of the call" in turns[0].text.lower()
    assert state["phase"] == "open"
    assert state["contact_lost"] is False
