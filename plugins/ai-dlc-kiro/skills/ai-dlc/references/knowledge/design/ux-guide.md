# UX Guide

Use this file as the review checklist for every user-facing specification, plus the format for flows and the rules for layout and state.

## Usability heuristics (review checklist)
1. **Visible system status**: loading indicators, progress, and success confirmations. The user always knows what is happening.
2. **Match with the real world**: domain language the user uses. No internal jargon in labels.
3. **User control and freedom**: undo, cancel and back. Never trap the user in a flow.
4. **Consistency**: the same action has the same label and position on every screen. Follow platform conventions.
5. **Error prevention**: disable invalid actions, use typed inputs (date pickers, selects), confirm destructive operations.
6. **Recognition over recall**: show options, recent items and defaults. Do not make the user remember between screens.
7. **Efficiency for experts**: shortcuts, bulk actions and saved preferences, kept out of the novice path.
8. **Minimal design**: every element earns its place.
9. **Recover from errors**: say what went wrong, why, and what to do next. Never show raw codes.
10. **Help at the point of need**: contextual hints, not a separate manual.

## Flow documentation
For each user flow, specify:
```
Flow: <name>
Persona: <who performs it>
Trigger: <what starts it>
Steps:
  1. <screen or state> -> <user action> -> <system response>
Success outcome: <what the user sees when done>
Error paths:
  - <condition> -> <error screen or message> -> <recovery action>
```

## Forms
- Labels above the input, never placeholder-only.
- Validate on leaving a field, not on every keystroke.
- Explain why a submit button is disabled, rather than hiding the reason.
- Group related fields with a fieldset and legend.
- Mark the optional fields; most fields are required.

## Data tables
- Sortable columns with a direction indicator.
- Filters with clear indicators and a reset.
- Pagination with a page-size choice and a total count.
- Row selection with a bulk-action bar.
- An empty state with guidance ("No results. Try changing your filters.").

## Navigation
- Primary navigation persistent, at most about seven items, current page highlighted.
- Breadcrumbs for hierarchies three or more levels deep.
- Global search, with suggestions after three characters and recent searches.

## Feedback and states
- **Loading**: skeleton placeholders on first load; spinners for actions, with a timeout message after about five seconds.
- **Success**: a confirmation near the action, dismissed after about five seconds. Do not redirect at once.
- **Error**: near its cause, with an icon as well as colour, and an actionable message.
- **Empty**: an illustration or icon, an explanation and a primary action ("No items yet. Create your first item.").
- **Confirmation**: needed for deletion, bulk operations and irreversible actions. Say what will happen; offer undo where possible.

## Information architecture
- At most three levels of primary navigation. Prefer broad categories over deep trees.
- Every page reachable within three clicks of the home screen.
- Show a summary first and detail on demand.
- Group by what the user wants to do, not by how the system is built.
- Use the user's words for labels, and test them with five or more representative users.
- Pick the sitemap pattern that matches the main workflow: hub-and-spoke for task apps, hierarchy for content-heavy sites, sequence for onboarding and checkout.

## Responsive and mobile
- Design mobile-first, then add complexity as room allows.
- Common breakpoints: about 320, 768, 1024 and 1440 px. Let the content decide where to break, not the device name.
- Layout patterns: fluid by default; adaptive fixed layouts where fluid fails; responsive is the usual combination.
- Touch targets at least 44 by 44 CSS px, with 8 px between them; 48 px for primary actions on mobile.
- On small screens: stack columns with the most important content first, move secondary navigation behind a menu, turn tables into cards.
- Performance on mobile: aim for a first load under about three seconds on a slow mobile connection; lazy-load images and content below the fold; keep the initial script payload small (under about 200 KB compressed); serve appropriately sized images.

## Anti-patterns
- Specifying only the happy path.
- A destructive action with no confirmation and no undo.
- Error messages that name a code but not a fix.
- A layout that only works at one screen width.
