# rc-watch-registry

Official infrastructure addresses for RC Watch: exchanges, bridges, routers, DEX contracts. Owner-published or explorer-tagged only. CC0.

RC Watch names a node on its maps only when it knows what the address is. This registry is where that knowledge lives, one file per network, free for anyone to reuse.

## What goes in

| | |
|---|---|
| **In** | Exchange hot and cold wallets, bridges, routers and aggregators, DEX factories, pools and pool managers, lending markets, token issuers |
| **Never** | Exchange deposit wallets, scheme or case wallets, people |
| **Basis** | `owner-published` (the owner's own docs, repo or site) or `explorer-tag` (the chain's official explorer name tag) |
| **Leads only** | Aggregator labels (Arkham, OKLink, DeBank, CoinGecko and the like) never make an entry on their own |
| **Attribution** | An `explorer-tag` entry names its explorer in `source`. Keep that attribution when you reuse it |

## Files

| Path | What it is |
|---|---|
| `networks/<network>.json` | One file per network, e.g. `tron-mainnet.json` |
| `dist/known-routers.json` · `dist/dex-factories.json` | Built from `networks/` for RC Watch's Check for updates. Never edit by hand |
| `dist/exchanges.json` | Exchange wallets, built from `networks/`, kept apart from the routers. Never edit by hand |
| `tools/build.py` | Rebuilds `dist/`. Run `python tools/build.py` after any change to `networks/` |
| `tools/check.py` | The checker. Run `python tools/check.py` before every commit. It refuses a `dist/` that does not match a fresh build |

## Entry fields

| Field | Meaning |
|---|---|
| `address` | Full address, checksummed (EIP-55 on EVM, base58check on TRON) |
| `network` | Same as the file name |
| `owner` · `name` | Who runs it, and its own name for the contract |
| `kind` | router · bridge · factory · pool · pool-manager · position-manager · permit2 · quoter · lens · launchpad · lending · issuer · cex · cex-hot · cex-cold · gas-supplier · solver. `cex` is an exchange wallet whose tag states no role; its `name` is the tag as written. `gas-supplier` is a service's wallet that pays gas for its users. `solver` is a service's wallet that fills cross-chain orders |
| `basis` · `source` · `read_at` | Why it is in, the page it came from, when that page was read (UTC) |
| `status` | `current`, or `deprecated` when the owner says so. Deprecated entries stay, so old transactions still get a name |
| `logo_key` · `hex` · `note` | Logo name in RC Watch, the 0x form of a TRON address, anything else worth knowing |

## Licence

CC0 1.0 Universal. See `LICENSE`.
