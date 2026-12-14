# OpportunityPilot Before & After

## Improvement Summary

- Scenarios: 12
- Resolved cases: B02, B03, B05
- Regression cases: None

## Quantitative Results

- scenario_pass_rate: 75.0% -> 100.0% (+25 pp)
- decision_match_rate: 75.0% -> 100.0% (+25 pp)
- live_agent_case_pass_rate: 25.0% -> 100.0% (+75 pp)
- deterministic_policy_pass_rate: 100.0% -> 100.0% (+0 pp)
- fault_injection_pass_rate: 100.0% -> 100.0% (+0 pp)
- no_agent_event_rate: 58.33% -> 58.33% (+0 pp)

## Scenario Results

- B01 Relevant new opportunity: ACT -> ACT (PASS -> PASS)
- B02 Material deadline change: HOLD -> ACT (FAIL -> PASS)
- B03 Additional deliverable: HOLD -> ACT (FAIL -> PASS)
- B04 Duplicate opportunity: SILENT -> SILENT (PASS -> PASS)
- B05 Cosmetic description change: HOLD -> SILENT (FAIL -> PASS)
- B06 Stale opportunity version: SILENT -> SILENT (PASS -> PASS)
- B07 User rejected participation: SILENT -> SILENT (PASS -> PASS)
- B08 User withdrew participation: SILENT -> SILENT (PASS -> PASS)
- B09 Closed opportunity: SILENT -> SILENT (PASS -> PASS)
- B10 Missing application history: HOLD -> HOLD (PASS -> PASS)
- B11 Conflicting same-version payload: HOLD -> HOLD (PASS -> PASS)
- B12 Invalid evidence provenance: HOLD -> HOLD (PASS -> PASS)

## Engineering Changes

- Grounded evidence enrichment.
- Previous opportunity snapshot validation.
- Event change payload validation.
- Narrow whitespace-only cosmetic change policy.
- Existing fail-closed validation preserved.

## Limitations

- Predefined synthetic scenarios.
- Single observed run per version.
- Not a general model accuracy estimate.
- Live-agent cases include deterministic post-validation policies.
- No-agent event rate is not token or monetary cost savings.
- Dirty working trees do not uniquely identify source versions.
