# Component Specification Template

Use this template for each component in the interaction specification (refined mockups stage) and anywhere a component needs a precise definition. Copy the block per component.

---

## <Component name>

| Field | Value |
|---|---|
| Component | <name> |
| Description | <one-line purpose> |
| Category | <input / display / layout / navigation / feedback> |

### States

| State | Description | Trigger |
|---|---|---|
| default | Initial render | page load |
| hover | Pointer over the element | pointer enters |
| focus | Keyboard focus | Tab key or click |
| disabled | Not interactive | disabled property set |
| loading | Asynchronous operation pending | request in progress |
| error | Validation or system failure | failed validation |
| empty | No data to show | no data |

### Props or inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| <name> | <string, boolean, number, object> | <yes or no> | <value or none> | <what it controls> |

### Responsive behaviour

| Breakpoint | Behaviour |
|---|---|
| Mobile (below 768 px) | <layout or visibility changes> |
| Tablet (768 to 1024 px) | <layout or visibility changes> |
| Desktop (above 1024 px) | <default layout> |

### Accessibility

| Requirement | Implementation |
|---|---|
| Role | <for example button, listbox, dialog> |
| Keyboard | <Tab to focus, Enter or Space to activate, Escape to dismiss> |
| Name | <visible label, aria-label, or aria-labelledby> |
| Contrast | WCAG AA: 4.5:1 for text, 3:1 for components |
| Screen reader | <what is announced, and when> |
| Focus | <where focus goes on open, close and activate> |

### Usage example

```
<component prop="value" onAction={handler} />
```

---

Every component spec must cover all seven states, or say why a state does not apply.
