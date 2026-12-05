# API Design Guide

Principles for consistent, predictable and evolvable HTTP interfaces.

## URLs
- Plural nouns for collections: `/orders`, `/users`.
- Nest to show ownership: `/users/{userId}/orders/{orderId}`. Keep it to two or three levels; flatten weak relationships.
- Kebab-case for multi-word segments: `/order-items`.
- No verbs in paths; the method carries the action. An action that is not CRUD is a POST to a sub-resource: `POST /orders/{id}/cancel`.
- Filtering, sorting and paging use query parameters: `/orders?status=pending&sort=-createdAt`.

## Methods

| Method | Purpose | Idempotent |
|--------|---------|-----------|
| GET | Read | Yes |
| POST | Create, or run a process | No |
| PUT | Replace the whole resource | Yes |
| PATCH | Partial update | Not guaranteed |
| DELETE | Remove | Yes |

## Status codes
- 200: successful read, update or action.
- 201: created; include a `Location` header.
- 204: success with no body (delete, or a put with nothing to return).
- 400: malformed request or invalid field values.
- 401: missing or invalid credentials.
- 403: authenticated but not allowed.
- 404: no such resource.
- 409: a conflict such as a duplicate or a stale version.
- 422: valid syntax but a business rule is broken.
- 429: rate limited; include a retry-after header.
- 500: unhandled server failure.

## Error envelope
Use one shape for every error: a machine code, a readable message, field-level detail and a request ID.

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "One or more fields failed validation.",
    "details": [{ "field": "email", "reason": "Must be a valid email address." }],
    "requestId": "abc-123"
  }
}
```

## Paging
- Offset paging (`offset`, `limit`) is simple but slows down on large sets.
- Cursor paging (an opaque token encoding the last key) scales better and is the default for large sets.
- Return `nextCursor` and `hasMore`; return `totalCount` only when it is cheap to compute.

## Versioning
- Path versioning (`/v1/orders`) is the most explicit; use it for public APIs.
- A media-type header version is cleaner in the URL but harder to discover.
- Do not version with a query parameter; it mixes filtering with contract selection.
- Version only for breaking changes. Adding an optional field is not breaking.

## Specifications
- Keep an OpenAPI 3.1 document as the source of truth; generate stubs and clients from it.
- For message-based interfaces, document the message schemas and channels with AsyncAPI.
- Store the specification in the repository and validate it in continuous integration.

## Hypermedia links
Add `_links` to responses where the available actions change with state (an order's lifecycle, for example). Internal service-to-service APIs seldom need them; use them for public or partner APIs where discovery matters.

## Anti-patterns
- Verbs in paths (`/getOrders`).
- A 200 status with an error in the body.
- Different error shapes on different endpoints.
- Breaking a contract without a version or a deprecation period.
