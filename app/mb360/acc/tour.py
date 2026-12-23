"""ACC FR-030, D-188 (proposed): the app tour, shown over the mother's own screens. The same steps for every mother."""
COOKIE = "mb360_tour"   # set after pregnancy setup, or again from Profile: the next Home starts the tour once
# (tab, what is lit: the first selector found, else the tab alone, when she needs it, what she does, how, urgent line)
STEPS = (
    ("home", "[data-daily-mood]", "Every day", "Write a diary for your baby", "Tap a face, then write a few lines. You can add a photo of your bump and your weight.", None),
    ("home", ".home-visit", "When you need a check-up", "See and book your visits", "Your next visit and the ones your doctor asks for are here. You book in the app.", None),
    ("home", "[data-report-cta]", "When something feels wrong", "Tell a nurse", "Choose a symptom or enter the value you measured, then send it. A nurse at Thu Cuc reads it and answers.", "In an emergency, call 115 first."),
    ("home", "[data-baby-values] .tile", "After each visit", "See your baby's values and yours", "Thu Cuc sends the results here, you do not type them again. Tap a box to see earlier visits.", None),
    ("timeline", ".growth", "Every week", "See how your baby grows", "Open it to see how big your baby is this week. Past diary entries and ultrasound images are here too.", None),
    ("chatbot", ".composer-wrap", "When you have a question", "Ask the chatbot", "Food, sleep, daily activities: just ask. When it is about your own health, the chatbot offers to send it to a nurse.", None),
    ("doctor", ".notice-card, .quiet-state", "When you see a red number", "Read what your doctor and nurse sent", "Answers, visit results and visit reminders all come to Notifications. The red number counts what you have not read.", None),
    ("profile", "[data-tour-profile]", "When you forget how", "Open Profile", "See this guide again here. You can also save your diary as a PDF album.", None),
)
# the last card, on Home: (when, what, icon)
REMEMBER = (("Every day", "Write your diary", "pen"), ("Something feels wrong", "Tell a nurse", "pulse"),
            ("You have a question", "Ask the chatbot", "chat"), ("Emergency", "Call 115", "phone"))


def start(request, tab: str) -> int:
    """The step this screen opens the tour at (len(STEPS) + 1 = the last card, on Home); 0 = no tour here."""
    asked = request.query_params.get("tour") or ("1" if tab == "home" and request.cookies.get(COOKIE) == "1" else "")
    tabs = [s[0] for s in STEPS] + ["home"]
    return int(asked) if asked.isascii() and asked.isdigit() and 1 <= int(asked) <= len(tabs) and tabs[int(asked) - 1] == tab else 0
