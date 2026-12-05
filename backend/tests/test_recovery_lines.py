"""Dialogue pack 14, recovery lines. Three of its five lines were authored in
content/phrasings/invitations.yaml (phrasings.recovery) but never spoken by any code path until now:

- missed / missed_again: nothing intelligible came through a turn (silence, static, a dropped
  connection) - never a real answer that just didn't fit a slot's options, which already degrades
  to "unknown" and moves on (see tests/test_controller.py and the closing-section tests). The first
  time, Dr Sam says so and waits; a second one in a row hands off to a person as a genuine
  communication breakdown, not a guess at an answer that was never heard.
- hurry: asked to speed up is acknowledged ("Of course.") without otherwise changing anything; the
  conversation continues normally straight after.

The fourth ("distressed", re-running the wellbeing assessment mid-interview on tone) and interrupted
mid-question (N-1, already built) are out of scope here. "resume" (F-5) has its own test file.
"""
from app.control.controller import Controller, new_state

CONSENT = {"ai_disclosure": True, "tone_adaptation": True, "summary_to_clinician": True}


def _fresh(bundle, setting="ed"):
    ctrl = Controller(bundle)
    state = new_state(setting, "en", CONSENT)
    ctrl.start(state)
    return ctrl, state


def test_a_single_unintelligible_turn_is_acknowledged_and_nothing_advances(bundle):
    ctrl, state = _fresh(bundle)
    before_phase = state["phase"]
    tid, turns = ctrl.person_turn(state, "...")
    assert [t.move for t in turns] == ["recovery"]
    assert turns[0].text == "Sorry, I missed that. Could you say it again?"
    assert state["consecutive_misses"] == 1
    assert state["phase"] == before_phase, "nothing was advanced; it is as if this turn never happened"


def test_two_unintelligible_turns_in_a_row_hand_off_to_a_person(bundle):
    ctrl, state = _fresh(bundle)
    ctrl.person_turn(state, "")
    tid, turns = ctrl.person_turn(state, "   ")
    assert [t.move for t in turns] == ["recovery"]
    assert turns[0].text == "I'm having trouble hearing you. Let me put you through to a person."
    assert turns[0].next == "end"
    assert state["phase"] == "ended"
    assert state["bail_out_reason"] == "communication_breakdown"


def test_an_intelligible_turn_in_between_resets_the_count(bundle):
    ctrl, state = _fresh(bundle)
    ctrl.person_turn(state, "...")
    assert state["consecutive_misses"] == 1
    ctrl.person_turn(state, "Yes.")
    assert state["consecutive_misses"] == 0
    tid, turns = ctrl.person_turn(state, "...")
    assert [t.move for t in turns] == ["recovery"]
    assert turns[0].text == "Sorry, I missed that. Could you say it again?"
    assert state["phase"] != "ended", "one miss after a settled turn is not two in a row"


def test_a_real_answer_that_does_not_fit_any_slot_is_never_a_miss(bundle):
    # this is the failure mode _on_module already handles by marking the slot "unknown" and moving
    # on (D-38/F-17); it must never be confused with "nothing intelligible came through".
    ctrl, state = _fresh(bundle)
    for line in ["Yes.", "Yes I can hear you.", "English is fine.", "No, just me.", "No, I'm fine."]:
        ctrl.person_turn(state, line)
    assert state["phase"] == "open"
    tid, turns = ctrl.person_turn(state, "I've had a cough for three weeks.")
    assert state["consecutive_misses"] == 0
    assert state["phase"] != "ended"


def test_hurry_is_acknowledged_and_the_turn_still_continues_normally(bundle):
    ctrl, state = _fresh(bundle)
    tid, turns = ctrl.person_turn(state, "Yes, but can we hurry this up, I don't have long.")
    moves = [t.move for t in turns]
    assert moves[0] == "recovery" and turns[0].text == "Of course."
    assert len(moves) > 1, "the rest of what they said is still processed, not swallowed by the acknowledgement"
    assert state["phase"] == "capability", "the affirmative in the same breath still moved consent forward"


def test_hurry_alone_with_no_other_content_still_gets_acknowledged(bundle):
    ctrl, state = _fresh(bundle)
    ctrl.person_turn(state, "Yes.")
    tid, turns = ctrl.person_turn(state, "Can we speed this up please?")
    assert turns[0].move == "recovery" and turns[0].text == "Of course."
