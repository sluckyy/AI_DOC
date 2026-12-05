# 08. Build Specification traceability

Status: **Living**. Maps every requirement in the product owner's Build
Specification (`reference/build_specification_2026-09-23.md`) to the phase 1
slice on `feature/phase-1-vertical-slice`. States: **Met**, **Partial**,
**Not yet**, **Blocked** (waiting on a gate or decision), **Conflict**.

## Invariants

| Invariant | State | Where |
| --- | --- | --- |
| 1 No assertion without a span | Met for the slice | Narrative generated from slots only; every slot carries `turn_id`; `answer_clinician_question` says "I didn't ask" |
| 2 Never reassures | Met | Guard rails in wording (`STAND_DOWN`), deflection script, transcript test P11 |
| 3 Never names a diagnosis | Met | `DIAGNOSIS_WORDS` guard, prompt-regression list, handover has no diagnosis field the agent can fill |
| 4 Collect components, assemble nothing | Met by omission | No instrument scoring exists; D-41 keeps it that way |
| 5 Negatives not uniform | Met | `negative_reporting` per slot; no global summary phrase in the handover |
| 6 Escalation never silent or deferred | Partial | Immediate fires on the slot write; acknowledgement endpoint added; timed further escalation not built |
| 7 Original language preserved | Partial | Language recorded; verbatim stored as spoken; translation marking only when the Azure wording provider is used |

## Functional

| Req | State | Notes |
| --- | --- | --- |
| F-1, F-2 | Met | Disclosure script per setting; decline at any turn ends with the bail-out script; the UI offers "ask for a person" through the same route |
| F-3 | Met | `Controller.CAPABILITY_STEPS` (hearing, language, present, wellbeing): hearing difficulty bails out immediately; the wellbeing gate's `WELLBEING_SEVERE` (intoxication, significant cognitive impairment, acute distress) also bails out, per D-43/D-65 |
| F-4 | Met | The collateral interview route is built (D-65): a communication-barrier wellbeing answer switches `state["informant"]` to `collateral` when someone is present, relabelling every subsequent slot `source: "collateral"` and the handover with a `COLLATERAL HISTORY` banner |
| F-5 | Met | `call_back_window_s` (parameter, default 1800s); `POST /conversations/{cid}/resume` restores the saved phase and re-asks whatever was pending, speaking the already-authored `phrasings.recovery.resume` line, inside the window; refused once the window has closed or when the interview had already ended for a different reason before the line dropped (D-72) |
| F-6, F-7 | Met | Open phase allows facilitators and invitations only; four invitation variants |
| F-8 | Conflict | Spec says two consecutive empty prompts; Framework Specification P13 says three. Now a parameter `saturation_invitations` (default 3). Owner to settle (D-48) |
| F-9 | Met | `transition_log` records new symptoms and the pulling phrasing; `invitations_used` gives position |
| F-10 | Met | Any trigger term routes to its module regardless of framing |
| F-11 | Met | YAML modules; the content model differs in field names from the spec's sketch but carries every field (see D-32) |
| F-12 | Partial | Generic module uses six of the eleven domains; chest pain has its own grounded set |
| F-13 | Met | No branching on inference; rules are booleans over filled slots |
| F-14 | Met | Clock time captured verbatim; `describe_interval` (`clock.py`) computes the interval and the controller reads it back for confirmation (`move: confirm_time`); C9 enforces at build time that every `absolute_time` slot is a `clock_time` with `confirm: true` |
| F-15 | Partial | `content/modules/stroke_cluster.yaml` is built and loads (`grounded`, simulation only); clinical sign-off still pending, so `CONTENT_MODE=clinical` won't load it yet |
| F-16 | Met | `gate.anticoagulant` (`content/shared/gating.yaml`) asks blood thinners by name with a packet check at point of need, prefilled from `ctx.medications.anticoagulant` and five module-level mentions when already named |
| F-17 | Met | `content/closing/10_medications.yaml`: 12 slots, category sweep plus per-medicine detail, allergies, high-risk classes, read back per N-10/D-69; `md.list`/`md.allergies` correctly record the unknown third state rather than the literal "not sure" text as a value (D-74) |
| F-18 to F-20 | Met | Per-item delegated observations (glass test, rhythm tap, pitting, vomit colour) are authored in the relevant modules; C6 (`app/content/checks.py`, `DELEGATED_DENYLIST`) fails the build on any phrasing that asks the patient to move their neck, walk, balance or loosen a cast or dressing (F-20) |
| F-21, F-23 | Met by omission | Nothing scored; no screeners in the slice |
| F-22 | Blocked | D-41 |
| F-24 | Met | See invariant 1 |
| F-25 | Met | "Not asked:" line and `state: not_asked` in the structured record |
| F-26 | Partial | Two of the three classes (`explicit`, `omit`); "reported as reassuring" is deliberately absent until a presentation authorises it |
| F-27 | Met | Nothing in the handover can hold a diagnosis, probability, severity or tier beyond the alert tier |
| F-28 | Partial | Prose, structured, transcript layers exist; age and sex now travel in handover metadata when prefilled; not yet attached per finding |
| F-29 | Met | Slots and verbatim only |
| F-30 | Met | Parameters register versioned; active values in handover metadata |
| F-31 to F-33 | Partial | Language plumbed and stated in the handover; per-language authored phrasings not written; machine translation flagged as unvalidated when used |
| F-34 | Partial | `is_simulation` marks the record "research, not for clinical use"; no separate storage |
| F-35 | Partial | Phrasing yields, saturation, alert timestamps, ASR confidence stored; per-turn latency not yet measured |
| F-36 | Met | `Slot.disclosure_group` (substance, sexual, continence, risk) on every structured-record entry; `metadata.disclosure_groups` rolls each group up to filled/unknown/not_asked counts (D-70) |

