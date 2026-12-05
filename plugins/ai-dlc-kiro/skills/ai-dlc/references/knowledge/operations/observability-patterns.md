# Observability Patterns

Visibility into system behaviour through metrics, logs and traces, so problems are diagnosed quickly and found early.

## Three pillars

### Metrics
Numbers aggregated over time. Cheap, low cardinality; the basis for alerts and dashboards.
- Counters only go up; gauges go up and down; histograms record distributions.
- Use the platform's custom-metric format for values from functions and containers.
- Emit business metrics too: orders per minute, payment failures per hour, sign-ups per day.

### Logs
Timestamped records of discrete events. High volume and cardinality.
- Structured (JSON) with consistent fields: timestamp, level, request ID, service, message.
- Correlate across services with a request or trace ID passed in headers.
- One log group per service and environment.

### Traces
The end-to-end path of one request through several services, with the latency of each step.
- Instrument the platform's SDK calls, then add segments for business logic, database queries and outbound HTTP calls.
- Use the trace map to see dependencies and find latency.
- Add indexed annotations for the keys you search by (customer, order status, region), and unindexed metadata for detail.

## Four golden signals
For every service:
1. **Latency**: percentiles (p50, p95, p99), for successful and failed requests separately.
2. **Traffic**: requests per second, messages per second, active connections.
3. **Errors**: explicit (5xx) and implicit (wrong answers, timeouts, retries).
4. **Saturation**: how full it is: CPU, memory, disk I/O, connection pools, function concurrency against its reserved limit.

## Dashboards
- One per service, with the golden signals at the top.
- Show dependency health: downstream latency, database connections, queue depth.
- Derive rates in the query layer (error rate = errors / (errors + successes)).
- Use one layout for all services. Every dashboard has an owner.

## Alarms
- Alert on symptoms, not causes: "error rate above 1 percent", not "CPU above 80 percent".
- Use composite alarms so that several conditions must hold together.
- Avoid single-point alarms; require several of the last few data points, so transient spikes do not page anyone.
- Severity tiers: P1 pages the on-call engineer; P2 alerts the team channel and is fixed within hours; P3 opens a ticket for the next sprint.

## Tracing setup
- Enable tracing at the edge (gateway), at the functions, the containers and the queues.
- Use sampling to control cost: keep every error trace and a fraction of normal traces.
- Filter by service and response time to find slow traces.

## Log queries
Useful patterns when troubleshooting:
- error count over time, bucketed into five-minute windows;
- slowest requests, by duration;
- request count by status code;
- cold-start impact on functions: average and maximum duration, with initialisation time.

## Anomaly detection
Use it on latency and error rates with stable patterns. A band of about two standard deviations is a common start. Combine it with static thresholds: anomaly detection catches slow drift; static thresholds catch sudden failure.

## Retention
- Route all logs to one store with consistent naming by service and environment.
- Keep development logs about 30 days, staging about 90 days, and production one to three years or as compliance requires.
- Archive older logs to cheaper storage.

## Synthetic monitoring
- Scripted checks run on a schedule (every one to five minutes) against critical journeys: sign-in, placing an order, viewing the dashboard.
- A failing synthetic check is a P1: the user-facing path is broken.
- For UI-heavy products, add visual comparison of screenshots.

## Anti-patterns
- Alerts on causes that do not affect users.
- Logs without a correlation ID.
- Personal data or credentials in logs.
- Dashboards with no owner and no use.
