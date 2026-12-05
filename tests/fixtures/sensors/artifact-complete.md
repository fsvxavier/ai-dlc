# Requirements Artifact

## Goals

Users sign in with a password and reset it by email. [source: FR-001, FR-002]

Sign-in stays under two seconds for the web client. [source: NFR-001]

## Scope

The first release covers the web client only. [assumption]

- US-001 is in scope: sign-in from the web client. [source: US-001]
- Mobile clients follow later. [assumption]

```text
This untagged example sits inside a code fence.

## Fenced heading
```

Each release note is reviewed by the product owner before publication. [assumption]

## Risks

<!-- Risks are reviewed each sprint. -->

Email delivery delays may slow password resets. [assumption]
