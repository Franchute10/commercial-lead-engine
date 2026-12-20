# Synthetic Message Panel V1

Compare two or three versions of an outreach message **before** sending anything real. 24
fictional Peruvian MYPE personas (6 per launch sector: construction, health/dental, logistics,
commerce) read each version and answer whether they would reply, how interested they are (1-5),
their main objection, what works, and what they would write back.

> **Synthetic signal only.** The reactions come from a language model playing a role. They help
> pick the better wording and surface likely objections; they do not prove demand, are never lead
> evidence, and do not replace the [real-world pilot](real-world-pilot.md).

## Why not MiroFish

MiroFish (evaluated 2026-12-20) simulates opinion spreading on social networks, needs Zep Cloud,
is AGPL-3.0 and its prompts are tuned for Chinese. MYPE owners in Peru decide one-to-one over
WhatsApp, so a small persona panel gives most of the value at a fraction of the cost and with no
licence risk.

## Cost and safety

- Model: Claude Haiku 5.5 (USD 0.10 input / 0.50 output per million tokens), effort `low`,
  structured JSON output.
- Hard monthly cap: **USD 0.50** (part of the USD 3/month Claude budget; the rest is reserved for
  the free diagnosis). Before any call, the run's worst case (2,500 input + 1,024 output tokens per
  call) is added to month-to-date spend; if it could pass the cap, nothing is called.
- Real spend, including billed calls that failed, is stored in a local JSON ledger
  (`~/.lead_engine/panel_spend.json`, override with `LEAD_ENGINE_PANEL_LEDGER`).
- A full run (24 personas × 3 versions = 72 calls) costs at most about USD 0.055; a typical run
  should cost less. The CLI prints the maximum and asks for confirmation.
- Nothing is sent to any prospect. The panel only reads text you give it.

## Usage

```powershell
pip install -e ".[panel]"
# Credentials: ant auth login   (or set ANTHROPIC_API_KEY)

# Free dry run with simple rules, no API call
python -m lead_engine panel run --offline --message "Hola, ..." --message "Buenas tardes, ..."

# Real panel, 4 launch sectors, report to Markdown
python -m lead_engine panel run --message-file pilot_local/v1.txt --message-file pilot_local/v2.txt --out pilot_local/panel.md

# Only dental/health and logistics
python -m lead_engine panel run --sector health --sector logistics-transport --message "..."

python -m lead_engine panel personas
python -m lead_engine panel spend
```

Versions are labelled A, B, C… in the order given. The report shows reply rate and mean interest
per version and per sector, then every persona's objection and reply.

## Design

- `domain/synthetic_panel.py`: personas, variants, reactions, pricing, spend policy, summaries.
- `domain/synthetic_personas.py`: the 24 default personas (fictional archetypes, mixed attitudes).
- `application/synthetic_panel.py`: `SyntheticPanelService` with `PersonaReactionModel` and
  `SpendLedger` ports; Markdown rendering.
- `infrastructure/synthetic_panel/`: Claude adapter (optional `anthropic` dependency), offline
  heuristic model, JSON ledger.
- Tests use scripted models and a fake client; they never call the API.
