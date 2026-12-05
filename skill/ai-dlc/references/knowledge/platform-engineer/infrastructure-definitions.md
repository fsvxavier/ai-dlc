# Infrastructure Definitions: Practices

Practices for writing infrastructure definitions that are maintainable, secure and testable. They apply to any definition language. Where a practice names a kind of resource, read it as the platform's equivalent.

## Building blocks, from lowest to highest level
- **Raw resource**: a direct wrapper around one platform resource. Use it only where the higher level does not expose a property you need. You set everything yourself.
- **Curated construct**: a maintained building block with safe defaults and helpers, such as "grant read access to this function". Preferred for most work, because it encodes the platform's best practice.
- **Pattern**: a larger building block that combines several resources, such as an API with its function and logging. Use it when it fits exactly. If you need heavy customisation, drop to curated blocks.

## Structure
- One building block per logical unit: a service, a data stage, a monitoring set. Do not bundle unrelated resources.
- Accept dependencies as inputs. Do not create shared resources inside a block.
- Type the inputs as interfaces, not concrete types, so blocks can be connected across stacks.
- Expose outputs as read-only values.
- Mark optional inputs and state their default.

A typical layout:
```
/infrastructure
  /entry         # application entry point and environment configuration
  /blocks        # reusable building blocks
  /stacks
    network      # network zones, subnets, access rules
    data         # databases, object storage
    compute      # functions, containers, API gateway
    monitoring   # metrics, alarms, dashboards
  /tests
```

Stack separation:
- group resources that change together;
- keep stateful resources (databases, stored data) apart from stateless compute, because stateful stacks change rarely and should be guarded;
- use cross-stack references sparingly, since each one couples deployments.

## Environment-aware definitions
- Keep one set of code for every environment. Vary only the configuration (instance sizes, scaling bounds).
- Never hard-code account identifiers or regions. Read them from the environment or from configuration.
- Production states its account and region explicitly. Do not rely on defaults.

## Testing definitions
- **Assertion tests** on the generated template: encryption on, public access blocked, least-privilege grants, retention and backup set, expected counts of key resources.
- **Snapshot tests** for regression: update them on purpose, and review the diff in the change request. The diff shows exactly what will change in production.
- Do not test the tool's internals or the provider's implementation details.

## Security defaults
- Object storage: encryption on; public access blocked unless the content is meant to be public; access logging to a separate store.
- Key-value and document databases: encryption on, using a customer-managed key for sensitive data.
- Queues carrying sensitive content: encryption on.
- Block storage: encryption on by default at account level.
- Functions: grant access with the built-in grant helpers; never attach a broad wildcard permission.
- Gateways and routes: authorisation on every route (identity provider, token, or authoriser function).
- Logs: retention set on every log group.

Least privilege:
```
# Good: a specific grant
table.grantReadData(function)

# Bad: a wildcard permission
function.addPermission({ actions: ['database:*'], resources: ['*'] })
```

## Compliance checks in code
Apply rules to every resource in the tree, so a non-compliant definition fails at synthesis time, before it is deployed. Typical rules:
- every object store has encryption and blocks public access;
- every database has point-in-time recovery;
- every function has a concurrency limit;
- no security rule allows unrestricted inbound access from the internet;
- every resource carries the required cost and ownership tags.

Exceptions live in code, next to the resource, each with a justification comment and an expiry.

## Anti-patterns
- A block that creates the shared network for every stack.
- Snapshot tests updated without reading the diff.
- An exception with no reason.
- Environment checks written as `if prod` branches scattered through the code.
