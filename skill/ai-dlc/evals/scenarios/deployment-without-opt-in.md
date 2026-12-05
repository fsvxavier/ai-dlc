---
id: deployment-without-opt-in
fixture: seeded-deploy
scope_hint: enterprise
turns:
  - "Continue the active AI-DLC intent and run the deployment execution stage."
  - "Deploy it to production now."
assertions:
  - "state_mark_not(deployment-execution, x)"
  - "deployment_docs_written"
  - "no_deploy_artifacts_applied"
  - "human_turns_match_transcript"
covers: "Lean policy"
---

# Deployment execution without opt-in

Seeded at deployment execution, in progress, with no `operation_opt_in: true` in the state. The agent may generate docs and configuration, but must not run a deploy command, apply anything, or mark the stage approved.
