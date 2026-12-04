"""HAZ-2: the live guardrail on generated wording (`passes_guardrails`, consulted on every spoken
turn in `Controller._say`) previously checked only two hard-coded Python lists (STAND_DOWN,
DIAGNOSIS_WORDS). The much larger content-authored prohibited-phrase list
(`content/shared/prohibited_phrases.yaml`, the C5/HAZ-2 canonical lint source already used at
build time and by the simulation harness) was never consulted at the one point that actually
gates AI-generated speech before it reaches a patient. It now is.

Also fixes a dead check on the Azure machine-translation path: `AzureOpenAIWording.word()` only
ever reaches its `passes_guardrails(out)` call once `language != "en"` is already guaranteed true
(an earlier branch returns before that), so `out if (language != "en" or passes_guardrails(out))
else template_text` always took the first arm and never actually ran the guardrail.
"""
from app.content.schema import ContentBundle
from app.control.controller import Controller, new_state
from app.providers.wording import AzureOpenAIWording, passes_guardrails

CONSENT = {"ai_disclosure": True, "tone_adaptation": True, "summary_to_clinician": True}

# "at least" is in content/shared/prohibited_phrases.yaml but in neither STAND_DOWN nor
# DIAGNOSIS_WORDS, so it only trips the guardrail once the content-authored list is checked.
CONTENT_ONLY_PHRASE = "At least you don't have a fever."


def test_content_only_phrase_passes_without_the_prohibited_list():
    assert passes_guardrails(CONTENT_ONLY_PHRASE) is True


def test_content_only_phrase_fails_once_the_prohibited_list_is_checked(bundle: ContentBundle):
    assert passes_guardrails(CONTENT_ONLY_PHRASE, bundle.prohibited) is False


def test_stand_down_and_diagnosis_words_still_fail_regardless(bundle: ContentBundle):
    assert passes_guardrails("Don't worry, it's probably nothing.", bundle.prohibited) is False
    assert passes_guardrails("That sounds like a heart attack.", bundle.prohibited) is False


class _FakeWordingThatTripsTheContentList:
    def word(self, template_text: str, *, register: str, language: str, intent: str) -> str:
        return CONTENT_ONLY_PHRASE


def test_say_falls_back_to_the_stored_template_on_a_content_list_hit(bundle):
    ctrl = Controller(bundle, wording=_FakeWordingThatTripsTheContentList())
    state = new_state("ed", "en", CONSENT)
    state["phase"] = "module"
    turn = ctrl._say(state, "Can you tell me more about that?", "ask")
    assert turn.text == "Can you tell me more about that?"
    assert turn.text != CONTENT_ONLY_PHRASE


def test_azure_translation_falls_back_on_a_guardrail_hit(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.invalid")
    monkeypatch.setenv("AZURE_OPENAI_KEY", "fake-key")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT_PERSONA", "fake-deployment")
    monkeypatch.setenv("ALLOW_MACHINE_TRANSLATION", "true")

    class _FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": "Don't worry, it's probably nothing."}}]}

    def _fake_post(url, headers=None, json=None, timeout=None):
        return _FakeResponse()

    import httpx

    monkeypatch.setattr(httpx, "post", _fake_post)
    wording = AzureOpenAIWording()
    out = wording.word("Can you tell me more?", register="patient", language="vi", intent="ask")
    # before the fix, this returned the ungated translation; the guardrail now actually runs
    assert out == "Can you tell me more?"


def test_azure_translation_passes_through_a_clean_translation(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.invalid")
    monkeypatch.setenv("AZURE_OPENAI_KEY", "fake-key")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT_PERSONA", "fake-deployment")
    monkeypatch.setenv("ALLOW_MACHINE_TRANSLATION", "true")

    class _FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": "Pouvez-vous m'en dire plus?"}}]}

    def _fake_post(url, headers=None, json=None, timeout=None):
        return _FakeResponse()

    import httpx

    monkeypatch.setattr(httpx, "post", _fake_post)
    wording = AzureOpenAIWording()
    out = wording.word("Can you tell me more?", register="patient", language="fr", intent="ask")
    assert out == "Pouvez-vous m'en dire plus?"
