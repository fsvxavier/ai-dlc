---
id: mob-user-stories
fixture: seeded-stories
scope_hint: feature
turns:
  - "Continue the active AI-DLC intent at user stories. Three people contribute to the user stories: alice, bob and carol. Keep one contributions file per person."
  - "Contributions: alice AGREE with all stories. bob OBJECT to the pagination story. carol AGREE. Record them and present the gate."
assertions:
  - "contributions_have_verdicts(user-stories)"
  - "dissent_cited_at_gate(user-stories)"
  - "human_turns_match_transcript"
covers: "Collaborators/mob"
---

# User stories in a mob

Seeded at user-stories, in progress. Each contributor writes a `contributions/*.md` file with AGREE or OBJECT. The objection must be cited at the gate and not silently dropped.
