"""D-221 (proposed): the texts of the 3D guide "How to measure" (S-025A, S-051), one guide per metric she measures at home.

A step: title, the right way, the usual mistake (None when there is none), and what the picture points at in each of the two.
static/measure-3d.js draws step n of guide k from the same order, so a step added here needs its pose and points there.
The wording waits for the hospital's approval; it gives no threshold and judges no value.
"""

GUIDES = [
    ("bp", "Blood pressure", "How to measure blood pressure", [
        ("Sit back comfortably", "Rest for 5 minutes before you measure. Lean back in the chair, both feet flat on the floor.",
         "Leaning forward or crossing your legs can make the reading higher than it is.",
         ["Back against the chair", "Both feet flat"], ["Back not supported", "Legs crossed"]),
        ("Rest your arm at heart level", "Lay your whole arm on the table, palm up and relaxed. Your upper arm is level with your heart.",
         "An arm lower than the heart can make the reading higher than it is.",
         ["Level with the heart", "Palm up"], ["Arm lower than the heart"]),
        ("Wrap the cuff around your upper arm", "Wrap it on bare skin, the lower edge 2 – 3 cm above the elbow. Snug, with room for one finger.",
         "A cuff over the elbow does not measure correctly.",
         ["Bare upper arm", "2 – 3 cm above the elbow"], ["Over the elbow"]),
        ("Sit still and press start", "Press the button on the device. Breathe evenly and do not talk until the reading shows.",
         "Talking or moving while it measures can make the reading wrong.",
         ["Press this button", "No talking"], ["Talking"])]),
    ("glu", "Blood glucose", "How to measure blood glucose", [
        ("Wash and dry your hands", "Wash your hands with soap and dry them well. Put a new test strip in the device.",
         "Wet hands, or sugar left on them, can make the reading wrong.",
         ["Clean, dry finger", "New test strip"], ["Hand still wet"]),
        ("Prick the side of a fingertip", "Use a new needle and prick the side of the fingertip. Change finger each time.",
         "The middle of the fingertip hurts more.",
         ["Side of the fingertip"], ["Middle of the fingertip"]),
        ("Touch the strip to the drop", "Touch the tip of the strip to the drop of blood; it draws up what it needs.",
         "With too small a drop the device shows an error. Take a new strip and measure again.",
         ["Strip touches the drop"], ["Drop too small", "Device shows an error"]),
        ("Read and write down the number", "Write the number with its time: fasting, 1 hour or 2 hours after a meal.", None,
         ["Reading, mmol/L"], [])]),
    ("uri", "Urine protein", "How to test urine protein", [
        ("Collect midstream urine", "Let the first part go, then collect the middle part in a clean, dry cup.", None,
         ["Collect the middle part"], []),
        ("Dip the strip and take it out", "Dip all the colour pads, take the strip out at once and tap it on the edge of the cup.",
         "Left too long in the cup, the colours wash out and the result is wrong.",
         ["Dip, then take it out"], ["Dipped too long"]),
        ("Lay the strip flat and wait", "Wait for exactly the time written on the box.",
         "Held upright, the strip lets the colours run into each other.",
         ["Strip lies flat"], ["Colours run together"]),
        ("Compare with the colours on the box", "Compare in good light, choose the closest colour and write down the result.", None,
         ["Which colour is closest?"], [])]),
    ("tmp", "Temperature", "How to measure temperature", [
        ("Put the thermometer in your armpit", "Dry your armpit. Put the metal tip in the middle of it, touching the skin.", None,
         ["Tip in the middle of the armpit"], []),
        ("Close your arm and wait", "Press your arm against your body and sit still until the thermometer beeps.",
         "A loose arm makes the reading lower than it is.",
         ["Arm against the body"], ["Arm is loose"]),
        ("Read the number", "Take the thermometer out, read the number and write it down. Clean the tip after use.", None,
         ["Read the number here"], [])]),
    ("hr", "Heart rate", "How to count your heart rate", [
        ("Rest for 5 minutes", "Lean back and breathe evenly. Do not count just after walking or climbing stairs.", None,
         ["Back against the chair"], []),
        ("Find the pulse at your wrist", "Turn your palm up. Put your index and middle fingers on the wrist, below the thumb.",
         "Do not use your thumb: it has a pulse of its own.",
         ["Two fingers on the wrist"], ["Using the thumb"]),
        ("Count for 60 seconds", "Count the beats for one full minute, then write the number down.",
         "It is easy to lose count while talking.",
         ["Count for 60 seconds"], ["Talking"])]),
    ("wt", "Weight", "How to weigh yourself", [
        ("Put the scale on a hard floor", "Keep it on a flat, hard floor and wait until it shows 0.",
         "On a soft rug the number is not right.",
         ["Flat, hard floor"], ["Soft rug"]),
        ("Stand still in the middle", "Take off your shoes. Stand straight, weight on both feet, arms relaxed.",
         "Leaning, or standing on one leg, keeps the number jumping.",
         ["Weight on both feet"], ["Body leaning"]),
        ("Weigh at the same time of day", "Best in the morning, after using the toilet and before eating.", None,
         ["Write down this number"], [])]),
]
TITLES = {key: title for key, _, title, _ in GUIDES}
STEPS = {key: len(steps) for key, _, _, steps in GUIDES}


def texts(t) -> dict:
    """What the page hands to measure.js, in the language of the page."""
    from .alr.thresholds import URINE_SCALE
    return {"guides": [{"id": key, "n": t(metric), "steps": [
                {"t": t(title), "ok": t(ok), "no": t(no) if no else "", "lb": [[t(x) for x in good], [t(x) for x in wrong]]}
                for title, ok, no, good, wrong in steps]} for key, metric, _, steps in GUIDES],
            "scale": [t(x) for x in URINE_SCALE], "shows": t("The device shows 118/76"), "step": t("Step"),
            "next": t("Next step"), "done": t("Back to the form"), "fail": t("This phone cannot show the 3D picture. You can still read every step below.")}
