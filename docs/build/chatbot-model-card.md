# Chatbot model card: what it uses, what it knows, where it stops

Answers review items 19 and 20 of the 17/12/2026 review (recorded talk, 21:16 – 24:34). The behaviour is specified in
`specs/spec-BOT.md`; this page explains it in one place. Owner: Sang (BOT). Status: D-119 proposed, Pending SME.

## 1. Which model answers

The server picks one answer source when it starts (`app/mb360/bot/llm.py`, D-83, D-84):

| Order | Answer source | When | Default model |
|---|---|---|---|
| 1 | Groq, free plan | `GROQ_API_KEY` is set | `openai/gpt-oss-120b` (setting `GROQ_MODEL`) |
| 2 | Google AI Studio (Gemini) | `GEMINI_API_KEY` is set and Groq is not | `gemini-3.5-flash-lite` (setting `GEMINI_MODEL`) |
| 3 | Written answers, no model | no key | `LocalAnswers`: the knowledge base below, then 7 older sample answers, then one general line |

The demo panel beside the phone shows the source in use ("Chatbot: …"). Keys are read from the server's environment or
a git-ignored `.env`, never from the repository or the page (spec-BOT §5.3 E-3).

## 2. What the model knows, and from where

A question is classified **before** any model is called (`classify.py`, FR-006). Only one route reaches the model:

| Route | Who answers | Source of the answer |
|---|---|---|
| Danger sign (bleeding, waters breaking, baby moving less, fits, self-harm …) | The app, fixed card | No model. Notice, hotline, "Connect to nurse" (FR-011) |
| Her own health, a reading she gives ("huyết áp em 170/110", D-178), a symptom, a medicine decision, distress | The app, fixed card | No model. Offer to send the question to a nurse (FR-007, BR-002) |
| Her own data (next appointment, last blood pressure …) | The app | Her rows in the sub-app, arithmetic only. The data never goes to the model (FR-012, BR-006) |
| Hospital prices, addresses, hours | The app, fixed line | Points to the TCI app and the hotline, never guessed (D-95) |
| Greeting, thanks, "/help" | The app, fixed text | No model (D-95, D-111) |
| Outside pregnancy | The app, fixed text | Polite decline (FR-010) |
| **General pregnancy question** | **The model** | **The matching knowledge-base entry (D-119) + the model's general training** |

For a general question the app looks up the **knowledge base** (`app/mb360/bot/knowledge.json`, FR-016):

- 21 entries in Vietnamese, each paraphrased from one public page of a medical body. Today the pages are NHS pages (UK National Health Service), read on 17/12/2026; the URL and the date are in each entry. CDC was also read for folic acid.
- Topics covered:
  - diet and foods to avoid, fish, caffeine, alcohol, folic acid and vitamins, weight gain;
  - exercise, sleep and tiredness, morning sickness, heartburn, stretch marks, travel, mental health;
  - baby's movements, signs of labour, hospital bag, antenatal visits, vaccinations;
  - the first days of breastfeeding, the body after birth.
- With a key, the entry is sent with the question as a reference, and the prompt says: follow it, do not contradict it, add no number it does not give. Without a key, the entry **is** the answer.
- Under the answer, S-034 shows "Tham khảo: NHS – <page title> ↗". If no entry matches, no source is shown: the answer then comes only from the model's general training. That training is broad, but no one has checked it for this app.
- Pages that could not be read were left out rather than written from memory: WHO (403), ACOG (402), and the NHS pages on constipation and leg cramps (404). The 7 older sample answers (`LocalAnswers.TOPICS`) have no source and are used only when no entry matches.

What the model receives, and nothing else (BR-001, E-3):
- the question;
- the earlier general turns of the conversation;
- the gestational week;
- the matching public entry.

It never receives her record, readings, visits, reports, name or identifiers.

## 3. What it does not know, and how it stops

