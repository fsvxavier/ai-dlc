# Accessibility: WCAG 2.1 AA

WCAG 2.1 Level AA is the default target for most products, and many jurisdictions require it. Build it in from the first wireframe; retrofitting costs far more.

## Perceivable
- **Text alternatives**: every non-decorative image has a descriptive text alternative. Complex images (charts, diagrams) get a longer description elsewhere on the page. Decorative images get an empty alternative so they are skipped.
- **Contrast**: normal text needs 4.5:1 against its background; large text (18 pt or 14 pt bold and up) needs 3:1; interface components and graphical objects need 3:1.
- **Colour is never the only signal**: pair it with an icon, a label or a pattern.
- **Media**: video has synchronised captions; audio-only content has a transcript; nothing flashes more than three times a second.

## Operable
- **Keyboard**: every function works without a pointer. Focus is visible on every interactive element (at least a 2 px outline at 3:1 contrast). Tab order follows the visual order. No keyboard traps. A skip-to-content link is the first focusable element on each page.
- **Keys by component**: buttons and links activate with Enter (buttons also with Space); checkboxes toggle with Space; radio groups move with arrow keys; tabs switch with arrows and Tab enters the panel; dialogs close with Escape and trap focus; dropdowns use arrows, Enter and Escape.
- **Time**: no time limit on an interaction, or the user can extend or switch it off. Moving or auto-updating content can be paused, stopped or hidden.

## Understandable
- Declare the page language.
- Navigation and repeated components are consistent across pages.
- No unexpected change of context on focus or input. Forms submit only on an explicit action.
- Errors are described in text, not only by a red border. Give a specific correction hint.
- Labels and instructions appear before the field, not only as placeholder text.
- For financial or legal submissions: make them reversible, verified, or confirmed.

## Robust
- Valid, well-nested markup; unique IDs.
- Use native elements first. A real button beats a generic element given a button role. Use ARIA only where native markup cannot express the meaning.

## ARIA essentials
- `role` names what an element is (dialog, alert, tabpanel, navigation).
- `aria-label` or `aria-labelledby` gives an accessible name when visible text is not enough.
- `aria-describedby` points to extra description.
- `aria-expanded` shows whether a collapsible section is open.
- `aria-hidden="true"` hides decoration from assistive technology.
- `aria-live="polite"` announces status changes such as toasts.
- `aria-required="true"` marks required fields.
- Landmarks: header (banner), navigation, main, aside (complementary), footer (contentinfo).

## Common failures

| Failure | Impact | Fix |
|---------|--------|-----|
| Missing alternative text | Screen reader says "image" with no context | Descriptive text, or empty for decoration |
| Low contrast | Unreadable for low-vision users | Meet 4.5:1 for text |
| No focus indicator | Keyboard users lose their place | Visible focus style; never remove the outline without a replacement |
| Input without a label | Inputs cannot be identified | Associate a label with every input |
| Auto-playing media | Disorienting, and it drowns out assistive speech | Require an action to play; give pause and stop |
| Pointer-only interaction | Keyboard and switch users are locked out | Keyboard handlers for every pointer action |
| Skipped heading levels | Navigating by headings fails | Use headings in order, without gaps |
| Dynamic updates not announced | Screen reader users miss changes | A live region for status messages |

## Testing
1. Run an automated scan. It catches only a share of issues, so treat it as a floor.
2. Navigate the whole product with the keyboard only.
3. Test with at least one screen reader on each major platform.
4. Check layout at 200 percent and 400 percent zoom.
5. Check colour with simulated colour-vision deficiencies (protanopia, deuteranopia, tritanopia).
