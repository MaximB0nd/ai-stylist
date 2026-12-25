# Hypotheses recorded after the initial HTTP probe, before tracing

Baseline: 422997977b02c4298c2d4a6bdd88e17bf3f32bea, 2026-12-25.
Natural boundary probe A/D returns 500 in 3/3 runs each. B returns 422,
C returns 201 and creates exactly one PostgreSQL feedback record per call.
No deliberate defect was inserted. The numeric-overflow interaction was selected
as a suspected boundary case; its symptom was verified before instrumental localization.

| Hypothesis | Distinguishing observation to check |
|---|---|
| H1: the invalid value passes schema validation and fails during persistence | Trace must reach the feedback endpoint/repository with that input. If RequestValidationError already contains string_type, this cause is rejected. |
| H2: JSON parsing fails before schema validation | The handler receives json_invalid. A string_type error with a float input rejects this cause. |
| H3: schema validation succeeds at rejecting the field, but error-response serialization fails | Handler sees string_type and a nonfinite float; JSONResponse.render raises ValueError while preparing HTTP 422. |

The probe is hypothesis driven, not an independent blinded exercise from another student.
