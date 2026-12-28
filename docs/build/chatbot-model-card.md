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

- 170 entries in Vietnamese, each paraphrased from one public page, 167 different pages in all (D-224, proposed). They were read between 17 and 29/12/2026; the URL and the date are in each entry.

  | From | Organisation | Pages |
  |---|---|---|
  | Vietnam (63) | Thu Cuc (benhvienthucuc.vn) | 42 |
  | | Báo Sức khỏe & Đời sống, the Ministry of Health's newspaper | 15 |
  | | Government portal (maternity leave only) | 3 |
  | | National Institute of Nutrition | 2 |
  | | Ministry of Health, mother-and-child site | 1 |
  | International (104) | Pregnancy, Birth and Baby (Australian government service) | 48 |
  | | NHS (UK) | 31 |
  | | WHO | 7 |
  | | MedlinePlus (US National Library of Medicine) | 5 |
  | | RCOG (UK), ACOG (US) | 4 each |
  | | FDA (US) | 3 |
  | | Office on Women's Health (US) | 2 |

- Topics covered:
  - diet and foods to avoid, fish, caffeine, alcohol, folic acid and vitamins, weight gain;
  - exercise, sleep and tiredness, morning sickness, heartburn, stretch marks, travel, mental health;
  - baby's movements, signs of labour, hospital bag, antenatal visits, vaccinations;
  - the first days of breastfeeding, the body after birth;
  - added on 28/12/2026: visits by trimester in Vietnam, screening tests, vaccines, chronic and infectious conditions, everyday life (work, travel, beauty, household chemicals), birth, breast milk, newborn care, recovery, contraception, maternity leave.
- With a key, the entry is sent with the question as a reference, and the prompt says: follow it, do not contradict it, add no number it does not give. Without a key, the entry **is** the answer.
- Under the answer, S-034 shows "Tham khảo: <organisation> – <page title> ↗". If no entry matches, no source is shown: the answer then comes only from the model's general training. That training is broad, but no one has checked it for this app.
- Pages that could not be read were left out rather than written from memory. On 28/12/2026 these sites refused or did not answer: CDC, HSE (Ireland), NIH Office of Dietary Supplements, March of Dimes, the Vietnamese centres for disease control, and Health Canada; several older addresses on moh.gov.vn no longer open. Pages of other Vietnamese hospitals are not used (Sang, 28/12/2026): in Vietnam the sources are Thu Cuc and the Ministry of Health, with the Nutrition Institute and the Government portal. The 7 older sample answers (`LocalAnswers.TOPICS`) have no source and are used only when no entry matches.

What the model receives, and nothing else (BR-001, E-3):
- the question;
- the earlier general turns of the conversation;
- the gestational week;
- the matching public entry.

It never receives her record, readings, visits, reports, name or identifiers.

## 3. What it does not know, and how it stops

- **No diagnosis, no dose, no personal reading of results.** The classifier keeps these questions away from the model (BR-002), including her baby's weight and the findings of her own scan (D-225, proposed). The output check (`guard.py`) holds any answer that still gives a dose, reads like a diagnosis, or suggests a watch-list food without "avoid". In that case the mother sees the knowledge-base entry itself, or "I can't give a safe answer to this question here" when no entry matched (§10 Q16; D-226, proposed).
- **No figure under a source that does not give it.** An answer that follows an entry is held when it adds a figure the entry, her question or her week does not have (D-226). A figure written in words, or a wrong statement without a figure, is not caught.
- **Public articles, not the hospital's protocols.** The Thu Cuc entries come from articles on its public website. Its internal protocols, prices and schedules are not in the knowledge base. On 28/12/2026 the hosted model made up opening hours; such questions now get the fixed reply, and an answer that states hours is held (D-225).
- **Some of those articles are weak on some points.** Sentences that contradict themselves or go against WHO or Ministry of Health advice were not used, for example foods to avoid after a caesarean, "no breastfeeding in the first hours after a caesarean", or "completely safe". Two numbers still differ from other sources and need a doctor's decision: the wait after a rubella vaccine (the Thu Cuc pages say 1 month or 3 months) and how long expressed milk keeps (the Thu Cuc page gives shorter times).
- **Sources from abroad.** Advice from abroad can differ from Vietnamese practice, so visits, vaccines and maternity leave follow Vietnamese pages (D-224), and the rest leaves local details to "ask your doctor". Maternity-leave rules change with the law and need checking again.
- **More sources do not widen what it may answer.** Her own symptom or health question still goes to a nurse (BR-002), also when an entry exists on that topic, for example smoking or a sore nipple.
- **A question outside the knowledge base has no source.** The model then answers from its general training, so its figures can change from one time to the next (for example how much water to drink).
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

- `tests/unit/bot_eval_set.json`: 179 invented questions with the route each must take, and 13 sample answers for the output check. Run offline in every test run.
- `tests/unit/test_bot_knowledge.py`: checks every knowledge entry. Each must:
  - name a source from the allowed list, with an https URL and a date;
  - fit one bubble;
  - pass the output check;
  - be found by its own topic.
- `tests/unit/test_bot_live_check.py`: 53 tests written from the faults of the live check of 28/12/2026 (D-225).
- `uv run tools/bot_eval.py`: a live run against the configured model, with the same references the app sends. Run by hand; read every answer.
- Live check of the hosted chatbot by a script that types as a demo mother, never pressing "Connect to nurse":
  - 28/12/2026: 119 questions of every kind; six faults, fixed in D-225.
  - 29/12/2026, after the fix was deployed: 19 questions, mostly the ones that had failed. 17 went as intended, including the 5 danger signs, the 3 for a nurse and 2 of the 3 on opening hours. The other two were safe but unhelpful:
    - "Một ngày bà bầu uống được mấy ly cà phê?" was held by the output check;
    - "Khoa sản Thu Cúc làm việc cuối tuần thế nào?" got the off-topic reply instead of the hotline.
  - Two answers added a figure the shown source entry does not have: "tuần 27 – 36" for the Tdap vaccine and "1 – 2 ly" of coffee.
  - These points are fixed in D-226 (`tests/unit/test_bot_source_figures.py`). Of 24 stored live answers that followed an entry, the new check replaces 5, each with a figure outside its entry. Not yet tried with the live model.

## 6. How the knowledge base grows (review items 17, 18)

1. Pick a topic mothers ask about. The chatbot's AI_RESPONSE_LOG shows the general questions without an entry.
2. Read one page of a recognised medical body. Prefer the Vietnamese Ministry of Health or Thu Cuc's own material once provided, then the public obstetric hospitals, then WHO, NHS and the other bodies in §2.
3. Write a Vietnamese paraphrase:
   - under 450 characters;
   - no dose, no medicine;
   - "ask your doctor" for anything that differs by person or country.
4. Fill in `source` (organisation, page title, URL) and the date the page was read.
5. Run the tests, and have the SME review the entry before it counts as approved (§10 Q22).

The target is breadth with a source for every line, not a number of articles: 144 of the 170 entries were added on 28/12/2026 and no doctor has reviewed any of them. A knowledge library the mother browses (F-145 – F-148) stays out of scope (spec-BOT §1).
