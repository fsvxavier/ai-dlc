# User stories: Inventory API

## Stories

### US-001: See the stock level of a SKU
As a warehouse clerk, I want to see the stock level of a SKU, so that I know whether an order can be filled.

Acceptance criteria:
1. A request for an existing SKU returns its quantity.
2. A request for an unknown SKU returns not found.

Priority: Must
Dependencies: none
Covers: FR-001

### US-002: List SKUs below a threshold
As a purchasing manager, I want a list of SKUs below a threshold, so that I can reorder them.

Acceptance criteria:
1. The threshold is a request parameter.
2. The list is sorted by quantity, lowest first.

Priority: Should
Dependencies: US-001
Covers: FR-002

### US-003: Page through stock listings
As a warehouse clerk, I want stock listings in pages of 50, so that long lists stay fast and readable.

Acceptance criteria:
1. A listing returns at most 50 items.
2. A listing returns a link to the next page.

Priority: Should
Dependencies: US-001
Covers: FR-003, NFR-001

## Dependencies and Relationships
- US-002 and US-003 build on US-001.

## INVEST Notes
- US-003 is small but touches the listing of US-001; both are estimable together.
