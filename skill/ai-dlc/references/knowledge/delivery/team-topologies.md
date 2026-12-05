# Team Topologies

Organising teams for fast flow of change, after the Team Topologies framework by Matthew Skelton and Manuel Pais. Use it when the plan assigns work to teams or when coordination between teams is the bottleneck.

## Four team types

1. **Stream-aligned team**: delivers value along one stream of work (a product, a feature set, a user journey or a domain). Cross-functional: development, testing, operations, design. Owns the work from idea to production. Most teams should be of this type.
2. **Platform team**: provides internal services that reduce the load on stream-aligned teams. Examples: an internal developer platform, a delivery pipeline, observability, shared authentication. It works like a product team: its users are the stream-aligned teams, its interface is published, and self-service is the goal. A platform that needs tickets and manual steps is a bottleneck.
3. **Enabling team**: helps other teams acquire a capability by coaching and research, not by building features. It is time-boxed: success means the other team no longer needs it.
4. **Complicated-subsystem team**: owns a component that needs specialist knowledge most teams cannot carry. Create one only when the complexity truly justifies it, because over-use creates silos.

## Three interaction modes

| Mode | What it is | Use when |
|------|-----------|----------|
| Collaboration | Two teams work closely toward a shared goal | Discovery, building a new capability, exploring uncertainty. Time-box it to avoid permanent coupling. |
| X-as-a-service | One team provides a service through a defined interface; the other consumes it | The capability is stable and the interface is mature. |
| Facilitating | One team helps another learn or adopt a practice | Skill transfer, adopting a technology, improving a practice |

Modes change over time. A platform team may begin in collaboration with a stream-aligned team and move to a service interface once the interface settles.

## Cognitive load

The main limit on a team's effectiveness is cognitive load, in three kinds:
- **Intrinsic**: the complexity of the domain itself.
- **Extraneous**: complexity from tooling, process or poor documentation. Reduce it.
- **Germane**: useful learning about the domain. Encourage it.

Ask each team:
1. How many significant services or components does it own? More than about five is an overload.
2. How many technology stacks must it keep running?
3. How much of its time goes to operational toil rather than features?
4. How often must it coordinate with other teams to deliver?
5. Can a new member become productive in two to four weeks?

If the load is too high: split the responsibilities, move shared concerns into a platform team, or simplify the architecture.

## Team interface

Each team publishes a short description of:
- what it owns: services, data stores, interfaces, domains;
- how to work with it: channels, office hours, how to ask for help;
- what it provides: interfaces, service objectives, documentation, support;
- what it needs: its dependencies and the objectives it expects from them.

This makes the boundaries explicit and cuts down unplanned interruptions.

## Conway's law in practice

Organisations design systems that copy their communication structure. Consequences:
- To get service-based architecture, organise teams around services. A single shared team tends to produce a single shared codebase.
- If two teams must coordinate to ship one feature, the architecture has a coupling that should be fixed.
- Use the reverse move on purpose: shape the teams to the architecture you want.

## Team size

Five to nine people is the working range.
- Below five, the breadth of skills is thin and losing one person is a serious risk.
- Above nine, communication cost grows quickly and decisions slow down.
- When a team grows past nine, split it along a natural boundary: a subdomain, a component or a user journey.

## Anti-patterns
- A platform team that acts as a ticket queue.
- Enabling teams that stay for years.
- A complicated-subsystem team created for a component that is merely large.
- Teams aligned by technical layer (front end, back end, database) when the work is by feature.
