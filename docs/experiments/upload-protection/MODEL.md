# PZ07 threat model

Scale: probability 1 = unusual prerequisite, 2 = feasible under additional
conditions, 3 = ordinary HTTP client controls the input. Impact 1 = one rejected
operation, 2 = limited disclosure or resource delay, 3 = private-photo disclosure
or sustained loss of availability. Scores compare risks within this model only.

Data flow: client -> [trust boundary: untrusted HTTP body] -> backend receive gate
-> multipart parser -> image validation -> PostgreSQL album / MinIO sources.
Nginx normally precedes backend but its presence is not an application invariant.
The selected scenario includes a directly reachable backend in a local network.

| Threat / asset / boundary | Consequence | Probability x impact and rationale | Decision |
| --- | --- | --- | --- |
| T1: excessive body -> backend upload staging | Exhaust staging before photo checks | 3 x 3 = 9: an ordinary client chooses body size; direct backend bypasses the existing 25 MiB Nginx cap | Implement an inclusive 24 MiB application gate before multipart |
| T2: concurrent individually valid bodies -> shared backend resources | Aggregate resource exhaustion | 2 x 3 = 6: requires overlapping uploads; a per-body gate is insufficient | Defer global admission/rate/timeout control; explicitly retained risk |
| T3: guessed album UUID -> private photos at API ownership boundary | Foreign-photo disclosure | 2 x 3 = 6: an account and a foreign identifier are needed | Retain existing JWT and ownership checks; real role evidence in PZ05; no new claim of testing here |
| T4: sensitive body or bearer credential -> diagnostic log | Personal-data or credential disclosure | 2 x 3 = 6: requires unsafe diagnostic output and log access | New gate records generated ID, code and numeric sizes only; check marker/credential absence |

One changed property is claimed: accepted staged body bytes do not exceed L.
This is not a bound on total process RSS, concurrent requests, Uvicorn receive
buffers or all multipart resources. During successful replay, both the gate file
and multipart temporary files can coexist. The lab uses a 64 MiB tmpfs; that is
an isolated-staging setting, not a production capacity recommendation.
