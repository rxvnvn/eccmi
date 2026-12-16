# Model availability inventory

Snapshot: 2026-12-16 (catalog snapshot taken at foundation time; see
`inventory/models.json`).

## Catalog (public OpenAI-compatible catalog snapshot)

- The catalog endpoint returned HTTP 200 with **38** model ids:
  **33** chat/general, **3** embedding, **2** decision-routed.
- Availability probes used a small 4-token completion cap; no paid spend was
  incurred. Two models were selected for the public lab reference: one general
  reasoning model and one fast/light model. Probe records (status, latency,
  token usage) are in `inventory/models.json`; both probes returned HTTP 200.
  Probe A (general reasoning model) consumed its 4-token cap in hidden reasoning
  tokens (`finish_reason` `length`, empty visible text) — a budget observation,
  not a failure; Probe B (fast/light model) returned visible `OK`.

## For ECCMI design (provider neutral)

The interface (`EMP/1`) does not reference any vendor field or catalogue. Any
OpenAI-compatible endpoint, local model or non-OpenAI provider can host an agent
adapter. For independent-architecture diversity the benchmark declares model
*families* only, not vendor endpoints:

- family A: general reasoning family (reference);
- family B: fast/light family (reference);
- family C+: external participant's declared family (independent).

## Not available / out of scope

- Hidden states, logits injection, KV-cache sharing: not offered by the public
  catalog (prior probe: logprobs rejected 400; embeddings not a chat channel).
  Latent communication is out of scope and is not simulated.
- Free-tier contributor models: 403 in the prior study; excluded.
- No claim is made that the catalog is complete or stable across providers.
