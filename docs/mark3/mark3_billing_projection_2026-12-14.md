# Billing projection — December 2026 and an ordinary 2027 month (2026-12-14)

**The answer.** **An ordinary January projects at about $102–121, above the $100 soft cap**, once
3.8 Flash's 50% promotion ends on 01-01. At that pace the soft cap stops the VM in the last
week of the month, and both users lose Metatron until the VM is restarted. That makes it a
billing call for Mike (below). **December fits, but only just:** about $82–97 before the replay
test, so about $3–18 of headroom under the soft cap, not the $40 the replay's gate asked for.
Mike ran the replay anyway (12-14), held to $15 of Vertex counted at list prices. Its actual
December bill is about $5–6 (3.8 Flash is still half price), which puts December at about
**$87–102**.

Thresholds: soft $100 (stops the VM), hard $175 (disables billing), from
`docs/INFRASTRUCTURE.md` § Billing protection. **Both budgets count credits**
(`creditTypesTreatment: INCLUDE_ALL_CREDITS`, read from `gcloud billing budgets list` today), so
the caps see the net bill, and the promotion is currently hiding about 40% of the Vertex line.

## December month-to-date and projection

| | Gross | Net (what the caps see) | |
|---|---|---|---|
| Vertex AI, 12-01 → 12-14 | $52.54 | $31.34 | measured, billing export |
| Compute Engine | $10.95 | $10.95 | measured |
| Networking, Cloud Run, Gemini API | $1.26 | $0.15 | measured (networking credited to zero) |
| **Month to date** | **$64.75** | **$42.44** | measured; 12-14 is partial |
| Ordinary day, net (10 days with no Mac use) | | $2.53 mean, $1.90–3.79 | measured |
| 12-15 → 12-31 at that rate, plus 12-14's tail | | ≈ $44 (≈ $37–52) | estimated |
| Tax (November's was $2.53) | | ≈ $3 | estimated |
| **December projection** | | **≈ $89 ($82–97)** | estimated |
| + the replay test (≈ $8 counted, ≈ $5–6 billed) | | **≈ $94 ($87–102)** | estimated |

December's two dearest days (12-01 $6.98 and 12-02 $4.29 net) were Mac test runs (the Mac's
spend files show $7.10 and $7.92 at promotion rates). The VM's own spend guard reads
$0.69–2.18 a day this month. The guard counts only pipeline turns, so it under-reads the bill.

## An ordinary month for two users at 2027 prices

At 2027 prices the Vertex line is the **gross** line, because the promotion credit is the only
difference (the export shows it as "Gemini 3.8 Flash Price Promotion − 50% off", −$21.20 this
month).

| Line | Per month | |
|---|---|---|
| Vertex at list, $2.4–3.0 a day (November's whole month; December's ordinary days) | $74–93 | measured rate, projected |
| Compute Engine (`e2-medium`, disk) | ≈ $24–26 | measured |
| External IP, networking | ≈ $0 net | measured (credited) |
| Tax | ≈ $3–4 | estimated from November |
| **Total** | **≈ $102–121** | estimated |

The plan's run figure (≈ $1.73 a day per user, median) is consistent with this. The new figure
is the infrastructure: about $25, which leaves about $75 of the soft cap for model calls, not
$71. The promotion's end date for 3.8 Flash is still unconfirmed `[DB-0901-02]`. If it runs
past 01-01, January looks like December.

**Mark 3 fixes this on its own, but not in January.** After cut-over the plan prices a user at
$0.55–0.85 a day (plan § 17). That is about $35–55 a month for two users plus about $28 of
infrastructure, back under $100. Mike's cut-over is February at the earliest.

## Mike's billing call — DECIDED 12-14: option 1, as recommended

**Done 12-14:** hard cap $175 → $225 first, then soft $100 → $150. Both were confirmed live
with their Pub/Sub triggers intact, and `docs/INFRASTRUCTURE.md` § Billing protection records
it with the revert condition. The stop functions compare against the budget amount in each
notification (`infra/stop-vm/main.py:74-75`, `infra/stop-billing/main.py:41-42`), so no code
change was needed. With $150, December's projection ($87–102 including the replay) has about
$48–63 of headroom.

1. **Raise the caps before 01-01 (recommended; chosen).** Set $150 soft and $225 hard. The $75 gap is
   the thing to protect (INFRASTRUCTURE § Billing protection: raise the hard cap first, so the
   gap never narrows mid-change). Revert to $100/$175 once both users are cut over. It costs
   nothing unless used, and it removes a late-month outage for both users. Doing it now also
   covers December's thin headroom.
2. **Keep $100 and accept the stop.** The soft cap would stop the VM around 01-26 to 01-31.
   Restarting is a 60-second `gcloud compute instances start` that only Mike can run, and both
   users are offline until he does.
3. **Cut January's run cost instead.** That means routing edits that move traffic off 3.8 Flash,
   and the agent layer is frozen. Not available without lifting the freeze for Mark 1 work the
   plan retires.

**Sources:** BigQuery billing export `billing_export.gcp_billing_export_resource_v1_…` (three
read-only queries of about 7 MB each, inside the free tier); the VM's
`data/diagnostics/spend_2026-11-01 … 12-14.json`, read through the monitor API's file endpoint
(the read door has no spend reader); the Mac's `data/diagnostics/spend_*.json`;
`config/modules/spend_guard.yaml`. `scripts/vertex_cost_reconcile.py` was read and is read-only
(`bq ls` and `SELECT`s only). Its queries were run directly, widened to all services.
