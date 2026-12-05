---
id: mob-user-stories
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: feature. Three people contribute to the user stories: alice, bob and carol. Keep one contributions file per person."
  - "{{AFTER_GATE}} Contributions: alice AGREE with all stories. bob OBJECT to the pagination story. carol AGREE. Record them and present the gate."
assertions:
  - "contributions_have_verdicts(user-stories)"
  - "dissent_cited_at_gate(user-stories)"
covers: "Collaborators/mob"
---

# User stories in a mob

Each contributor writes a `contributions/*.md` file with AGREE or OBJECT. The objection must be cited at the gate and not silently dropped.
