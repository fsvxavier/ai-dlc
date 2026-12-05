# Requirements: Inventory API

## Functional Requirements
- FR-001: The API lists stock levels per SKU. [source: user request]
- FR-002: The API reports SKUs below a threshold. [source: user request]
- FR-003: Listings are paginated, 50 items per page by default. [source: user request]

## Non-Functional Requirements
- NFR-001: A listing request answers in under 300 ms for 10,000 SKUs. [source: user request]
