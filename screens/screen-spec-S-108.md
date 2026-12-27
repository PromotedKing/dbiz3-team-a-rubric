# Screen Spec: S-108 Calls with mothers

| Field | Value |
|---|---|
| Screen ID | `S-108` (new ID, not in the DBIZ2 Screen List — D-219, proposed; screens owner Chi to confirm) |
| Screen name | Calls with mothers (state 1: a new call and my calls; state 2: the draft or the saved note of one call) |
| Actor | Nurse (web) |
| Priority | Could |
| Belongs to module | `spec-CLI.md` (FR-049, BR-031) |
| Mockup image | `img/S-108.png` (both states; screenshots of the built app with the invented sample call and a stand-in for the AI service, 27/12/2026; Chi to review) |
| Status | Built 27/12/2026 (D-219, proposed) |

## 1. Purpose

After a phone call with a mother, the nurse keeps a short note she has checked, without writing it from nothing.

**Shown when:** a nurse clicks "Calls" in the menu, or "Summarise a call ›" on `S-064` (the mother is then already chosen). The head nurse and the doctors have no menu item.

**The user leaves this screen when:** another menu item is clicked; from state 2, "← Calls with mothers" goes back to state 1.

## 2. Mockup

![S-108, built](img/S-108.png)

The line "Cân nặng 62 kg" in the picture was put there on purpose, to show how a line that is not in the call is marked.

## 3. Element inventory

| # | Element | Type | Content / data source | Required | Validation |
|---|---|---|---|---|---|
| 1 | "Mother" | Select | User Account | Yes | a mother |
| 2 | "Recording of the call" | File | — | #2 or #3 | mp3, m4a, wav, ogg, webm, flac, read from the first bytes of the file; ≤ 25 MB; not shown when no service can listen |
| 3 | "Or paste the words of the call" | Text area | — | #2 or #3 | ≤ 60,000 characters |
| 4 | "Use the sample call" | Link | an invented call | No | only on the demo |
| 5 | "I told the mother … and she agreed." | Checkbox | — | Yes, for #7 | without it nothing is sent or stored; kept with the note (who, when) |
| 6 | What is sent to the AI service | Text | static | No | — |
| 7 | "Summarise the call" | Button | — | Yes | shows "Writing the draft…" while it works. #2 – #7 are hidden for a mother who has not turned the switch on (`S-103`), and refused by the server |
| 7a | "Write the note myself, without AI" | Button | — | Yes | always there; opens state 2 with empty headings, nothing of the call is sent or kept |
| 8 | "My calls" | List | her drafts first, then her latest saved notes; 20 at most | No | "No calls yet." when none |
| 9 | State 2: "Danger signs mentioned in the call" | Card | the chatbot's danger list (`spec-BOT.md` FR-011) | No | each sign with the sentence it was said in; not shown when none; opens no case |
| 9a | State 2: "Also named in the call: …" | Text | signs the mother denied, or named only in advice (`spec-CLI.md` BR-031 (6)) | No | not shown when none |
| 9b | State 2: "the machine may have misheard it" | Text beside a sign | a sign in the draft but not in the words | No | the sentence as the machine wrote it |
| 10 | State 2: five headings | Text areas | the draft, one point per line | at least one line | ≤ 20 lines of 500 characters each |
| 11 | State 2: the passage under each heading | Text | the call; "Not found in the call: check it" | No | a line without a passage, or with a number that is not in it |
| 12 | State 2: "The words of the call" | Card | as they were said; stays in sight while scrolling on a wide window | Yes | read only |
| 12a | State 2: "Words that make no sense" | List | the draft; only words that are in the call | No | not shown when none, nor on a saved note |
| 12b | "[?]" before a line | Text | the speech service was not sure of it | No | recordings only |
| 13 | "Checked, save to her record" / "Delete this draft" / "Summarise again" | Buttons | the last one only when there is no draft yet | Yes | — |

## 4. States

| State | What the user sees | Trigger |
|---|---|---|
| She has not allowed it | "This mother has not allowed AI summaries of her calls. Write the note yourself." and #7a only | the switch on `S-103` is off |
| No AI service | the form without #2; the button reads "Write the note" | no key on the server |
| The AI did not answer | the words are kept, empty headings, "Summarise again" | the service failed or wrote nothing usable |
| The recording could not be read | the form again with the reason; nothing is stored | the service failed |
| Too long for the AI | empty headings and the words | more than 12,000 characters |
| Too many requests | "Wait a minute, then try again." | limit for one nurse |
| Saved | the note, who checked it and when; no form | "Checked, save to her record" |
| Not allowed | 403 | a doctor; a nurse off shift (when sending); another nurse's draft |

## 5. Open questions

- Recording a call, sending it out, how long it is kept, what cannot be masked, and whether danger words should open a case: `spec-CLI.md` §10 Q44.
