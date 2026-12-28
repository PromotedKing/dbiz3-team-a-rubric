<!-- DBIZ3-SNAPSHOT source=specs/spec-BOT.md sha256=5cbd27b57a5ef1fc6c89a5ae6e8ee2255e73ad0373208fd2414a5b387b3c967a taken=2026-12-28T17:22Z -->
<!-- Read-only copy for Spec Kit. Do not edit here. Edit specs/spec-BOT.md, then run:
     uv run tools/start_feature.py --refresh -->

# Spec Document: AI Chatbot L1 Support

| Field | Value |
|---|---|
| Module ID | `BOT` |
| Module name | AI Chatbot L1 Support |
| Spec version | v1.28.0 (29/12/2026: FR-006, FR-010, FR-011, §10 Q2, Q12, Q16 — the faults found by asking the hosted chatbot 119 questions: missed danger words, her baby's weight and scan findings, made-up opening hours, the caffeine figure — D-225 proposed, Sang) — v1.27.0 (28/12/2026: FR-016, BR-008, §10 Q22 — the knowledge base holds more than 100 source pages, Vietnamese and international — D-224 proposed, Sang) — v1.26.2 (28/12/2026: the note under BR-001 about phone calls is taken out, no call is sent to the AI service — D-219 withdrawn, Sang) — v1.26.1 (27/12/2026: note under BR-001 — the clinical web sends the masked words of a phone call to the same AI service, never through the chatbot; D-219 proposed, Sang) — v1.26.0 (27/12/2026: the hotline shows the hospital's public obstetrics line instead of "1900 xxxx" — D-216 proposed; the hospital to confirm, Q8 stays open) — v1.25.0 (22/12/2026: FR-006, FR-011, §10 Q2 and Q12 — her own readings get the nurse offer, the danger list covers every urgent symptom of the report — D-178 proposed) — v1.24.0 (22/12/2026: D-172 proposed — more word orders in the provisional danger list, §5.3 E-5 and E-6) — v1.23.0 (21/12/2026: BOT owner decisions — D-154 who follows the mood (Q21), D-155 keyword lists from CDC and NHS (Q2, Q20), D-156 the week table from the NHS antenatal schedule (Q23)) — v1.22.0 (21/12/2026: D-153 — the mother must agree before the care team sees her mood: new FR-018, FR-015, §10 Q21 partly decided by the BOT owner) — v1.21.0 (21/12/2026: D-151, D-152 proposed — companion phases 2 and 3: FR-015 the mood of 14 days on the case page, FR-014 next steps after a talk, new FR-017 the "This week" card, BR-007 the talk check holds a named mental illness, §10 Q21, new Q23) — v1.20.1 (21/12/2026: D-149 proposed — §10 Q2 and Q20: wishes to die or to disappear and spotting in everyday words join the provisional danger list, violence and coercion at home the distress markers, her own sleep the companion talk; D-150 proposed — FR-015 is a daily check-in shared with the Home and Diary mood, §1, §10 Q21) — v1.20.0 (19/12/2026, written 09/12/2026: D-116 – D-118 proposed — the chatbot as a companion: next steps FR-014, talk FR-013 and BR-007, danger clusters, distress and low mood to the nurse, weekly check-in FR-015; §10 Q20, Q21) — v1.19.1 (17/12/2026: D-121 proposed — §10 Q2 danger list widened, Q11 repeat rule narrowed; QA report BUG-05, BUG-06) — v1.19.0 (17/12/2026: D-119 proposed — FR-016 a sourced knowledge base for general answers, E-3 widened to the matching entry, BR-008, US-1 scenario 5, two edge cases, the Chat Message `source` key, §7.3 S-034 source line, SC-003, an assumption, a note on Q5, §10 Q22, traceability; review of 17/12/2026, items 17 – 20) — v1.18.0 (29/11/2026: D-112 proposed — requests for the nurse, "ko" for "không", a follow-up after a general answer) — v1.17.1 (26/11/2026: D-111 — a first suggestion chip "What can the chatbot do?" opens the guide) — v1.17.0 (26/11/2026: D-111 proposed — "/help" and "what can you do?" get a fixed guide with tappable example questions) — v1.16.0 (17/11/2026: D-101 proposed — the danger flag stored on the question; everyday illnesses and medicine decisions go to the nurse offer) — v1.15.0 (16/11/2026: D-95 proposed — small talk, follow-up questions, hospital information; §10 Q19) — v1.14.0 (16/11/2026: D-94 proposed — FR-012 reads the profile, the doctor's note and ultrasound, metric statistics, diary, messages to the baby, staff replies and report count instead of pointing to the screen) — v1.13.0 (15/11/2026: D-93 proposed — distress and requests for the nurse go to the nurse offer, self-harm is a danger sign, fetal measures and pointers in FR-012) — v1.12.0 (15/11/2026: §10 Q18 decided by the BOT owner — D-92 general questions about a danger sign, proposed, SME to confirm) — v1.11.0 (15/11/2026: §10 Q11 and Q15 decided by the BOT owner — D-90 one case per question, D-91 denied danger signs, both proposed, SME to confirm) — v1.10.0 (15/11/2026: FR-012 data lookup inside the app, BR-006, note in BR-002 — D-89 proposed; §10 Q16 output check, Q17 lookup scope) — v1.9.0 (07/11/2026: v1.0.0 app and hosting — Session 11 EARS lines (§5.3), D-83/D-84 provider, Q10 and Q14 answered) — v1.8.0 (14/10/2026: PRD alignment — D-76 Google AI Studio, pregnancy-only scope with polite decline FR-010, danger-phrase notice FR-011, BR-005) — v1.7.2 (30/09/2026: data-model review decisions applied — DM-11, DM-36, DM-40; review 29/09/2026: BOT-01 – BOT-05, X-01, X-03, X-07 / DM-25 data types) |
| Author (team member) | Sang (drafted 16/09/2026) — diagrams checked node by node by Chi, 17/09/2026 (verifier ≠ converter) |
| Date | 19/12/2026 |
| Status | Draft |
| Approved by (Client role) | *pending* |
| DBIZ2 source | Function List rows `F-140`–`F-144` (5 rows); Screens `S-031`–`S-034`, `S-037` |

---

## 1. Purpose and scope (mandatory)

This module lets a mother ask common maternity questions and get an immediate, first-line answer, reducing her reliance on unverified online sources — and, when a question touches her personal health or matches a risk keyword, hands the conversation off to the same clinical queue used for record-based alerts rather than answering it directly.

**In scope**

- Receiving and processing the mother's **text** input (BOT-01: no voice input in the MVP).
- Generating and returning an AI-based response for general maternity questions.
- Maintaining conversation context across turns — limited to the earlier questions / answers of the conversation and the gestational week; **never** any medical-record data (BR-001, D-67).
- Logging AI-generated responses for monitoring/auditing.
- Showing a "typing" indicator while a response is generated.
- Recognizing when a question is tied to a personal health condition or a risk keyword (FR-006) and, in that case, not answering directly but offering to hand the question to a nurse (FR-007); a case is opened in the Nurse/Doctor queue only if the mother agrees ("Connect to nurse", FR-008 — shared mechanism with `ALR`/`CLI`; D-34); if she declines, the hotline number is shown (FR-009).
- Showing the disclaimer "The chatbot provides general reference information only and does not replace your doctor's advice" (BR-004).
- Keeping the chatbot to pregnancy, prenatal care, nutrition and postpartum wellness; any other question gets a polite decline and no case (FR-010, BR-005, D-76).
- For a question matching a danger phrase (D-47), stopping general advice and showing the notice "Signs that need medical attention" above the nurse hand-off offer and the hotline (FR-011, D-76).
- *(v1.19.0, D-119 proposed:)* Answering general questions from a small knowledge base whose every entry names a public medical source, and showing that source under the answer (FR-016). What the model is, what it knows and where it stops: `docs/build/chatbot-model-card.md`.
- *(v1.20.0, D-116 – D-118 proposed:)* Listening when the mother shares how she feels or her everyday life in pregnancy, as a companion that stays an AI assistant (FR-013, BR-007); suggesting next steps — report a reading, book a check-up (FR-014); a one-tap check-in, daily since 20/12/2026 and shared with the mood chosen on Home and in Diary (FR-015, D-150). Distress, violence, ending the pregnancy and low mood on several days still go to the nurse offer; signs named together, also across her messages of the last 48 hours, get the medical-attention notice.

**Out of scope**

- Voice input (BOT-01).
- Rating an answer ("Was this answer helpful? Yes / No", S-037) — **Could, not built in the MVP** (BOT-02): MVP v8 does not mention it and no FR or entity stores it.
- The Knowledge Library / Knowledge Base search and article catalog (`F-145`–`F-148`) — the Session 4 assignment document excludes this range from the specced modules (see `docs/decisions.md`, "Module scope and key corrections"); not this module's concern either way. *(D-119:)* FR-016 is not that library: it adds no catalog, no article screen and no search; it only grounds the chatbot's own answers and names their source.
- The nurse/doctor-side handling of an escalated chatbot case once handed off — that is `CLI`'s responsibility.
- Any medical diagnosis or personalized clinical advice — MVP v8 states the chatbot's system prompt "restricts the chatbot to general maternity knowledge and blocks personal diagnosis."

**Depends on**

- `ALR`/`CLI` to receive and triage a chatbot-initiated escalation case (queue S-061, case source "Chatbot").
- `ACC` for the logged-in identity and light profile context (e.g., gestational week) passed to the chatbot.

## 2. Actors (mandatory)

| Actor | Role in this module | Where it comes from |
|---|---|---|
| User (Mom) | Primary | Function List `Actor` column (`F-140`) |
| System (AI Chatbot Service) | Secondary | Function List `Actor` column (`F-141`–`F-143`) |
| App | Secondary | Function List `Actor` column (`F-144`, typing indicator) |
| Nurse | Secondary (receives an escalated case) | DBIZ2 sequence diagrams Figure 6, Figure 18 |

## 3. User scenarios and acceptance criteria (mandatory)

### US-1 (P1): Ask a common maternity question

**Journey.** As a `Mom`, I want to `ask the chatbot a general question`, so that `I get a quick, trustworthy answer instead of searching the internet`.

**Acceptance scenarios**

1. **Given** the chatbot screen is open, **When** the mother sends a general maternity question, **Then** the system displays a typing indicator and then an AI-generated answer.
2. *(Removed — BOT-02: rating an answer is Could, not in the MVP. The "Was this answer helpful? Yes / No" buttons are not built.)*
3. **Given** the chatbot screen is open or an answer is shown, **When** the mother looks at it, **Then** the disclaimer "reference information, does not replace your doctor's advice" is always visible (BR-004).
4. **Given** the chatbot screen is open, **When** the mother asks a question outside pregnancy, prenatal care, nutrition and postpartum wellness (for example about a car or a tax form), **Then** the chatbot politely declines and invites a pregnancy question; no case and no hand-off offer (FR-010, BR-005). `[NEEDS CLARIFICATION: decline wording — §10 Q13]`
5. *(v1.19.0, D-119 proposed)* **Given** the mother asks a general question that matches a knowledge-base entry (for example "Bầu có nên uống cà phê không?"), **When** the answer is shown, **Then** it follows that entry and the line "Based on: {organisation} – {page title}" with a link to the page is shown under the disclaimer; a general question that matches no entry gets an answer without a source line (FR-016, BR-008).

### US-2 (P1): Get routed to a human when it matters

**Journey.** As a `Mom`, I want to `have a personal-health or urgent-sounding question routed to a real person`, so that `I don't get an unsafe or generic answer to something that actually needs clinical judgment`.

**Acceptance scenarios**

1. **Given** the mother asks a question about her own health or one containing a risk keyword, **When** the chatbot evaluates the message (FR-006), **Then** the chatbot does not answer directly but says "This needs a proper consultation. It will be sent to a nurse if you agree", with the buttons "Connect to nurse" / "No, thanks" and the line "If you have any emergency signs, call 1900 xxxx."; **no case is created** at this step (FR-007, BR-002, D-34).
2. **Given** the nurse hand-off bubble is shown, **When** the mother taps "Connect to nurse", **Then** the system records the choice and creates a case in the S-061 queue (source "Chatbot", status "Not viewed" — FR-008, `spec-ALR.md` FR-021) and shows "Sent to a nurse"; the mother follows the case on S-029 "My reports" → S-026 (D-34).
3. **Given** the nurse hand-off bubble is shown, **When** the mother taps "No, thanks", **Then** the system records the choice, no case is created and the hotline number (Q8) is shown (FR-009, D-34).
4. **Given** the mother's question matches a danger phrase (D-47, e.g. bleeding, severe abdominal pain, no fetal movement, waters breaking, blurred vision / dizziness), **When** the chatbot evaluates it, **Then** no general advice is given and the hand-off bubble starts with the notice "Signs that need medical attention", followed by "Connect to nurse" / "No, thanks" and the hotline line (FR-011, D-76). The notice never uses the word "Alert" (D-22).

### Edge cases

- What happens when the AI service is unavailable or times out? — The S-034 wireframe shows the shared error component + "Retry" (D-27). Error message text and timeout `[NEEDS CLARIFICATION]`.
- What happens when the mother asks a question that is ambiguous between "general" and "personal health" (borderline classification)? — `[NEEDS CLARIFICATION: the classification mechanism itself is not detailed beyond "risk keywords" in MVP v8 — §10 Q12]`.
- What happens when the same risk-keyword question is asked repeatedly? — `[NEEDS CLARIFICATION: not addressed]`.
- The mother taps "No, thanks" in the nurse hand-off bubble — no case is created; the hotline number is shown (D-34).
- *(D-119)* A general question matches no knowledge-base entry — with an LLM key the model answers from its general training, without a source line; without a key the app's general line is shown. A question that matches an entry but also a symptom or danger word never reaches the entry (FR-006 runs first, BR-002).
- *(D-119)* The output check (§10 Q16) holds an answer that followed an entry — the held-answer text is shown and no source line, so a source never stands under a text it did not support.

## 4. Flows (mandatory)

### 4.1 Usage flow

Textualized from DBIZ2's "Chat box" Mom usage flow (`docs/architecture/usage-flow.md`), covering only the chatbot-answer branch (the Knowledge Base branch belongs to the out-of-scope `KNOWLEDGE` module).

```mermaid
flowchart TD
    S(["Start"]) --> LH["Land Home Page"] --> OC["Open Chatbot"] --> SQ["Send question"]
    SQ --> KB{"Is question in Knowledge Base?"}
    KB -- No --> RCR["Receive chatbot reply"] --> RR["Rate Response"] --> E(["End"])
```

*The DBIZ2 node "Rate Response" is kept verbatim; in the MVP rating is not built (BOT-02).*

### 4.2 Sequence for the main flow

Textualized from DBIZ2 `Schematic2`, Figure 18 (image50.png, "Consult AI Chatbot") and Figure 6 (image44.png, "Triage Patient Request"). Both diagrams draw a version of the same chatbot-to-clinical escalation idea at different levels of detail; both are reproduced in full here rather than merged into one invented composite (see §10 Q1).

#### Figure 18 — Consult AI Chatbot

```mermaid
sequenceDiagram
    actor Mom as Pregnant Mom
    participant App as Mobile App
    participant Bot as AI Chatbot Service
    participant API as Backend API
    participant CWN as ClinicianWebUI (Nurse session)

    Note over Mom: User asks a question
    Mom->>App: Send message
    App->>Bot: Forward payload to AI
    Note over Bot: Analyzing Intent & Risk...
    Bot->>Bot: Evaluate Risk Logic
    alt LOW RISK (Safe)
        Bot-->>App: Return Answer
        App-->>Mom: Display AI Response
    else HIGH RISK (Danger)
        Note over Bot: Danger Detected!
        Bot-->>App: Return Status: ESCALATE
        App->>API: Request Handover
        API->>CWN: Alert Nurse
        CWN-->>API: Nurse Accepts
        API-->>App: Handover Complete
        App-->>Mom: Connecting to Nurse...
    end
```

Matches the MVP v8 escalation mechanism ("Questions tied to a personal health condition, or matching risk keywords, are not answered directly - instead the chatbot offers to pass the question to a nurse and, only if the mother agrees ("Connect to nurse"), opens a case in the same Nurse/Doctor queue") only partially: this diagram shows a direct "Alert Nurse" push rather than visibly creating an alert-queue entry, and Figure 6 below draws a materially different, richer version of the same handoff idea. The wireframe (S-034, S-061) places the case in the S-061 queue (source "Chatbot", status "Not viewed") and adds a step where the mother chooses "Connect to nurse" before the hand-off — this step is not in Figure 18. Per D-34 and MVP v8, "Request Handover" happens only after the mother taps "Connect to nurse"; the DBIZ2 flow and message labels are reproduced unchanged (only the "Nurse" lifeline is replaced by `ClinicianWebUI (Nurse session)` — see the note after Figure 6).

#### Figure 6 — Triage Patient Request

```mermaid
sequenceDiagram
    actor Mom as Pregnant Mom (User)
    participant Bot as AI Chatbot
    participant SYS as System
    participant CWN as ClinicianWebUI (Nurse session)
    participant NGW as NotificationGateway
    participant CWD as ClinicianWebUI (Doctor session)

    Note over Mom,CWD: SCENARIO: PATIENT INITIATES QUERY (E.G., ABDOMINAL PAIN)
    Mom->>Bot: Chat: "I feel dull lower abdominal pain"
    Bot->>Bot: Analyze Intent (NLP/Keywords)
    alt CASE A: Common FAQ (Low Risk)
        Bot-->>Mom: Auto-reply: "Please rest and monitor..."
    else CASE B: Unknown Symptom / Human Agent Requested
        Bot->>SYS: Create Support Ticket (Priority: Medium)
        SYS->>CWN: Notify: "New clinical inquiry requiring support"
        CWN->>SYS: Claim Ticket
        CWN->>Mom: Chat/Call: "Nurse here. How long have you felt pain?"
        Mom-->>CWN: "About 2 hours, with some bleeding"
        Note over CWN: TRIAGE ASSESSMENT
        alt RED FLAG (Critical Symptoms)
            CWN->>SYS: Update Ticket Status: URGENT
            CWN->>NGW: ESCALATE TO DOCTOR (Urgent)
            NGW->>CWD: ESCALATE TO DOCTOR (Urgent)
            CWD->>Mom: (Video Call) Emergency Consultation
            CWD-->>SYS: Log Medical Order (Immediate Hospitalization)
            SYS-->>CWN: Log Medical Order (Immediate Hospitalization)
        else NON-URGENT (Standard Advice)
            CWN-->>Mom: Provide Home Care Instructions
            CWN->>SYS: Close Ticket (Resolved)
        end
    end
```

The symptom example ("dull lower abdominal pain," "some bleeding") is sample/demo content, not a defined MVP symptom set.

**Participants (guide §5.4 "participants must be parts of the system, not job titles").** The DBIZ2 lifelines "Nurse" (Figure 18), "Nurse (Human Triage)" and "Doctor (Specialist)" (Figure 6) are people; here they are replaced by the software they use: `ClinicianWebUI (Nurse session)` and `ClinicianWebUI (Doctor session)`. The DBIZ2 message labels are kept word for word. Added by the team (not in DBIZ2), because a message cannot go directly from one person's screen to another's: "ESCALATE TO DOCTOR (Urgent)" passes through `NotificationGateway`, and "Log Medical Order" is written to `System` and then shown to the nurse (in DBIZ2 it goes directly Doctor → Nurse). These changes were made after the diagram check of 17/09/2026 and need to be re-checked (see the completion checklist).

Materially more detailed than Figure 18's version of the same idea: this one shows the nurse-triage inner loop and a doctor video-call step Figure 18 doesn't have. Whether these are the same underlying mechanism drawn at two levels of detail, or two different features, is not resolved by the source material — see §10 Q1.

## 5. Functional requirements (mandatory)

| FR ID | DBIZ2 Subfunction ID | Requirement (system MUST ...) | Actor | Priority |
|---|---|---|---|---|
| FR-001 | F-140 | The system MUST receive and process user input for chatbot interaction via text. (DBIZ2: "text or voice"; voice is not in the MVP — BOT-01.) | User | Must |
| FR-002 | F-141 | The system MUST generate and return an AI-based response to the user based on the processed intent. | System | Must |
| FR-003 | F-142 | The system MUST store conversation context to maintain continuity in the dialogue flow. The context sent to the LLM contains **only** the earlier questions / answers of the conversation and the gestational week — never any data from the medical record (BR-001, D-67). | System | Must |
| FR-004 | F-143 | The system MUST log AI-generated responses for system monitoring, improvement, and auditing. | System | Must |
| FR-005 | F-144 | The system MUST display a visual indicator (dots/wave) to show that the chatbot is generating a response. | App | Must |
| FR-006 | — (new) | The system MUST classify each question of the mother as **general** or **needs a nurse** — tied to her own health condition, or matching a risk keyword (D-47) — and record the result in `is_risk`. A "needs a nurse" question is not answered directly. | System | Must (BOT-03, X-01) |
| FR-007 | — (new) | For a "needs a nurse" question, the system MUST show the nurse hand-off offer: "This needs a proper consultation. It will be sent to a nurse if you agree", the buttons "Connect to nurse" / "No, thanks" and the line "If you have any emergency signs, call 1900 xxxx." No case is created at this step. | System | Must (BOT-03) |
| FR-008 | — (new) | When the mother taps "Connect to nurse", the system MUST record `handoff_choice` = Connect to nurse, create a Case with `case_source` = Chatbot and status "Not viewed" through `spec-ALR.md` FR-021, and show "Sent to a nurse". *(D-90, proposed:)* when the mother already has an open Chatbot case opened from the same question, no second case is created: the choice is recorded and "Sent to a nurse" is shown. | System | Must (BOT-03, X-01) |
| FR-009 | — (new) | When the mother taps "No, thanks", the system MUST record `handoff_choice` = No thanks, create **no** case, and show the hotline number. | System | Must (BOT-03) |
| FR-010 | — (new) | The system MUST reply to a question outside pregnancy, prenatal care, nutrition and postpartum wellness with a polite decline, without a hand-off offer and without a case. The decline is stored as an ordinary Chatbot message; `is_risk` stays false. | System | Must (D-76) |
| FR-011 | — (new) | When a "needs a nurse" question matches a danger phrase (D-47), the system MUST stop general advice and show the notice "Signs that need medical attention" at the top of the FR-007 hand-off bubble. | System | Must (D-76) |
| FR-012 | — (new, D-89) | When a question only asks for the mother's own data that the sub-app already shows her — her next appointment, her latest visit, the latest value of a metric, her gestational week and due date, her unread notices, her reports being handled, the doctor's instructions — the system MUST answer it inside the app from that data, with simple arithmetic only (days until / since, the change from the previous value, counts) and a link to the screen that shows the data. The data is never sent to the LLM service (BR-001) and the answer gives no clinical judgement (BR-006). | System | Should (D-89, proposed) |
| FR-013 | — (new, D-117) | When the mother shares a feeling or her everyday life in pregnancy — worry, sadness, loneliness, tiredness, family, her body, fear of birth, a happy moment — and the message has no danger phrase, symptom, distress or request for the nurse, the system MUST answer it as a companion (BR-007): an LLM answer with the companion prompt, the same context as FR-003 and the output check, or a written sample answer without a key. Under a talk answer the system MUST say it is an AI assistant, MUST offer "I want to talk to a nurse" when the mood is low, and MUST add a word to rest after 23:00 and, after 6 talk turns in a conversation, a word to share with family. A low mood on 3 days within 14 days (talk or check-in) gets the FR-007 offer instead. Distress (crying every day, hopelessness, loss of interest), violence and ending the pregnancy get the FR-007 offer with the card "You don't have to carry this alone". Words: `keywords.json` → `companion`, `emotional_markers`. | System | Should (D-117, proposed) |
| FR-014 | — (new, D-116) | Under a nurse offer for a symptom, and under a general or talk answer whose question names a visit or a reading, the system MUST show next steps: "Report a reading" (S-024) when the question names a reading or a sign measured at home, "Book a check-up" (S-106, which hands off to TCI booking — D-88). Never under the medical-attention notice (FR-011) nor under a distress card. *(D-152, proposed)* Under a talk answer too: "Report a reading" when her message names a reading, and "Write in my diary" (S-051) after everyday life or a happy moment — never after a low mood, where the way to the nurse comes first. | System | Should (D-116, proposed) |
| FR-015 | — (D-118) | Reopen the latest conversation. On tab entry only, ask "How are you feeling today?" with the five diary moods unless the mother has selected a mood today on Home, in Diary or Chat. A chat tap records a message and fixed reply without the LLM. Worried counts as a low day for FR-013. *(D-151, proposed)* The nurse and the doctor see the mood tags she chose in the last 14 days on the case page (S-064 / S-064D) — *(D-153)* only when she shares them (FR-018), and *(D-154)* only for the nurse who takes the case, the head nurse and her doctor: one square per day and the number of Worried days; never the diary text; it is not a screening result. The Home mood card is the daily reminder; no notification is sent. | System | Could |
| FR-016 | — (new, D-119) | For a general question (FR-006), the system MUST look up the knowledge base (`knowledge.json`: short Vietnamese entries, each paraphrased from one public page of a medical body, with the organisation, page title, URL and the date it was read; *(D-224, proposed:)* at least 100 different pages, from Vietnamese and international bodies) and use the best matching entry: as the answer when no LLM key is set, otherwise as a reference sent with the question that the LLM must follow and not contradict. Under the answer, S-034 MUST show "Based on: {organisation} – {page title}" with a link to the page; no source is shown when no entry matched or when the output check held the answer. An entry is never used for a danger sign, a symptom, her own health or her own data (BR-002). | System | Should (D-119, proposed) |
| FR-017 | — (new, D-152) | When the mother opens the chatbot tab, the system SHOULD show one knowledge-base entry (FR-016) chosen for her gestational week as "This week · week {n}: {topic}" with its source line: `knowledge.json` → `weekly` names the entries of each range of weeks and the week takes them in turn. Only on tab entry, never inside a conversation; no LLM; nothing from her record but the week (BR-001). | System | Could (D-152, proposed) |
| FR-018 | — (new, D-153) | The system MUST let the mother choose on her Profile (S-103) whether the nurse and the doctor may see the mood tags she chose (FR-015). It is off until she turns it on; she can turn it off at any time; each change is stored as a new Consent Record row (`mood_sharing`, the other columns copied from her latest row), so the record keeps when she chose what. The case page shows her mood only while her latest row shares it, and otherwise says she has not chosen to share it. The check-in card says who sees the mood she picks. | User | Should (D-153, proposed) |

### 5.1 Input / Output contract

| FR ID | Input field | Type | Required | Output field | Type | Notes / validation |
|---|---|---|---|---|---|---|
| FR-001 | User Text | TEXT (≤ 500 characters — D-46) | Yes | Parsed Intent (NLP) |JSON (intent label + entities)| Receive user input: the text field "Type your question…" + "Send" button, and tappable suggested questions (S-031). No voice input (BOT-01). *(D-90, proposed:)* the same question again within 5 minutes (e.g. from a second tab or device; compared without case, accents or punctuation) is not stored again: the conversation where it was sent is shown. |
| FR-002 | User Intent / Context |JSON (parsed intent + session context)| Yes | AI Text Response | TEXT | Return chatbot answer; the answer bubble carries the disclaimer (BR-004) |
| FR-003 | Current Session Data |JSON (earlier questions / answers + gestational week only)| Yes | Context DB Updated |CONFIRMATION (write acknowledgement, no payload)| Save chat context; no medical-record data (BR-001, D-67); *(D-95, proposed:)* a follow-up is read with the previous question of the same conversation: "Còn lần trước nữa?" after a metric → her latest readings; "Còn cân nặng thì sao?" → the same lookup for the other metric (period kept); "Giải thích rõ hơn" → a general question with the earlier turns, or the nurse offer after a lookup (explaining her values, BR-002); a follow-up with nothing to follow asks for the whole question; *(D-112, proposed:)* "Thế cua thì sao?" after a general answer, when the message alone is not recognised, is a general question read with the earlier turns |
| FR-004 | AI Response Data |TEXT (AI-generated response, logged)| Yes | Audit Log Entry |JSON (log record, no fixed schema specified by DBIZ2)| Log AI response |
| FR-005 | Bot Processing Signal | EVENT (no payload) | Yes | *(UI navigation target)* | — | Display typing indicator — "•••" bubble (S-033, drawn within S-034) |
| FR-006 | Chat Message (the mother's question); Risk keyword list | UUID; LIST (D-47) | Yes | is_risk | BOOLEAN | Risk keywords Pending SME (D-47, §10 Q2); borderline questions §10 Q12; *(D-178, proposed:)* a measured value of her own ("huyết áp em 170/110") is "needs a nurse" whatever the value — `keywords.json` → `own_readings`; *(D-91, proposed:)* a danger phrase denied in the same clause ("không chảy máu", "I am not bleeding") is not a danger sign — negators and fillers in `keywords.json` → `negation`; *(D-92, proposed:)* a question that names a danger sign but asks in general ("mình hỏi chung", "bà bầu bị chảy máu là dấu hiệu gì") and says nothing about the mother now is a general question — lists in `keywords.json` → `general_framing` (§10 Q18); *(D-93, proposed:)* words of worry, sadness or crying ("em lo lắng quá", "em buồn và hay khóc") and requests for the nurse ("gọi y tá cho em") are "needs a nurse"; self-harm phrases ("muốn chết", "tự tử") are danger phrases — lists `emotional_markers`, `nurse_requests`, `danger_phrases` in `keywords.json`, SME to confirm; *(D-101, proposed:)* everyday illnesses ("sổ mũi", "tiêu chảy", "đau họng") are symptom words, and a medicine, vitamin or supplement with a decision about taking it ("có nên", "được không", "quên uống", "loại nào") is "needs a nurse" — the chatbot never declines them and never lets the LLM advise; knowledge questions about them ("Paracetamol là gì?", "Bà bầu uống vitamin gì?") stay general — lists `symptom_words`, `medicine_words`, `medicine_decision` in `keywords.json`; *(D-112, proposed:)* "tôi cần y tá", "y tá ơi", "I need a nurse" are requests for the nurse (`nurse_requests`); "ko", "k", "kh" … typed for "không" are read as "không" before any list is matched (`negation` → `short_forms`), so "ko đạp" is a danger sign and "ko chảy máu" is denied; *(D-225, proposed:)* a weight or length of herself or her baby ("bé nhà em nặng 1.2kg có nhỏ không?") and a finding of her own scan ("nước ối của em ít", "em có dây rốn quấn cổ") get the nurse offer like her other values (`own_readings` → `body`, `findings`); the same topic asked in general ("dây rốn quấn cổ là gì?") stays general |
| FR-007 | Chat Message ID (is_risk = true) | UUID | Yes | *(UI: hand-off bubble on S-034)* | — | Hotline number is a placeholder (§10 Q8) |
| FR-008 | Chat Message ID; handoff_choice = Connect to nurse | UUID; ENUM | Yes | Case ID; "Sent to a nurse" | UUID; *(UI)* | Case created by `spec-ALR.md` FR-021 (`case_source` = Chatbot, `chat_message_id` set); *(D-90)* reads the open Chatbot cases of the mother to reuse the one opened from the same question |
| FR-009 | Chat Message ID; handoff_choice = No thanks | UUID; ENUM | Yes | Hotline number shown | *(UI)* | No case (D-34) |
| FR-010 | Chat Message (the mother's question) | UUID | Yes | Decline answer | TEXT (Chatbot message) | Scope of BR-005; wording §10 Q13; no new column; *(D-95, proposed:)* not declined: greetings, thanks, "who are you" and goodbyes get a fixed reply (only when nothing else is recognised); questions about the hospital's prices, packages, insurance, address, opening hours or phone number get a fixed reply pointing to the TCI app and the hotline (§10 Q19), never an LLM guess; *(D-111, proposed:)* "/help", "help", "?", "trợ giúp" or a question about what the chatbot can do ("Mình có thể hỏi những gì?", "Bạn giúp được gì?") gets a fixed guide, no LLM: general pregnancy questions, her data in the app (FR-012), the nurse offer (BR-002), what the chatbot does not do (diagnose, prescribe, book) and the hotline; S-034 shows it with tappable example questions, each answered as its group says. A danger sign, her own health or a data question in the same message is handled first; *(D-225, proposed:)* "mở cửa mấy giờ", "chủ nhật có khám không" and similar wordings are hospital questions too, and an LLM answer that still states opening hours is held by the output check (§10 Q16) |
| FR-011 | Chat Message ID (is_risk = true, danger phrase matched) | UUID | Yes | *(UI: notice "Signs that need medical attention" + hand-off bubble on S-034)* | — | Danger phrases = D-47 list, Pending SME; *(D-178, proposed:)* they cover each urgent symptom of S-025A (`ALARM_SYMPTOMS`); *(D-101, proposed:)* the result is stored when the question is classified, as `parsed_intent` = {"intent": "needs_nurse", "danger": true / false}; S-034 and the clinical web (S-061, S-064, the board) read it, and the Chatbot case reaches it through `chat_message_id` (answers PR #43 §10 Q24); rows stored before 17/11/2026 are classified again from their text; not shown for a general question about a danger sign (D-92): its answer carries the hotline line instead |
| FR-012 | Chat Message (the mother's question); her own sub-app data: TCI appointment feed, VISIT, HEALTH_METRIC_RECORD, PREGNANCY_PROFILE, NOTIFICATION, CARE_CASE, WATCH_FLAG | UUID; rows | Yes | Lookup answer; link to the screen | TEXT (Chatbot message, ≤ 500 characters); *(UI)* | Topic words and cues provisional (`keywords.json` → `app_lookups`, §10 Q17); `parsed_intent` = {"intent": "lookup", "topic": …}; `is_risk` false; no AI_RESPONSE_LOG row (not an AI answer); a lookup that also asks what the value means goes to FR-007; *(D-93, proposed:)* also the baby's measures from the latest visit (not her weight); and, so that the LLM never guesses, a pointer to the screen ("The chatbot cannot read this for you yet…" + link) for her own data it cannot read yet (medical record, the doctor's conclusion and note, ultrasound result, trends, diary, family messages, staff replies, report count) and for requests to act for her (book / change / cancel an appointment, send a report, write a diary entry, set reminders); *(D-94, proposed:)* the pointers for data the sub-app already shows her become answers read from it — profile (S-103: record number, record link, due date, height), the latest visit's doctor's note and the latest ultrasound measures (visit day screen), metric statistics for the period asked (S-025: readings, average / lowest / highest, weight change), diary entries (timeline), messages to the baby (S-105), the latest staff reply (Màn 10: comment, to-dos, follow-up visit), report count (S-029). Not read, because the sub-app does not show them: blood type, history, allergies, the doctor's conclusion |
| FR-013 | Chat Message (the mother's question); the earlier general and talk turns; gestational week; her own earlier messages of the last 14 days (mood only) and 48 hours (cluster signs only) | UUID; TEXT; INT | Yes | Talk answer, or the FR-007 offer | TEXT (Chatbot message); *(UI)* | parsed_intent keys `mood` (low / life / positive), `reason` (distress / low_mood), `cluster`; the earlier messages are read inside the app and never sent to the LLM (BR-001) |
| FR-014 | Chat Message (the mother's question) | UUID | Yes | *(UI: next-step links under the bubble)* | — | Cue words: `keywords.json` → `companion.actions` |
| FR-015 | User ID; mood (ENUM: good / okay / nervous / tired / low); Conversation ID (optional) | UUID; ENUM; UUID | Yes | Chat Messages (her tap, the fixed reply or the FR-007 offer) | TEXT | No new entity or column: `parsed_intent` "check_in" |
| FR-016 | Chat Message (the mother's question, general); knowledge-base entries | UUID; JSON (id, topic, words, text ≤ 450 characters, source) | Yes | Answer (TEXT, Chatbot message); source line *(UI)* | TEXT | The entry id is kept in the question's `parsed_intent` ("source"); entries Pending SME (§10 Q22) |
| FR-017 | Gestational week (from the due date) | INTEGER | No | *(UI: the "This week" card on S-034)* | — | Table: `knowledge.json` → `weekly` (Pending SME, §10 Q23); no card outside weeks 1 – 42 |
| FR-018 | User ID; choice (on / off) | UUID; BOOLEAN | Yes | Consent Record row (`mood_sharing`) | BOOLEAN | Entity owned by ACC (§6 Consent Record, ACC v1.12.0); no row before she agreed to the terms (ACC BR-004) |

### 5.2 Business rules

| Rule ID | Rule | Why it exists |
|---|---|---|
| BR-001 | The chatbot's input context is limited to the mother's question text, the earlier questions / answers of the same conversation, and light profile context (gestational week); the mother's medical record — visits, metrics, reports, clinical profile — must never be sent to the chatbot service. | MVP v8 §5, "AI Chatbot L1 Support" row, verbatim: "Input: the mother's question text plus light profile context... the full medical record is not sent." The earlier questions / answers of the same conversation are a team extension for dialogue continuity (D-67). |
| BR-002 | Questions about the mother's own health or containing a risk keyword are **not** answered directly by the chatbot. The chatbot says: "This needs a proper consultation. It will be sent to a nurse if you agree", with the buttons "Connect to nurse" / "No, thanks". **A case is created only when the mother taps "Connect to nurse"**: the case goes into the same Nurse/Doctor queue as reports (S-061), case source "Chatbot", initial status "Not viewed" (D-18); the mother follows the case on S-029 "My reports" → S-026. Tapping "No, thanks" → no case is created and the hotline number is shown. Implemented by FR-006 – FR-009. *(v1.10.0, D-89 proposed:)* A question that only asks for data the sub-app already shows her is answered from that data inside the app (FR-012, BR-006); a question that asks what her data means ("is it normal", "is it high", "có sao không") still gets the nurse offer. | MVP v8 §5 (the chatbot must not replace clinical screening); D-34 (mother's consent step). Wireframe S-034, S-061. |
| BR-003 | *(v1.9.0: the provider is chosen by the server's settings — Groq's free plan first (D-84), Google AI Studio second (D-83), local sample answers without a key; the reasons are in D-83/D-84, pending team review.)* The chatbot backend is a Python service calling the **Google AI Studio API (Gemini models)**; n8n is explicitly excluded as an implementation option. The API key is a secret kept outside the repository. | PRD M5 (14/10/2026), narrowing MVP v8 §5 "OpenAI or Gemini" (D-76) — a stated constraint, even though it borders on an implementation detail rather than a pure business rule. |
| BR-004 | The chatbot screen always shows a disclaimer: the chatbot provides general reference information only and **does not replace the doctor's advice** — on the welcome screen (S-031: "The chatbot provides general reference information only and does not replace your doctor's advice.") and below every general answer (S-034: "For reference only; does not replace your doctor's advice."). | Wireframe S-031, S-034; spec-BOT §1 out of scope (no personal diagnosis). |
| BR-005 | The chatbot answers only questions about pregnancy, prenatal care, nutrition and postpartum wellness; other questions are politely declined (FR-010). A question matching a danger phrase halts general advice and gets the medical-attention notice with the hand-off offer (FR-011). Few-shot clinical answers are not part of the prompt until reviewed by the SME. | PRD M5 (14/10/2026); D-76. |
| BR-006 | A lookup answer (FR-012) is built by the app, not by the LLM: it repeats the mother's own values as the sub-app's screens show them, may add the days until / since, the change from the previous value and counts, and links to the screen. It never says whether a value is normal, high or low, never uses the word "Alert" (ALR BR-010), covers only the signed-in mother's own data, and is never sent to the LLM service — not even as earlier conversation context (BR-001). | The mother asked to get answers about what she can already see in the app (Sang, 15/11/2026); keeping the LLM out keeps BR-001 and avoids a model misreading a value. D-89 (proposed). |
| BR-007 | *(D-117, proposed)* The companion (FR-013) is warm and brief but stays an AI assistant of the hospital app: it says it is an AI, never pretends to be a person, never expresses love or romantic feelings, never asks the mother to stay or makes her feel guilty for leaving, encourages her to share with her family and care team, takes no side in a family conflict, never names a mental illness, never guesses the baby's sex, and never confirms or rejects a traditional taboo. Its answer goes through the output check, which also holds an answer that speaks like a partner and *(D-152, proposed)* one that names a mental illness (`answer_checks.talk_illness`); `tools/bot_eval.py --talk` sends the talk questions of the question set to the real model for a person to read. BR-001, BR-002 and BR-005 still apply: a symptom, a danger phrase, distress, violence or ending the pregnancy is never answered by the companion. | The mother asked for a chatbot she can talk to like a friend (Sang, 09/12/2026); AI-companion research shows short-term relief but dependence and more loneliness for heavy users, and manipulative retention tactics in some apps (APA Monitor 2026, Stanford 2026); maternal services that work put a safety layer and a nurse behind the conversation (PROMPTS, MomConnect, MATRI). |
| BR-008 | *(v1.19.0, D-119 proposed)* Every knowledge-base entry (FR-016) is a Vietnamese paraphrase of one public page of a recognised medical body (*(D-224, proposed:)* in Vietnam only Thu Cuc's public website, the Ministry of Health and its newspaper Sức khỏe & Đời sống, the National Institute of Nutrition, and the Government portal for the maternity-leave rules; abroad WHO, public health services and professional colleges; the hospital's own approved material replaces an entry once provided), names the organisation, the page title, the URL and the date the page was read, gives no dose and no medicine, and leaves to "ask your doctor" anything that differs by person or country. An entry is used only for a general question and counts as approved only after the SME review (§10 Q22). A page that could not be read is not written from memory. | A mother cannot check what a chatbot says; a named source lets her and the hospital check it, and keeps the answers to widely accepted guidance (review of 17/12/2026, items 17, 18). |

### 5.3 Behaviour on the internet (EARS, Session 11)

Written from what failed when the hosted app was tried from outside the team (`docs/build/local-vs-internet.md`).

| ID | Requirement | Kind | Found |
|---|---|---|---|
| E-1 | IF the LLM service does not answer within 15 seconds, refuses the request (for example HTTP 403 "free tier not available" or 429 "quota") or returns an empty answer, THEN THE SYSTEM SHALL show "⚠ Could not get an answer. Retry", keep the mother's question in the text field, store no Chatbot message, and write the HTTP status and the provider's message to the server log without the question or the key. | failure | 07/11/2026, hosted app (Gemini 403) |
| E-2 | IF an LLM answer is longer than 500 characters, THEN THE SYSTEM SHALL shorten it at the end of its last whole sentence before it is saved and shown. | failure | 07/11/2026, hosted app (CHAT_MESSAGE length check, see DM-36) |
| E-3 | WHILE the chatbot calls an LLM service, THE SYSTEM SHALL send only the question, the earlier general turns, the gestational week (BR-001) and, since D-119 (proposed), the matching public knowledge-base entry (FR-016), and SHALL read the API key only from the server's environment, never from the repository or the page. | permission | 07/11/2026, before deploying |
| E-4 | IF a question matches a danger phrase or a personal-health or symptom word, THEN THE SYSTEM SHALL answer it without calling the LLM service, so the hand-off offer still works while the LLM service is down. | waiting | 07/11/2026, hosted app |
| E-5 | IF more than 10 questions of one mother in a minute, or 25 a minute or 900 a day of all mothers, need the LLM service, THEN THE SYSTEM SHALL answer HTTP 429 with "Many questions were sent in a short time. Wait a minute, then send this one again.", keep her question in the text field and store nothing; a question that E-4 answers is never held back. *(D-172, proposed; technical limits)* | failure | 22/12/2026, audit |
| E-6 | IF a form is larger than its limit or stops arriving, THEN THE SYSTEM SHALL refuse it (HTTP 413 or 408) without keeping the other users waiting. *(D-172, proposed)* | failure | 22/12/2026, audit |

## 6. Key entities

| Entity | Attributes (from Input/Output fields) | Relationships |
|---|---|---|
| Chat Message | message_id (UUID; Required), conversation_id (UUID; Required), sender (ENUM: Mother / Chatbot; Required), text — the mother's question ≤ 500 characters, D-46 (TEXT; Required), parsed_intent (JSON; Optional — the mother's questions only; for a "needs a nurse" question it carries the danger flag, D-101; for a general question that matched the knowledge base, the entry id `source`, D-119; *(D-117, D-118)* also `mood`, `reason`, `cluster`, `share` (question: only this message goes to the nurse) and `check_in`), is_risk — matches a D-47 risk keyword or is a personal health question, FR-006 (BOOLEAN, default false; Required), handoff_choice (ENUM: Connect to nurse / No thanks; Optional — empty when no offer was made), sent_at (DATETIME, displayed `dd/mm/yyyy · HH:mm`; Required). No rating column (BOT-02) | belongs to Conversation; 0..1 Case (`spec-ALR.md` §6, D-41): when the mother taps "Connect to nurse" (D-34, FR-008), the system creates a **Case** with `case_source` = Chatbot, `chat_message_id` = the risk question, `metric_report_id` empty, status "Not viewed" (D-18); the mother follows it on S-029 "My reports" → S-026. 1 Case per Chat Message with handoff_choice = Connect to nurse |
| Conversation | conversation_id (UUID; Required), user_id (UUID; Required), current_session_data — earlier questions / answers + gestational week, no medical-record data (JSON; Optional) | belongs to Patient; has many Chat Messages |
| AI Response Log | log_id (UUID; Required), conversation_id (UUID; Required), ai_response_data (TEXT; Required), audit_log_entry (JSON; Optional) | belongs to Conversation |

*Types (X-07 / DM-25): every attribute is written `name (TYPE; Required/Optional)`.*

## 7. Screens involved

### 7.1 Screens with a mockup and a Screen Spec file

| Screen ID | Screen name | Priority | Screen Spec file |
|---|---|---|---|
| S-031 | Health chatbot — welcome screen, before the mother asks (D-09). Content: greeting "Hello, Mom! I can answer general questions about pregnancy and baby care."; disclaimer (BR-004); 4 suggested questions: "How can I eat beef safely during pregnancy?", "How can I produce more breast milk?", "What should I look for when choosing formula for my baby?", "How should Dad read to the baby during pregnancy?"; "Type your question…" field + "Send" button; Chatbot tab (D-30) | Must | `screens/screen-spec-S-031.md` |
| S-032 + S-033 + S-034 | Chatbot conversation — 3 Screen IDs drawn in one image (D-09): S-032 question input · S-033 processing ("•••" bubble) · S-034 answer. Content: question / answer bubbles with timestamps; general answers carry the disclaimer (no rating buttons — BOT-02); nurse hand-off bubble "This needs a proper consultation." + "If you agree, your question will be sent to a nurse." with the buttons "Connect to nurse" / "No, thanks" + "If you have any emergency signs, call 1900 xxxx." (D-34); tapping "Connect to nurse" → only then is a case created: shows "Sent to a nurse", the case enters the S-061 queue with source "Chatbot", status "Not viewed", and the mother follows it on S-029 "My reports"; tapping "No, thanks" → no case is created, the hotline number 1900 xxxx is shown; error: shared error component + "Retry" | Must | `screens/screen-spec-S-034.md` (covers S-032, S-033). Own own full specs: `screen-spec-S-032.md`, `screen-spec-S-033.md` (D-55) |

### 7.2 Screens without their own mockup

| Screen ID | Screen name | Priority | Note |
|---|---|---|---|
| S-037 | Response Rating | **Could — not built in the MVP (BOT-02)** | MVP v8 does not mention rating answers; no FR or entity stores a rating. The "Yes / No" buttons are removed from S-034 |

### 7.3 Differences in the v1.0.0 app (D-79 – D-85)

| Item | v1.0.0 app | Source |
|---|---|---|
| S-031 suggested questions | "Mất ngủ khi mang thai", "Có nên tập thể dục?", "Chuột rút chân" (Màn 11) instead of the 4 questions in §7.1; *(D-111, proposed)* a first chip "Chatbot giúp được gì?" that opens the help guide (FR-010), on the welcome screen and under every conversation | D-81, D-111 |
| S-034 danger card | "Signs that need medical attention", "Mẹ cần được kiểm tra ngay", buttons Call emergency (hotline pending, Q8) · Connect to nurse · No, thanks; after connecting, no call-back promise | D-80, D-81 |
| DM-36 | The schema's column check keeps every CHAT_MESSAGE.text at 500 characters or less, so answers are kept at 500 characters (§5.3 E-2) although the 29/09/2026 review said "no limit" for answers | to settle with the data-model owner (Tâm) |
| S-034 source line *(D-119, proposed)* | Under the disclaimer of a general answer that followed a knowledge-base entry: "Tham khảo: {organisation} – {page title} ↗" (link opens the page in a new tab); the help guide adds "General answers follow a short knowledge base written from named medical sources…; the hospital's doctors have not reviewed it yet." | FR-016, BR-008 |

## 8. Success criteria (mandatory)

| SC ID | Criterion | How it is measured |
|---|---|---|
| SC-001 | A mother gets a useful answer to a common question without leaving the app or searching elsewhere. | Usability test comparing time-to-answer against a baseline of searching the web. |
| SC-002 | A mother asking a question about her own symptoms is connected to a real person rather than given a generic chatbot answer. | Scripted test conversation containing a risk keyword; confirm the hand-off occurs instead of a direct reply. |
| SC-003 | *(D-119, proposed)* A mother can see where a general answer comes from, and every statement in the knowledge base can be traced to a named medical source. | Review every entry against its page (SME, §10 Q22); in a scripted conversation, check that each general answer on a covered topic shows its source. |

## 9. Assumptions

- "Response Rating" (S-037) is the same interaction as the usage flow's "Rate Response" step; it is Could and not built in the MVP (BOT-02).
- Assumed the "risk keyword" list itself is a configuration detail owned by whoever implements the chatbot's prompt/classification logic, not a business rule to be enumerated in this spec, since neither DBIZ2 nor MVP v8 provides the actual keyword list.
- *(D-119)* Until the hospital provides its own or Vietnamese Ministry of Health material, public pages of the bodies named in BR-008 are an acceptable interim source for general pregnancy guidance, provided each entry is marked Pending SME and leaves country-specific details (vaccination schedule, number of visits) to the doctor.

## 10. Open questions

| # | Question | Blocking? | Owner | Status |
|---|---|---|---|---|
| 1 | [NEEDS CLARIFICATION: DBIZ2 has two different sequence diagrams for what MVP v8 describes as one escalation mechanism — Figure 18 (direct "Alert Nurse" push) and Figure 6 (a richer flow with a support-ticket, nurse-claim step, and a further Red-Flag/Non-Urgent split, plus a doctor video-call step). Are these the same underlying mechanism drawn at two levels of detail, or two different features? Not resolved by either source — see §4.2's Figure 18 and Figure 6 above.] The wireframe places the case in the S-061 queue (closer to Figure 6 "Create Support Ticket"), but this is not formally decided. | Yes | BA / Systems Analyst | Open |
| 2 | [NEEDS CLARIFICATION: what constitutes a "risk keyword" is not enumerated anywhere in DBIZ2 or MVP v8.] The team has drafted a list (D-47: bleeding / haemorrhage; severe abdominal pain / hard contractions; blurred vision / dizziness / fainting; no fetal movement / baby not kicking; waters breaking / leaking amniotic fluid), Pending SME; used provisionally for the demo. The PRD M5 danger-phrase examples ("chảy máu", "đau bụng quằn quại", "không thấy thai máy", "vỡ ối", "hoa mắt chóng mặt") fall in these groups (D-76). *(17/12/2026, D-121 proposed, QA report BUG-05:)* the list is widened on the safe side — vaginal bleeding of any colour ("ra huyết hồng"), regular or hard contractions, fluid leaking, blurred vision and sudden face swelling, fewer movements, high fever and breathlessness; news of a miscarriage goes to the nurse offer. *(21/12/2026, D-149 proposed, companion probe:)* wishes to die or to disappear said in everyday words ("không thiết sống", "muốn biến mất", "sống làm gì", "muốn ôm con đi theo") and spotting ("máu hồng", "vệt máu", "đốm máu") join the list. *(21/12/2026, D-155, BOT owner:)* the team checked the list against the CDC "Urgent Maternal Warning Signs" (15 signs) and the NHS pages on swelling, back pain and depression, and added what was missing: a headache that will not go away, flashing lights, fever from 38 °C, chest pain or a racing heart, vomiting that will not stop, belly pain that does not go away, one leg swollen, red or painful, thoughts of harming the baby and hearing voices, bleeding with clots after birth, a blow to the belly or an accident, loss of feeling in the legs; near misses stay general ("tim thai", an accident at work). *(29/12/2026, D-225 proposed:)* everyday words the hosted chatbot missed: water leaking "ở vùng kín", "im re", "stopped moving", "can't feel the baby", bright spots, "đau dữ dội", a fall on the stairs, a cord prolapse. | Yes | BOT owner; Nurse-Clinical SME to review | Decided by the BOT owner — researched list (D-155); the hospital may still add or remove words |
| 3 | S-037 (Response Rating) has no DBIZ2 mockup and no separate mockup. **Resolved (BOT-02):** Could, not built in the MVP. | No | UX/UI | Resolved |
| 5 | [NEEDS CLARIFICATION: the DBIZ2 Usage Flow for Chat box (`docs/architecture/usage-flow.md` §MOM "Chat box") has only one decision ("Is question in Knowledge Base?") with no escalation branch to Nurse at all — a different, additional inconsistency from Q1 above (which is about the two Sequence Diagrams disagreeing with each other). Here the Usage Flow disagrees with *both* Sequence Diagrams (Figure 6 and Figure 18), which do draw an escalation branch, and with MVP v8's own requirement that risk-keyword questions route to Nurse. This spec was written following the Sequence Diagrams (the MVP-aligned version) rather than the Usage Flow. Does the Usage Flow reflect an outdated/incorrect design, or is there a legitimate case where no escalation applies?] *(Note 17/12/2026, D-119 proposed: the Usage Flow's "Is question in Knowledge Base?" now has a concrete counterpart — FR-016 looks up the knowledge base for a general question, after FR-006 has kept personal and danger questions away; the escalation question itself stays open.)* | Yes | BA / Product-PM | Open |
| 8 | [NEEDS CLARIFICATION: the emergency hotline number in "If you have any emergency signs, call 1900 xxxx." (S-034) is a placeholder — the real number is needed from the hospital.] *(D-216, proposed:)* until then the app shows the obstetrics line 0936 245 499 from the hospital's public web page. | No | Client | Open |
| 9 | Where is the "Yes / No" rating result stored? **Resolved (BOT-02):** not applicable — rating is not built in the MVP. | No | BA / Backend | Resolved |
| 10 | [NEEDS CLARIFICATION: Error message text and timeout when the AI service does not respond] | No | UX/UI / Backend | Resolved 07/11/2026 (v1.0.0 app): text "⚠ Could not get an answer. Retry", timeout 15 seconds (§5.3 E-1) |
| 13 | [NEEDS CLARIFICATION: wording of the polite decline for an out-of-scope question (FR-010); is "postpartum wellness" also open to baby-care questions like the S-031 suggestions on breast milk and formula?] | No | Product-PM / UX/UI | Open |
| 11 | [NEEDS CLARIFICATION: Same risk-keyword question asked repeatedly: one case or several?] | No | Team | Decided 15/11/2026 by the BOT owner (Sang), D-90 proposed: the same question is one request — sent again within 5 minutes it is not stored again; connected again while its case is open it joins that case; after the case is resolved a new one is opened. SME / Client to confirm the 5 minutes. *(Changed 17/12/2026, D-121 proposed, QA report BUG-06: a repeat within 5 minutes looked like silence. Now only the same minute counts as a double send, and a question that needs a nurse is never dropped — asked again, it gets the hand-off card again; the case rule is unchanged.)* |
| 12 | [NEEDS CLARIFICATION: How is a question that is borderline between "general" and "personal health" classified? MVP v8 describes only "risk keywords" (see Q2 for the keyword list).] *(22/12/2026, D-178, BOT owner, proposed:)* a number given with a metric counts as her own unless the question is clearly general ("huyết áp bình thường là 120/80 phải không"). *(29/12/2026, D-225 proposed:)* so does her baby's or her own weight or length with a number, and a finding of her own scan. Still open for the SME: should a value above the threshold said in the chat open a case at a higher level? Today it opens as "Routine" unless a danger sign is named, because the chat does not read THRESHOLD_RULE. | No | BA / Nurse-Clinical SME | Open |
| 14 | [NEEDS CLARIFICATION: (a) does each visit to S-031 start a new conversation, or does the chatbot continue the last one? The build (`specs/008-bot-chat/research.md`) starts a new one with the first question. (b) The build recognises a "personal health" question with a provisional list of first-person markers ("I have", "I feel", "tôi bị", "is that normal" …) and, with the fake LLM, "outside pregnancy topics" with a provisional topic word list — both in `app/mb360/bot/keywords.json`, to be replaced by the rule the SME / team decides (Q2, Q12).] | No | Team / Nurse-Clinical SME | Resolved 07/11/2026 (review of the v1.0.0 app, Chi): (a) the Chatbot tab reopens the latest conversation (D-81; `specs/008-bot-chat/research.md` to be updated); (b) classification in `app/mb360/bot/classify.py`: whole words, accent-free typing compared without accents, symptom and medicine words go to a nurse before the out-of-scope check; word lists still Pending SME (Q2, Q12) |
| 15 | [NEEDS CLARIFICATION: a question that denies a danger sign ("Em không bị ra máu, chỉ hỏi ăn gì cho tốt") still matches the phrase "ra máu" and gets the medical-attention notice (FR-011): a false alarm on the safe side. Should negation be recognised? A simple "không …" rule is not safe: "không đạp" (no fetal movement) is itself a danger phrase. To be decided with the danger list (Q2, Q12). (review of PR #20, Chi, 09/11/2026)] | No | Nurse-Clinical SME / Team | Decided 15/11/2026 by the BOT owner (Sang), D-91 proposed, SME to confirm: a danger phrase is denied only when a negator ("không", "chưa", "not", "no" …) comes right before it in the same clause, with at most four filler words between ("không bị", "không hề có dấu hiệu"). Uncertain or past wording stays a danger sign ("không biết có bị ra máu không", "không còn ra máu"), a phrase that is itself negative ("không đạp") is matched whole, and a second sign that is not denied still counts ("không ra máu nhưng đau bụng dữ dội"). A denied sign is still a pregnancy topic, so the question is answered or routed by the other rules |
| 16 | [NEEDS CLARIFICATION: the question is checked before the LLM (FR-006), but the LLM's answer reaches the mother unchecked — a live answer on 15/11/2026 suggested liver. The build adds an output check (`app/mb360/bot/guard.py`): an answer with a medicine dose, a diagnosis-like phrase, or a watch-list food or medicine not in an "avoid / limit" sentence is replaced by "I can't give a safe answer to this question here. Please ask your doctor or a nurse."; the raw answer and the reason stay in AI_RESPONSE_LOG (FR-004). *(D-225, proposed:)* an answer that states the hospital's opening hours is held too; a figure that the knowledge-base entry itself gives in "miligam" (200 for caffeine) is not a medicine dose. Which foods and medicines go on the watch list, and should a held-back answer also offer the nurse hand-off (FR-007)?] | No | Nurse-Clinical SME / Team | Open — team draft lists in `keywords.json` → `answer_checks`; question set and sample answers in `tests/unit/bot_eval_set.json` |
| 17 | [NEEDS CLARIFICATION: which questions count as a data lookup (FR-012) and what each answer shows. The build's team draft: next appointment, latest visit, latest metric value with the change from the previous one, week and due date, unread notices, reports being handled, doctor's instructions; words in `keywords.json` → `app_lookups`; answers in `app/mb360/bot/lookup.py`. Should an answer quote the doctor's visit conclusion (left out for now)? Is FR-012 Should or Must?] | No | Team / Client | Open — D-89 proposed; 15/11/2026 D-93 adds fetal measures and pointers to screens for what the chatbot cannot read or do yet (the doctor's conclusion and note are pointed to, not quoted); 16/11/2026 the BOT owner (Sang) decides the scope as D-94 (proposed): what the sub-app shows her is answered, quoting the doctor's note and staff replies as shown; what it does not show (blood type, history, allergies, conclusion) is not. **Client to confirm** |
| 18 | [NEEDS CLARIFICATION: a general question that names a danger sign ("chảy máu là có vấn đề gì, mình hỏi chung") got the medical-attention notice and the nurse offer (FR-011), although the mother says it is not about her.] | No | Nurse-Clinical SME / Team | Decided 15/11/2026 by the BOT owner (Sang), D-92 proposed, **SME to confirm**: it is a general question when it says so ("hỏi chung", "tìm hiểu", "không phải em bị", "just asking") or asks for knowledge ("là dấu hiệu gì", "do đâu", "có nguy hiểm không", "cần làm gì") about a third person or a case ("bà bầu", "khi mang thai", "nếu") — and nothing says the sign is hers or happening now ("em bị", "mình đang", "từ sáng", "my"). A bare "chảy máu là bị gì?" keeps the notice (safe side). The general answer shows the hotline line, and the LLM is told to send her to hospital if it is happening to her now |
| 19 | [NEEDS CLARIFICATION: hospital information the mother asks the chatbot — prices, maternity packages, insurance, branches and addresses, opening hours, the switchboard number — is not in the sub-app. Until Thu Cuc provides it, the build answers with a fixed line pointing to the TCI app and the hotline (D-95). Should the chatbot carry this information, and who keeps it up to date?] | No | Client | Open — fixed reply (D-95, proposed); hotline still a placeholder (Q8) |
| 20 | [NEEDS CLARIFICATION: the companion (FR-013, D-117) is a team draft. Which feelings may the chatbot answer itself and which must go to the nurse (`keywords.json` → `companion`, `emotional_markers`)? Is "low on 3 days within 14 days" the right rule? Which signs form a danger cluster (headache, swelling, blurry vision / pain under the ribs — `danger_clusters`) and within how many hours? What is the crisis path for self-harm or violence beyond the nurse offer and the hotline, and who answers out of hours?] *(21/12/2026, D-149 proposed:)* the draft lists now also hear violence and coercion at home said in everyday words ("chồng e đánh e", "chửi em", "tát em", "đẩy em ngã", "ép quan hệ"), hopelessness ("không thấy lối thoát", "là gánh nặng") and "không yêu con" (distress → nurse offer), and her own sleep ("em mất ngủ") as talk; the crisis path is still open. *(21/12/2026, D-155, BOT owner:)* distress also hears the NHS signs of depression in pregnancy (feeling worthless, guilty, exhausted); "afraid I cannot look after the baby" stays a talk the companion answers; a second danger cluster joins fever with pain when peeing or back pain (NHS). The 3-in-14-days rule and the 48-hour cluster window stay. The crisis path out of hours (who answers at night, a Vietnamese hotline) is for the hospital. | No | BOT owner; Client for the crisis path | Decided by the BOT owner for the lists (D-155); crisis path out of hours open |
| 21 | [NEEDS CLARIFICATION: the daily check-in (FR-015, D-118, D-150) stores only the mother's tap or the mood she chose on Home or in Diary. Should a validated screening scale (for example EPDS) be offered, who follows the mood over time on the clinical web, and should a notification remind her each week?] *(21/12/2026, D-151 proposed:)* the team built the mood squares on the case page as a proposal, and the Home card serves as the daily reminder (no notification). A validated screening scale (EPDS) is not built: it needs the validated Vietnamese wording from its source and a clinical pathway for the score. *(21/12/2026, D-153:)* the BOT owner decided that the mother must agree before the care team sees her mood (FR-018: off until she turns it on). *(21/12/2026, D-154:)* the BOT owner decided who follows the mood: the nurse who takes the case, the head nurse and her responsible doctor (or the doctor the case went to); other staff see that only they can. | No | BOT owner; Client for EPDS | Decided by the BOT owner — consent (D-153) and who follows it (D-154); a screening scale (EPDS) still open |
| 22 | [NEEDS CLARIFICATION: the knowledge base (FR-016, D-119) is written by the team from 167 public pages (63 Vietnamese, of which 42 of Thu Cuc and 16 of the Ministry of Health and its newspaper; 104 international), read between 17 and 28/12/2026 *(D-224)*. Which entries does the hospital approve, which must follow the hospital's internal protocol instead of its public articles (for example vaccination and visit schedules, the wait after a rubella vaccine, how long expressed milk keeps), who adds new entries, and how often are the sources checked again?] | No | Nurse-Clinical SME / Client | Open — the build shows each source and says in the help guide that the hospital's doctors have not reviewed it |
| 23 | [NEEDS CLARIFICATION: the "This week" card (FR-017, D-152) uses the team's table of knowledge-base entries by range of gestational weeks (`knowledge.json` → `weekly`). Does the hospital approve the table and its order, should Thu Cuc's own week-by-week material replace it, and should the card stop once she has read it?] *(21/12/2026, D-156, BOT owner:)* the table now follows the NHS antenatal schedule in 10 ranges (1 – 10, 11 – 14, 15 – 17, 18 – 21, 22 – 23, 24 – 28, 29 – 32, 33 – 35, 36 – 37, 38 – 42) with 5 new sourced entries — the two screening scans, the glucose test at 24 – 28 weeks, back pain, swollen feet, the baby's position; the card shows on every visit to the chat tab. Thu Cuc's own week-by-week material replaces it when the hospital provides it. | No | BOT owner; Client may replace | Decided by the BOT owner (D-156) |
| DM-06 | [NEEDS CLARIFICATION: is the audit log a shared entity for BOT, APT and CLI?] | No | BOT / CLI (data model) | Open — default: AI_RESPONSE_LOG only; CASE_STATUS_HISTORY records case actions |
| DM-07 | Where is the Yes / No rating of a chatbot answer stored? | No | BOT (data model) | Resolved (BOT-02) — not stored; no `rating` column in the MVP |
| DM-09 | An FR is needed to store a report and an FR to create a case. | No | ALR / BOT (data model) | Resolved (X-01) — ALR FR-020 (store the report), FR-021 (create the case, also for chatbot cases via BOT FR-008) |
| DM-11 | [NEEDS CLARIFICATION: FRs are needed to read CONSENT_RECORD (decides whether S-001 state 2 is shown) and the earlier CHAT_MESSAGE rows (S-034)] | No | ACC / BOT (data model) | Resolved 29/09/2026 (data-model review, S2 — Tâm): the reads are part of ACC FR-015 / BOT FR-002 |
| DM-24 | Which function records `handoff_choice` when the mother taps "Connect to nurse" / "No, thanks"? | No | BOT (data model) | Resolved (X-01) — FR-008 (Connect to nurse), FR-009 (No thanks) |
| DM-25 | Columns without a declared type. | No | ACC / HLT / ALR / TML / BOT / APT / CLI (data model) | Resolved (X-07) — §6 declares `(TYPE; Required/Optional)` for every attribute; since 30/09/2026 this includes FAMILY_MESSAGE.`patient_id` (DM-33) |
| DM-29 | [NEEDS CLARIFICATION: when the chatbot service fails (S-033 Error state), is the mother's question kept as a Chat Message, and does "Retry" create a second row?] | No | BOT (data model) | Open — default: The question row is kept; "Retry" re-sends the same row; no Chatbot row exists until an answer arrives |
| DM-36 | [NEEDS CLARIFICATION: CHAT_MESSAGE.`text` is limited to 500 characters for the mother's question (D-46) — what is the limit for a chatbot answer (`sender` = Chatbot) stored in the same column?] | No | BOT (data model) | Resolved 29/09/2026 (data-model review, S4 — Trung): TEXT; the mother's question ≤ 500 characters, a chatbot answer has no limit |
| DM-37 | [NEEDS CLARIFICATION: AI_RESPONSE_LOG refers only to the Conversation — which Chat Message does a log row belong to?] | No | BOT (data model) | Open — default: No link; rows are matched by time within the conversation |
| DM-40 | [NEEDS CLARIFICATION: stored enum spellings — `handoff_choice` "No thanks" (BOT §6) vs the button "No, thanks"; `operator` "≥" and `blood_type` "A−" use non-ASCII signs; the metric value set differs in 5 tables — keep as declared or use codes?] | No | ALR / BOT / HLT (data model) | Resolved 29/09/2026 (data-model review, S1 / S4 — Tâm, Trung): stored values exactly as declared in §6 (UTF-8), e.g. `handoff_choice` = "No thanks"; the UI label reference maps them to the screen text |

*Missing numbers are closed questions; numbers are not reused so that references stay valid.*

## 11. Traceability to DBIZ2

| Spec section | DBIZ2 source | Location |
|---|---|---|
| 1. Purpose | MVP v8 §5 MoSCoW, "AI Chatbot L1 Support" row | `docs/prd.md` (MVP Scope v8) |
| 4.1 Usage flow | "Chat box" Mom usage flow (chatbot-answer branch) | sheet `Schematic2`, Figure 3 |
| 4.2 Sequence | Figure 18 (and, for the richer variant, Figure 6) | sheet `Schematic2`, Figure 18 (image50.png), Figure 6 (image44.png) |
| 5. Functional requirements | Function List (FR-001 – FR-005); FR-006 – FR-009 new (BOT-03, X-01; not in DBIZ2) | sheet `FL&Cost1`, rows 140–144 |
| 5. FR-016, BR-008 | Review of 17/12/2026, items 17 – 20 (not in DBIZ2); the Usage Flow decision "Is question in Knowledge Base?" | `docs/decisions.md` D-119; sheet `Schematic2`, Figure 3 |
| 5.2 BR-004 | Disclaimer line on the wireframe (not in DBIZ2) | Wireframe S-031, S-034 |
| 7. Screens | Screen List; wireframe | sheet `ST`, rows 31–34, 37; `wireframes-v5.1.zip` (S-031, S-034) |

---

## Completion checklist

- [x] Every subfunction of this module in the DBIZ2 Function List appears as an FR row. (5/5; plus new FRs FR-006 – FR-012 and FR-016, not in DBIZ2)
- [x] Every Input and Output field has a type and a required flag, or is marked `[NEEDS CLARIFICATION]`.
- [x] Every Mermaid block renders without an error.
- [ ] Every node and arrow in the Mermaid flow exists in the original DBIZ2 diagram. — checked by Chi The "Nurse" / "Doctor" lifelines in §4.2 were replaced by software components after the check of 17/09/2026 (message labels unchanged; added hops listed under Figure 6) — Chi to re-check.
- [x] At least one business rule is written that is not visible in any diagram. (BR-001–BR-004)
- [x] Every screen this module touches (that has a mockup) is listed (§7.1: S-031, S-032 + S-033 + S-034); S-037 is Could, not built (§7.2).
- [x] Success criteria contain no technology words.
- [x] Open questions carry forward the two-diagram ambiguity and the undefined risk-keyword list.
- [x] The traceability table points to real rows/sheets/figures.
