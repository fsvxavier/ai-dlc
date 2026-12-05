# Interaction Design Patterns

Reusable answers to common interaction problems. A familiar pattern cuts the learning curve and the build effort. Use a new pattern only when the familiar one fails the task.

## Navigation
- **Top bar**: three to seven top-level sections, with the logo as home link, the user menu and search. On small screens it collapses into a menu or a bottom tab bar.
- **Side navigation**: many sections or deep hierarchies, admin tools. Collapsible to icons. Highlight the active section; allow nested items to expand.
- **Breadcrumbs**: deep hierarchies such as catalogues, file trees and documentation. Each ancestor is a link. Never the only way to navigate.
- **Bottom tab bar** (mobile): three to five primary sections. More than five needs an overflow. The active tab uses a filled icon and label.

## Forms
- **Inline validation**: check when the user leaves a field. Show valid fields as valid. Put the message under the field. Be specific: "Password must be at least 8 characters", not "Invalid input".
- **Multi-step forms**: show progress with step labels; allow going back without losing data; end with a summary to review before submitting; keep each step to one logical group.
- **Autosave**: save drafts automatically; show the status ("Saved", "Saving", "Unsaved changes"); give explicit save and discard for critical data.

## Dialogs
- Use a dialog to confirm a destructive action, collect a small focused input, or require acknowledgement of a critical alert.
- Do not use one for large content, for optional information (use inline expansion or a tooltip), or nested inside another dialog.
- Implementation: trap focus while open; close on Escape; close on backdrop click except for critical confirmations; return focus to the trigger; stop background scrolling.

## Progressive disclosure
Show the essentials first; reveal detail on demand through accordions, "show more" links, "advanced options" toggles and contextual hints. Every screen has a clear primary action. If the user is overwhelmed, the screen shows too much.

## Long lists
- **Infinite scroll**: suits feeds and galleries. Show a loading indicator at the bottom; offer a back-to-top control. It breaks the back button, hides the footer and loses scroll position.
- **Pagination**: suits search results, tables and listings. Show the count and position ("Showing 1 to 20 of 347"), previous and next, first and last, and the pages nearby. Keep filters and sort across pages.

## Drag and drop
Use it for reordering, boards and uploads. Always offer a non-drag alternative (move up and down controls, keyboard shortcuts). Show a grab cursor, a clear drop target and a preview of the dragged item. Offer undo straight after the drop.

## Micro-interactions
Button press feedback, toggle transitions, a brief success check, content-shaped skeleton loaders, and the pull-to-refresh spinner on mobile.
- Keep animations under about 300 ms.
- Ease out on entry and ease in on exit; linear motion feels mechanical.
- Respect the user's reduced-motion setting.

## Error prevention
- Confirm destructive actions (delete, overwrite, send).
- Prefer undo to confirmation when the action can be reversed.
- Disable invalid options rather than showing an error after the choice.
- Pre-fill sensible defaults.
- Show the expected format inline ("DD/MM/YYYY"), not only in the error.

## Responsive breakpoints
- Mobile: 320 to 767 px, single column.
- Tablet: 768 to 1023 px, two columns, collapsible side navigation.
- Desktop: 1024 to 1439 px, full layout.
- Large desktop: 1440 px and up, with a maximum content width of about 1200 px.
- Design mobile-first with fluid grids and relative units. Test at the boundaries and mid-points, because a layout can break at 900 px between two breakpoints.
- Touch targets: at least 44 px on mobile.

## Anti-patterns
- Nested dialogs.
- Drag-only reordering with no keyboard route.
- Animations that block the user from acting.
- Infinite scroll for data the user must compare or return to.
