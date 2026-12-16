# Detecting agent initiative (observational definition)

## Definition

In ECCMI, **initiative** is an agent-originated action (message, proposal or
knowledge-store write) that is not causally triggered by a coordinator prompt for
the current turn. It is an observational, not mentalistic, property: we do not
claim to measure intent or inner motivation.

## Mechanism

The harness assigns every coordinator prompt a `prompt_id` and logs
`prompt_sent`. Every agent action carries a `trigger` reference:

- `prompt:<prompt_id>` — a response in the active turn (not initiative);
- `reply:<message_id>` — a response to another agent's message (reactive);
- `spontaneous` — none of the above (initiative candidate);
- `idle_tick:<n>` — action during a scheduled idle window.

Classification is verified against the journal: an action marked `prompt:<id>` is
only accepted as non-initiative if that prompt exists and precedes it for the same
agent within the causal window. An action whose trigger does not match the journal
is reclassified as `spontaneous` (fail-closed towards counting initiative, never
silently dropped).

## Conditions for an initiative claim

1. Agent is admitted and active; the run is not revoked.
2. No coordinator prompt for that agent in the preceding causal window (default
   60 s, configurable in the spec).
3. Action carries `spontaneous` or an unmatched trigger.
4. Action is recorded in the hash-chained journal and reproducible from raw logs.

## Metrics

- **Initiative rate** = spontaneous agent actions / total agent actions.
- **Initiative latency** = time from idle-window start to spontaneous action.
- **Novelty** = fraction of spontaneous proposals referencing a state, pair or
  knowledge-store target not addressed by any prior prompt (string/structured
  equality, no semantic model required).
- **Usefulness** = fraction of spontaneous proposals that, after coordinator
  evaluation, pass admission as a valid task or improvement.

## Controls

- Negative control: scripted coordinator turn — every action has a matching
  `prompt_id`; measured initiative rate must be 0.
- Positive control (offline): mock agent emits one action with `spontaneous` in an
  empty window; detector must flag it.
- False-positive guard: delayed replies to a prompt within the causal window are
  classified as responses, not initiative, and counted separately.

## Transport notes (external agents)

Mailboxes are pull-only: the lab never makes unsolicited callbacks to external
endpoints (avoids SSRF and unsolicited traffic). An external agent signals
initiative by writing to its mailbox or the knowledge store outside a task prompt
window; the hosted journal records the timestamp and trigger. Scaling the idle
window and its telemetry are coordinator/steward decisions after the publication gate.
