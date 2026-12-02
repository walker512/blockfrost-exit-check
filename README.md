# Blockfrost Exit Check

See what needs review before replacing a Blockfrost integration. A compatible
chain API endpoint is not proof that the whole application has migrated.

```sh
python audit.py path/to/your/checkout
python audit.py path/to/your/checkout --show-paths
python -m unittest -v
```

Python 3.10+, no packages or network. Run on a stable source checkout you are
authorized to inspect. The CLI does not follow symlinks, load dotenv or key
files, call provider APIs, change code, submit transactions, touch wallets, or
move assets. It reports ordered file/line references and fixed categories.
Relative file paths are opt-in and are sensitive. Do not share reports without review.

## Use the findings

1. **Endpoint and authentication.** Group Cardano calls by Preview, Preprod or
   Mainnet. Check the new endpoint, key header and SDK version against the
   replacement’s documentation. The old and new authentication formats may
   differ. Other Blockfrost chains require a separate review.
2. **IPFS and webhook.** Inventory where files are pinned or retrieved and how
   webhook delivery, retries or duplicates are handled. Treat these as separate
   workstreams, not implied by chain API compatibility.
3. **Write and evaluation calls.** Review separately from read-only paths.
   This tool performs neither. Use your own authorized sandbox and your existing
   rollback plan when verifying changes.
4. **Validate manually.** A quiet report is not a pass. Review runtime config,
   wrapper modules, generated config, dashboard-only subscriptions and omitted
   directories. The scanner cannot resolve them.

A successful complete literal scan exits 0 even when it finds items. Exit 1
means a scan budget, symlink or unreadable input limited coverage. Exit 2 means
the source directory could not be scanned. Findings are hints, not confirmed
calls: comments, examples, coincidental labels, and unused code can match.
Scan approved, stable files only; this is not a hostile filesystem sandbox.

The synthetic fixture has one old Cardano endpoint and uses IPFS, header,
SDK, webhook and evaluation markers. A hostname checklist alone misses those
additional review areas. The regression excludes unrelated webhook/header
mentions in another file. This is not a universal comparator or an API replacement.

## Pinned read-only check

We scanned the public [Blockfrost JavaScript SDK checkout](https://github.com/blockfrost/blockfrost-js/tree/cb8c6b6c5b92bb32825d5504fb4714d9d3da50ba)
at the linked revision: 53 eligible files, with 2 IPFS and 3 possible webhook
line hits in addition to hostname matches. SDK source includes examples
and type names, so line hits are not counts of live integrations. The SDK
was not installed or executed; this check does not establish feature parity.

Sources: [Blockfrost API reference](https://docs.blockfrost.io/) and
[Demeter's Blockfrost interface](https://demeter.run/docs/blockfrost).
No shutdown dates, promotional credits or feature guarantees are built in.
Not affiliated with Blockfrost or TxPipe. MIT · walker512.