## Safety

| Req | State | Notes |
| --- | --- | --- |
| S-1 | Met | Rules and tiers in YAML; routes in the parameters register |
| S-2 | Met | Rules evaluated after every slot write; immediate interrupts |
| S-3 | Met | Verbatim, rule id, timestamp, turn id, clock times |
| S-4 | Partial | `POST /alerts/{id}/acknowledge` and the overdue feed (`alert_acknowledgement_timeout_s`) built, with acknowledgement on the clinician page; the further escalation target when overdue is an owner call (09 brief) |
| S-5 | Met | Nothing lowers a tier; rules are monotonic |
| S-6 | Partial | Live transfer to the duty GP built (`POST /conversations/{id}/transfer`, ACS provider with fake fallback); same-day asks for an urgent appointment today; wording awaits EM review; the no-human case is the practice's routing, recorded in D-42 |
| S-7, S-8 | Met | See F-3, F-4 (both Met: `Controller.CAPABILITY_STEPS` bail-out and the collateral-interview switch); this row was never updated after those two were fixed |
| S-9 | Blocked | Mental health section disabled until sign-off |
| S-10 | Partial | `content/modules/trauma_head_injury.yaml`'s `rf.major_trauma` (`fires_when: tr.major_trauma == 'major'`, tier `immediate`, no further questioning) is a verbatim implementation, reachable from broad trigger terms (car accident, crash, injury), not just head injury; `status: grounded`, `reviewed: false`, so it loads in simulation only until clinical sign-off (same situation as F-15/HAZ-1) |
| HAZ-1 | Partial | Mitigations F-24, F-29, F-17 built; F-15 built but not yet clinically reviewed (`stroke_cluster.yaml`, `grounded`); adversarial test set not written |
| HAZ-2 | Partial | Per-slot policy built; `passes_guardrails` (consulted on every spoken turn in `Controller._say`) now also checks the full content-authored prohibited-phrase list (`content/shared/prohibited_phrases.yaml`, the same C5 lint source), not just the two hard-coded stand-down/diagnosis lists; the Azure machine-translation path's own guardrail call was dead code (an always-true `or` condition skipped it) and is now fixed too. Still only linted after the fact against the negatives table, not enforced live, for invariant 5's per-presentation negatives policy |
| HAZ-3 | Partial | Acknowledgement exists; timer, fault injection and N-22 stop-on-channel-loss not built |
| HAZ-4 | Met | Handover states not-asked and the module's gaps ("no ECG and no troponin") |
| HAZ-5 | Met by omission | |
| HAZ-6 | Not yet | Per-cohort ASR study is a Stage B prerequisite |
| HAZ-7 | Partial | No confidentiality claims are made; scripted governance answer not written. Measuring disclosure rates (the mitigation's other half) is now possible per-group via F-36/D-70, but nothing yet compares the AI-recorded rate against a non-recorded baseline |
| HAZ-8 | Met | `reviewed` flag per module; `REQUIRE_REVIEWED_CONTENT=true` refuses to start on unreviewed content; versions in every handover |
| S-11 | Met | Consent recorded with timestamp at start |
| S-12 | Met | No claims made; deflection only |
| S-13, S-14 | Blocked / Partial | S-13 with the mental health reviewer; S-14: an alert never clears on a dropped call (it stays until acknowledged) but no call-back is placed, pending the owner's call (09 brief) |
| S-15 | Partial | Tests exist for HAZ-1 provenance, HAZ-2 (`test_wording_guardrails.py`), HAZ-4 and HAZ-8; not for every hazard |
| S-16 | Met by policy | Mental health section disabled in content |
| S-17 | Not yet | Evaluation harness |

## Non-functional

| Req | State | Notes |
| --- | --- | --- |
| N-1 | Met | Browser barge-in, except during alert turns |
| N-2 | Not measured | Browser pipeline; p90 to be measured on the Azure path |
| N-3 | Met | `silence_end_of_turn_ms` and `silence_end_of_turn_ms_by_register` are deployment parameters (`content/parameters/sa_health_regional.yaml`, `schema.py`), longer for the older register, driving Azure's segmentation and end-silence timeouts in the browser (D-61) |
| N-4 | Met | Re-ask with the second phrasing; the record marks `reask` |
| N-5 | Met | No truncation |
| N-6 | Not yet | Web only; no telephony |
| N-7, N-8 | Not yet | ASR study |
| N-9 | Met | `asr_confidence` per person turn |
| N-10 | Met | Numbers and times: every `confirm_time` interval is read back (F-14/C9). Drug names: `read_back: true` now set on the medications closing section's three plain drug-name slots (`md.list`, `md.allergies`, `md.high_risk`, D-69); `md.per_medicine`'s per-item dose/frequency is `repeat_over` and not yet reached by the read-back mechanism |
| N-11 | Met | Six languages configured (D-29) |
| N-12, N-13 | Partial | Language recorded; no translated screeners exist yet |
| N-14 | Blocked | Owner decision |
| N-15, N-16 | Blocked | Site integration targets |
| N-17 | Met | Content, parameters, model provider, language and consent timestamp in handover metadata |
| N-18 | Met by design | No identity resolution in the agent |
| N-19 | Blocked | Owner decision |
| N-20, N-21 | Met | Bail-out and alert-stopped interviews produce a handover marked partial with where and why |
| N-22 | Not yet | Alert channel health gate |
| N-23 | Assumed | Australia East throughout |
| N-24 | Partial | TLS by platform; retention per artefact [TBC] |
| N-25 | Met | Audit events for handover, coding document and questions |
| N-26 | Blocked | Owner decision; the slice keeps no audio unless Azure TTS caches it |
| N-27 | Partial | `is_simulation` flag; separate consent basis not modelled |
| N-28 | Partial | Provider and deployment names recorded; model version pin depends on the Azure deployment |
| N-29 | Met | CI runs checks and tests on every change |
| N-30 | Met | Stored questions are delivered verbatim; the Azure wording provider is now limited to non-English translation and marks its output unvalidated |
| N-31 | Met | Alert wording is templated |
| N-32 to N-34 | Partial | Telemetry stored in state; no dashboards |
| N-35, N-36 | Blocked / Not yet | Owner decision; cost events not yet recorded |


## Tabs 5 to 7 (added to the Build Specification on 2026-09-23)

| Item | Status | Where |
| --- | --- | --- |
| Dialogue pack 1 to 3, 9, 13 | Met | `content/phrasings/invitations.yaml` carries the lines under the pack's ids; OP ids frozen in `content/shared/frozen_ids.yaml` (C2); P5 conflicts held as D-54 |
| Dialogue pack 14 recovery lines | Partial | `content/phrasings/invitations.yaml`'s `phrasings.recovery` carried every line, but only "resume" was ever spoken by any code path before D-72/D-73; "missed"/"missed_again" (an unintelligible turn, then two in a row handing off to a person) and "hurry" are now wired too (D-73). "Interrupted mid-question" is N-1 (Met, separately). "Distressed: take your time, then reassess against S-7" is not built - it would mean re-running the wellbeing assessment mid-interview from ongoing tone classification, not just at the capability check, and touches the same not-yet-clinically-reviewed ground as the wellbeing gate itself (D-65) |
| Dialogue pack 2 capability check | Met | Controller `capability` phase; hearing difficulty bails out; language offer switches the interview language (D-58) |
| Dialogue pack 4 domain stems | Partial | The generic module uses the eleven-domain stems; presentation modules keep the library's row-specific wording |
| Dialogue pack 5 absolute time | Met | Clock-time slots are asked explicitly, never lifted from the narrative; the computed interval is read back and confirmed; C9 enforces `confirm: true` |
| Dialogue pack 6 medications | Met | Category-prompted inventory and a per-medicine loop in `content/closing/10_medications.yaml` (D-38); blood thinners by name with the packet check in `gate.anticoagulant`; allergies as reaction, timing and type; the GP call ends by asking the patient to bring their medicines |
| N-1 barge-in, N-3 endpointing, N-9 per-utterance confidence | Met | Azure recognition in the browser (D-61): segmentation silence from `silence_end_of_turn_ms` and `silence_end_of_turn_ms_by_register`; confidence and n-best stored per turn (`Turn.asr`), summarised in the handover metadata and narrative, low-confidence turns listed against `asr_low_confidence_threshold` |
| N-8 per-cohort ASR accuracy | Partial | Confidence is recorded per utterance and per language; cohort reporting needs the study's cohort labels and a reference transcript |
| Lifecycle: closing sections (F-1 table) | Met | Systems review, medicines, past history (five routes and a lay-anchored sweep), family history (three states, thresholds named), function and situation (inputs, never a score; per-item pass-on consent), social (contextual probe, occupation, AUDIT-C verbatim) as `kind: closing` modules (D-59, D-60) |
| Dialogue pack 7 delegated observations | Partial | Slots marked `delegated_observation`; the glass test and lighter-area prompt in the rash and child modules; F-18 "what they did" capture is verbatim only |
| Dialogue pack 8 hard questions | Met | Stigmatised slots with preambles; pregnancy gate; knuckle question keyed on location |
| Dialogue pack 10 mental health | Blocked | `enabled: false`, status blocked; never loads (D-52) |
| Dialogue pack 11 escalation lines | Partial | ED and same-day lines as in the pack; GP immediate line pending EM sign-off (D-42) |
| Dialogue pack 12 prohibited phrasings | Met | `content/shared/prohibited_phrases.yaml`; C5 lints authored content; the runtime guardrail and the simulation harness lint generated speech and the handover |
| Authoring guide A9 review status | Met | D-56; `CONTENT_MODE` |
| Validation suite C1 to C13 | Partial | C1 (Pydantic schema), C2, C3, C5, C6, C7, C9, C10, C11, C12 built; C4 branch purity holds structurally (rules reference slot values only); C8 negatives policy is per slot (`negative_reporting`), not per presentation; C13 `CONTENT_VERSION` in every handover. C11/C12 (2026-10-04) caught one real bug on first run: `ctx.medications.anticoagulant` gated on a module named `trauma`, which has never existed (the real module is `trauma_head_injury`) — fixed alongside the checks |
| Simulated case pack | Partial | `content/simulation/cases.yaml`; automated scripted runs under `backend/tests/simulation`; C-16 speech criteria and C-19 need actors and sign-off |
