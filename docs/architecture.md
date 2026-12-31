# Architecture notes (pattern level)

These notes describe widely known engineering patterns used in the demo.
They intentionally contain nothing about any production system.

## Conversation as a state machine

Free-form chat is modelled as a deterministic state machine over a list of
intake fields. The machine has three conversation-level states:

```
COLLECTING  ->  (all fields present)  ->  COMPLETED
COLLECTING  ->  (explicit human ask)  ->  HANDED_OVER
HANDED_OVER ->  (customer releases)   ->  COLLECTING (same pending field)
```

Deterministic control of *what is asked next* keeps the agent from drifting,
double-asking, or losing a half-finished intake when the customer changes
the subject — the LLM (real or stubbed) only answers side questions and
never owns the flow.

## Language locking

The conversation language is detected from the customer's messages and
locked per session. An explicit switch request ("English please",
"عربي من فضلك") is the only thing that changes it, and the reply that
confirms the switch is itself written in the *new* language.

## Guardrails

- **No invented prices.** Price questions are routed to a fixed,
  human-confirmation answer unless a verified price source is wired in.
- **Handover is sticky but reversible.** While handed over, the agent sends
  one short acknowledgement pattern (never the full notice repeatedly), and
  a natural release phrase ("no need, you can serve me") returns control
  to the agent without losing collected fields.
- **Idempotent order capture.** Completion emits exactly one order record;
  later messages are treated as additions, not new orders.

## Provider abstraction

Transport (WhatsApp), the LLM, storage, and notifications sit behind small
functions (`llm_reply`, `save_order`, `notify_manager`). Swapping the stubs
for real providers changes no conversation logic — the same boundary a
production system needs when a channel API changes underneath it.
