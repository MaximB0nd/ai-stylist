# Predictions before CDP localization — 2026-12-26

New observed symptom on unmodified 2b0a1e8: at 1920x1080, clicking privacy
sections 13 and 17 selects section 21. All six links passed at 1366x768.
The requested hash and existing target ID are correct. Raw initial exploration
is retained separately, before this localization or any product correction.

H1 — the screenshot samples a transition that has not settled.
Prediction: later samples (1000/1500 ms) differ from the early sample or eventually
select the requested target. Reject if the final scrollY/current pair is stable.

H2 — another page script overwrites a correct section choice.
Prediction: a selection of 17 is followed by a different writer/call stack.
Observe setCurrent decisions and the deciding updateCurrent frame.

H3 — the end-of-document rule selects the last section regardless of anchor intent.
Prediction: in updateCurrent, atBottom is true, remaining scroll is zero,
location.hash identifies 17, but current.section.id is 21 before the DOM update.
This must be shown by a real debugger pause on the original source.

Contract: an explicit anchor transition marks its requested section, including
when native scrolling is limited by the document boundary. Manual scrolling
continues to select the section implied by the viewport; it is a separate action.
