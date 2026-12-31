# WhatsApp AI Sales Agent — Demo

A sanitized, self-contained demo of an AI sales agent for WhatsApp-style
conversational commerce: structured intake, bilingual replies (Arabic /
English), order capture, manager notification, and human handover.

> **This is a demo.** It was written from scratch to demonstrate engineering
> patterns. It contains no production code, no real prompts, no credentials,
> no client data, and no connection to any live system. All provider calls
> (WhatsApp, LLM, Sheets) are stubbed behind interfaces so the conversation
> logic runs anywhere with zero setup.

## What it demonstrates

- **State-machine intake** — the agent collects a defined set of fields one
  at a time, never re-asks a fact the customer already stated, and allows
  skipping optional fields.
- **Language locking** — the conversation language is detected once and
  locked; an explicit "English please" / "عربي من فضلك" switches it.
- **Mid-intake questions** — a side question is answered from a small
  knowledge base, then the agent returns to the pending field.
- **Handover** — an explicit human request moves the conversation to a
  human queue; a later "you can help me" releases it back to the agent.
- **Order capture** — on completion, a structured order record is produced
  and a manager notification is emitted (stubbed to console/file here).
- **Guardrails** — the agent never invents prices: unknown prices are
  answered with a fixed "will be confirmed by the team" line.

## Run it

```bash
cd demo
python3 intake_agent.py --demo     # scripted conversation, no input needed
python3 intake_agent.py            # interactive console chat
```

No dependencies. Python 3.10+.

## Layout

```
demo/
  intake_agent.py     # the whole demo agent (state machine + stubs)
  requirements.txt    # intentionally empty of third-party deps
  .env.example        # placeholder variable names only
n8n/
  demo-workflow.json  # a minimal, original n8n workflow (webhook -> route -> reply)
docs/
  architecture.md     # pattern-level design notes
```

## Skills shown

AI agent design · conversational state machines · LLM provider abstraction ·
workflow automation (n8n) · webhook integration · bilingual (AR/EN) UX ·
production-minded guardrails (idempotency, handover, no-hallucinated-prices)

## License

MIT — see `LICENSE`.