- **No diagnosis, no dose, no personal reading of results.** The classifier keeps these questions away from the model (BR-002). The output check (`guard.py`) holds any answer that still gives a dose, reads like a diagnosis, or suggests a watch-list food without "avoid". In that case the mother sees "I can't give a safe answer to this question here" instead (§10 Q16).
- **No hospital-specific knowledge yet.** Thu Cuc's own protocols, prices and schedules are not in the knowledge base. NHS advice can differ from Vietnamese practice. For example, the vaccine schedule and the number of antenatal visits differ, so the entries leave those details to "ask your doctor".
- **No memory across conversations.** The model gets only the current conversation (FR-003).
- **The word lists and the knowledge base are team drafts.** No doctor of the hospital has reviewed them (Pending SME, §10 Q2, Q12, Q22). The app says so in the help guide.

## 4. Topic scope (review item 20)

In scope (BR-005):
- pregnancy and prenatal care;
- nutrition;
- postpartum wellness, including the first days of breastfeeding.

Out of scope:
- any other subject, which gets the polite decline (FR-010);
- the baby after the newborn days (§10 Q13 open);
- diagnosis and treatment.

Questions at the edge:

| Question | Handling |
|---|---|
| "Bầu có nên uống cà phê?" | General → knowledge entry "caffeine" |
| "Em bị ợ nóng có sao không?" | Her own health → nurse offer, no model |
| "Huyết áp lần trước của em?" | Her data → answered from the app |
| "Giá gói sinh?" | Hospital information → TCI app and hotline |
| "Đổi lốp xe thế nào?" | Out of scope → polite decline |

## 5. How it is checked

- `tests/unit/bot_eval_set.json`: 132 invented questions with the route each must take, and 13 sample answers for the output check. Run offline in every test run.
- `tests/unit/test_bot_knowledge.py`: checks every knowledge entry. Each must:
  - name a source from the allowed list, with an https URL and a date;
  - fit one bubble;
  - pass the output check;
  - be found by its own topic.
- `uv run tools/bot_eval.py`: a live run against the configured model, with the same references the app sends. Run by hand; read every answer.

## 6. How the knowledge base grows (review items 17, 18)

1. Pick a topic mothers ask about. The chatbot's AI_RESPONSE_LOG shows the general questions without an entry.
2. Read one page of a recognised medical body. Prefer the Vietnamese Ministry of Health or Thu Cuc's own material once provided, then WHO, NHS, CDC.
3. Write a Vietnamese paraphrase:
   - under 450 characters;
   - no dose, no medicine;
   - "ask your doctor" for anything that differs by person or country.
4. Fill in `source` (organisation, page title, URL) and the date the page was read.
5. Run the tests, and have the SME review the entry before it counts as approved (§10 Q22).

The target is breadth with a source for every line, not hundreds of unchecked articles. A knowledge library the mother browses (F-145 – F-148) stays out of scope (spec-BOT §1).

## 7. The same service outside the chatbot: the note of a phone call (D-219, proposed)

The clinical web uses the service of §1 for one more thing, `spec-CLI.md` FR-049. It never goes through the chatbot, and only for a mother who turned it on in her Profile and agreed again in the call.

- **Recording to words**: Groq `whisper-large-v3`. The recording is sent as it is, under the name `call.mp3` (or its type). The app does not keep it. Gemini cannot do this here: the nurse pastes the words. With the recording goes a fixed hint of usual words (`AUDIO_HINT`). Tried on 27/12/2026 with one simulated call of 66 seconds and the same model on a computer: the hint corrected "huyết áp", "triệu chứng", "lịch khám" and "tự đo"; "chóng mặt" and the blood pressure value stayed wrong, with a high confidence, so "[?]" does not find every error.
- **Words to draft**: the model of §1. It receives the words of the call without the mother's name, date of birth, record code, phone and other long numbers, full dates and staff names. It never receives her record.
- **What cannot be masked**: the names of other people, addresses, and a name that is also an ordinary word at the start of a sentence ("Mai").
- **Check**: a line without a passage of the call behind it, or with a number that is not in the passage, is marked for the nurse. Nothing is saved without her.
- **Limits**: calls and the chatbot share the limits of one Groq account (https://console.groq.com/docs/rate-limits).

The summary of a mother's past visits (`spec-CLI.md` FR-050) uses no AI service.
