# Before-debugger hypotheses

Baseline: 422997977b02c4298c2d4a6bdd88e17bf3f32bea. Real Edge at 1366x768,
HTTP frontend on 127.0.0.1:15095. No DOM or API substitutions.

Initial user-action probe (three repeats): clicking privacy section 1 or 9 leaves
section 4 current; clicking section 21 works. Hashes and scrolling change, and no
JavaScript exception is raised. No deliberate defect was inserted.

Before opening the debugger:

| Hypothesis | Distinguishing observation |
|---|---|
| H1: a link maps to the wrong heading | Compare link hash, section ID and actual heading position after the click. |
| H2: scrolling fails or the click is prevented | Check location.hash, scrollY and the requested heading's viewport position. |
| H3: current-section selection uses a different viewport boundary from anchor scrolling | Pause setCurrent on the wrong section; inspect the caller's observer entries/rootBounds and the requested heading position. |

The cause will be accepted only after the actual breakpoint observation. Prior
missing-IntersectionObserver and syntax defects are not reused as new discoveries.
