# Wireframing Guide

Wireframes set the layout, hierarchy and interaction flow before visual design or build starts. They expose structural problems while changing them is still cheap.

## Fidelity

- **Low** (sketch): for early ideation and comparing layouts quickly. Boxes, lines and placeholder text, no colour. Spend five to fifteen minutes a screen; past fifteen, you are over-investing.
- **Mid** (structural): for content hierarchy, information architecture and navigation. Real labels, approximate spacing, greyscale. About thirty to sixty minutes a screen.
- **High** (interactive prototype): for user testing, handover to build, and checking complex interactions. Real copy, accurate spacing, clickable states. Two to four hours a screen.

Start at the lowest fidelity that answers the current question. Do not move to high fidelity until the low-fidelity concept is validated.

## Layout patterns
- **F-pattern** (content-heavy pages, search results, dashboards): critical content top-left and down the left edge.
- **Z-pattern** (landing pages, sign-up): logo top-left, call to action top-right, key message bottom-right.
- **Card grid** (catalogues, dashboards, galleries): each card scannable and actionable on its own.
- **Split view** (comparison, master-detail, editor with preview).

## Components to define early
- Navigation: top bar, side navigation, breadcrumbs, tabs.
- Data display: tables, cards, lists, detail panels.
- Input: text fields, selects, checkboxes, date pickers, file upload.
- Feedback: alerts, toasts, progress, empty states.
- Actions: primary, secondary and destructive buttons, links, menus.

Consistency rules: one primary action per section; navigation and actions in the same place on every screen; a single spacing scale (for example 4, 8, 16, 24, 32, 48 px).

## Wireframe every state
Each screen has five states. Draw all of them.
1. **Empty**: first use with no data. Explain what will appear and offer the first action. Never a blank table.
2. **Loading**: skeleton placeholders or a spinner, inline rather than a full-page block.
3. **Populated**: normal use with real data. Most wireframes show only this one.
4. **Error**: network failure, validation failure, denied permission. Explain in plain language and give the next step. No raw codes or stack traces.
5. **Edge**: incomplete data, very long text, one item versus many, a maximum reached. Test with 0, 1, 5, 100 and 10,000 items, and with very short and very long text, special characters and missing optional fields.

## Review checklist
- All five states present.
- Navigation consistent across screens.
- Most important information most prominent.
- Interactive elements obviously clickable or tappable.
- Mobile and desktop layouts considered, even if only one is drawn in detail.
- Accessibility notes present: tab order, heading levels, alternative text.
- Edge cases recorded: long names, missing data, permission variations.

## Common mistakes
- Only the happy path with ideal data.
- Placeholder text that hides layout problems.
- Leaving the mobile layout until build.
- Treating the wireframe as the final design instead of a prompt for feedback.
- Not annotating what happens on click, hover or swipe.
