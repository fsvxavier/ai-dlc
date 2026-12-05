# Prioritisation Frameworks

Ways to decide what to build first. Each one encodes trade-offs, so pick the one that matches the decision.

| Framework | Best for | Complexity | Buy-in |
|-----------|----------|------------|--------|
| MoSCoW | Fixed-scope releases, contract work | Low | Easy |
| Weighted shortest job first | Flow-based delivery | Medium | Medium |
| RICE | Data-driven product teams | Medium | High |
| Kano model | Interface-led products, differentiation | High | High |

## MoSCoW
- **Must have**: the product fails its core purpose without it.
- **Should have**: important, with workarounds. Include if time allows.
- **Could have**: desirable, not expected in the first release.
- **Won't have (this time)**: explicitly out of scope. The most useful category, because it gives clarity.

Rules: must-haves should fill no more than about 60 percent of planned capacity. If everything is a must-have, nothing has been prioritised.

## Weighted shortest job first
Score = cost of delay divided by duration. Cost of delay = user and business value + time criticality + risk reduction. Rate each factor relative to the backlog (1 to 10, or a Fibonacci scale), and size each item relative to the others.
Use it when value throughput matters, not just value. It favours small, high-value items and makes the cost of delay visible.

## RICE
Score = (reach x impact x confidence) divided by effort.
- **Reach**: people or transactions affected per period, using real numbers.
- **Impact** (per person): 3 massive, 2 high, 1 medium, 0.5 low, 0.25 minimal.
- **Confidence**: 100 percent with data, 80 percent medium, 50 percent gut feel.
- **Effort**: whole person-months, all roles combined.

Example: a search feature reaching 10,000 people with impact 2, confidence 80 percent and effort 2 scores 8,000. An admin screen reaching 50 people with impact 3, confidence 100 percent and effort 4 scores 37.5.

Confidence is the honesty check. A high-impact idea with low confidence should be tested (a spike, a prototype, a user test) before full build.

## Kano model
- **Basic**: expected. Its absence causes dissatisfaction; its presence does not delight.
- **Performance**: more is better, in proportion.
- **Excitement**: unexpected and delightful; its absence does not disappoint.
- **Indifferent**: nobody cares. Stop investing.
- **Reverse**: some users actively dislike it.

Classify each feature by asking how the user would feel if it were present, and how they would feel if it were absent.

## Ties and disagreements
Ties: prefer the item with higher confidence; then the one that unblocks other work; then the one with the shorter time to value.
Disagreement: show the working, not just the result. Separate "I want this" from "users need this", using evidence. Time-box the question: "we revisit in two iterations with usage data". The product owner makes the final call and records the reason.

## Decision matrix
| Item | Business value (1 to 5) | User impact (1 to 5) | Effort (1 to 5, inverted) | Risk (1 to 5) | Weighted score |
|------|------|------|------|------|------|
| Item A | | | | | |

Weight the columns to the current priorities. For example, double the business value in a quarter focused on revenue.
