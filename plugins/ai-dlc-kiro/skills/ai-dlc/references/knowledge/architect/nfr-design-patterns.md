# Non-Functional Design Patterns

These patterns close the gap between "it works" and "it works reliably at scale". Apply them where the failure-mode analysis or the NFR targets call for them.

## Caching

### Placement
| Scenario | Where | TTL | Invalidation |
|----------|-------|-----|--------------|
| Static assets | Edge / CDN | Long, 24 hours or more | Version hash in the URL |
| Read-heavy API responses | Gateway or reverse proxy | 5 to 15 minutes | Event-driven purge |
| Query results | Application-level cache | 1 to 5 minutes | Write-through or explicit delete |
| Session data | Distributed cache | Session lifetime | Delete on logout |
| Aggregations | Pre-computed store | Scheduled | Rebuild on source change |

### Strategies
- **Cache-aside (lazy loading)**: the default. Read: check cache, on a miss read the store and populate. Write: write the store, then invalidate.
- **Write-through**: writes go to the cache and synchronously to the store. Consistent, slower writes; suits read-heavy data.
- **Write-behind**: writes are batched to the store asynchronously. Fast writes, but data is lost if the cache fails before the flush. Only where brief inconsistency is acceptable.

### Rules
- Always set a TTL. An unbounded cache becomes a stale store.
- Never cache error responses unless the TTL is very short.
- Never cache data that must be strongly consistent across requests.
- Protect against thundering herds on cold start with warm-up and request coalescing.
- Watch the hit ratio: below about 80 percent the cache is not helping; read-heavy paths target above 90 percent.

## Circuit breaker
States: **closed** (normal, counting failures), **open** (fail fast, return fallback, wait for reset timeout), **half-open** (let a few probes through; success closes it, failure reopens it).
- Typical values: 5 consecutive failures to open, 30 seconds open, 3 probes half-open.
- One breaker per dependency, never global. Log every state change.

## Bulkhead
Isolate dependencies so one failure cannot exhaust shared resources: separate thread pools, connection pools or processes per dependency. Size each to the dependency's expected throughput plus a buffer; too small rejects good traffic, too large defeats the purpose.

## Retry with backoff
- Exponential delay with jitter: for example 100, 200, 400, 800 ms plus random jitter. Jitter is mandatory; without it, clients retry in lockstep.
- Cap retries at three to five.
- Retry only transient failures: 429, 500, 502, 503, 504, connection timeouts and resets. Never retry 400 or 403.
- Retried operations must be idempotent. Use idempotency keys.

## Timeouts
Every external call has a timeout. Typical: connect 5 s, read 30 s, total 60 s. Adjust to the operation, but never leave one unbounded.

## Rate limiting
- Algorithms: token bucket (allows controlled bursts), sliding window (smooth, no boundary bursts), fixed window (simplest, allows double bursts at the boundary).
- Apply at the gateway for external consumers and per user or tenant for fairness.
- Respond with 429 and a retry-after header. Expose remaining quota and reset time in headers.

## Load balancing and health checks
- Round robin for identical instances; least connections for variable request durations; weights for unequal capacity; consistent hashing for affinity.
- Shallow health checks (process is up) route traffic. Deep checks (dependencies reachable) feed alerting. Do not route on deep checks, or one dependency outage empties the pool.

## Connection pooling
Keep a minimum warm pool, cap the maximum, time out waits for a connection (about 5 s), close idle connections (about 10 min) and recycle by age (about 30 min) to avoid stale connections.
Sizing: pool size = requests per second x average request duration in seconds x 1.5.

## Graceful degradation
Map every dependency to a tier before launch:
1. **Critical path** (authentication, core transaction): must always work.
2. **Important** (recommendations, notifications, analytics): degrade with cached data, defaults or queued work.
3. **Nice to have** (social or cosmetic features): switch off under pressure with a feature flag.

Degradation options: feature flags, stale cache with a freshness note, defaults, queue writes for later, read-only mode.

## Anti-patterns
- Retries without backoff, jitter or a cap.
- Caches with no TTL.
- One global circuit breaker.
- Deep health checks behind a load balancer.
- Synchronous calls chained across five services on a user request path.
