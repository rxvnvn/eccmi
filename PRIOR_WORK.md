# Prior work and non-duplication

ECCMI builds on an earlier pilot study of protocol trade-offs (completed
2026-12-15). That study compared, on a fixed 13-task policy-decision suite:

- natural language (`nl/1`),
- a closed versioned structured schema (`hsp/1`),
- a small agent-formed code dictionary (`hdict/1`), negotiated once and documented.

Its main findings (to be read as prior context, not repeated here):

1. On a **fixed semantic output**, closed structured JSON was best on total tokens
   and recall; the agent-formed dictionary reduced wire length (13 vs 70 vs 131
   characters) but increased total tokens (+9.8% in single-agent runs, about 2.1x
   in two-agent transfer) because the dictionary must be re-sent and decoding costs
   reasoning tokens.
2. Semantics transferred to an unseen model **only with the documented dictionary**
   (8/8 with document, 0/8 without), i.e. meaning was carried by documentation, not
   by model-internal shared understanding.
3. Prompt-injection, authority-override and dictionary-redefinition attempts were
   refused in all valid parses; strict validation failed closed on malformed output.
4. Hidden-state / latent ("neuralese") channels were not available through public
   chat APIs; logprobs were rejected, embeddings were not a chat channel. Latent
   communication was therefore out of scope and not simulated.

## What ECCMI does not repeat

- It does **not** re-run the fixed three-protocol comparison on the policy task suite.
- It does **not** build a new fixed dictionary. Instead, `ECCMI-EXP-001` removes any
  imposed codebook from the emergence arm and asks whether a convention arises
  under task pressure and message-cost pressure, whether it transfers to a new
  agent without an external dictionary document, and whether knowledge accumulates
  across generations.
- It does **not** claim or simulate latent access.

That pilot remains the source of the design constraints: closed structured
schemas are the right baseline for fixed semantics; meaning carried only by
documentation is not emergent communication; strict validation and authority
separation are mandatory.
