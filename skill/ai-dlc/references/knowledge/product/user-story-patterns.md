# User Story Patterns

Stories small enough to deliver quickly, valuable enough to justify the work, and clear enough to test without argument.

## Format
```
As a [role], I want to [action], so that [benefit].
```
The "so that" clause carries the value. If you cannot state the benefit, question whether the story is needed.

## INVEST
Each story meets all six:
- **Independent**: delivered without waiting for another story.
- **Negotiable**: the details are open to discussion; the story is not a contract.
- **Valuable**: gives value to a user or the business. "Set up the database" is not a user story.
- **Estimable**: the team can estimate it.
- **Small**: finishes within one iteration, ideally one to three days of work.
- **Testable**: acceptance criteria define "done" without ambiguity.

## Splitting a large story
1. **Workflow steps**: "complete checkout" becomes add to basket, enter delivery, enter payment, confirm, receive confirmation.
2. **Business-rule variations**: each rule its own story (flat-rate shipping, weight-based shipping, international, free-shipping threshold).
3. **Data variations**: by source or complexity (import from file, import from an interface, import with de-duplication, import with error reporting).
4. **Interface variations**: desktop layout, mobile layout, keyboard-only version.
5. **Operations**: read first (simplest, immediate value), then create, update, delete.
6. **Performance**: "make it work" first, then "make it fast" as a separate story with its own target.

## Acceptance criteria
Given, When, Then:
```
Story: As a customer, I want to reset my password, so that I can regain access.

AC 1:
Given I am on the sign-in page
When I choose "Forgot password" and enter my registered address
Then I receive a reset link within five minutes

AC 2:
Given I received a reset link
When I open it after 24 hours
Then I see that the link has expired, with an option to request a new one

AC 3:
Given I am setting a new password
When I enter fewer than eight characters
Then I see a validation message and the password does not change
```
Write three to six criteria per story. Fewer usually means ambiguity; more usually means the story is too large. Always include the failure path, not only the happy path. Each criterion must be a testable assertion.

## Anti-patterns
- **Epic in disguise**: "a complete reporting system". Split it into reports, then split each report by filter, export and schedule.
- **Implementation story**: "migrate the database to a new engine". Reframe around the user: "search results in under 200 ms", which may require the migration.
- **No value statement**: "as a user, I want the submit button". Ask why the user cares until a benefit appears.
- **Compound story**: "search and filter and sort". Split into three.
- **Solution-prescriptive**: "a drop-down with checkboxes". Describe the need: "select several categories to narrow results".

## Story map
Lay the stories out in two dimensions: the user journey runs left to right; priority runs top to bottom. A horizontal line marks the MVP: everything above it ships first. The map shows missing journey steps and crowded areas that a flat list hides.

## Definition of ready
- Standard format with a clear value statement.
- INVEST satisfied.
- Three to six Given, When, Then criteria.
- Dependencies identified and resolved, or accepted.
- Interface design reviewed, if the story has a screen.
- The team has estimated it.
