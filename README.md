# rc-watch-registry

Infrastructure addresses for RC Watch: anything a token can pass through, such as exchanges, bridges, routers, DEX contracts, mixers, staking and burn addresses. Owner-published or explorer-tagged first; where neither exists, an aggregator lead fills the gap, clearly marked. CC0.

RC Watch names a node on its maps only when it knows what the address is. This registry is where that knowledge lives, one file per network, free for anyone to reuse.

## What goes in

| | |
|---|---|
| **In** | Exchange hot and cold wallets, bridges, routers and aggregators, DEX factories, pools and pool managers, lending markets, token issuers, mixers, staking contracts, burn addresses |
| **Never** | Exchange deposit wallets, scheme or case wallets, people |
| **Basis** | `owner-published` (the owner's own docs, repo or site), `explorer-tag` (the chain's official explorer name tag), or `aggregator-lead` (see below) |
| **Leads** | Where no owner list or explorer tag exists, an aggregator's listing (DefiLlama, Arkham, OKLink, DeBank, CoinGecko) fills the gap as `aggregator-lead`, its name ending "(<aggregator> lead)". It is a lead, not a finding. An owner or explorer entry for the same address always wins |
| **Attribution** | An `explorer-tag` entry names its explorer in `source`. Keep that attribution when you reuse it |

## Files

| Path | What it is |
|---|---|
| `networks/<network>.json` | One file per network, e.g. `tron-mainnet.json` |
| `dist/known-routers.json` · `dist/dex-factories.json` | Built from `networks/` for RC Watch's Check for updates. Never edit by hand |
| `dist/exchanges.json` | Exchange wallets, built from `networks/`, kept apart from the routers. Never edit by hand |
| `logos/logos.json` | Each `logo_key` to its image: `url` (what RC Watch fetches), `basis`, `source`, and the source file with its sha256 |
| `dist/logos.json` · `dist/official-tokens.json` | Built from `logos/` and `networks/`: the logo map, and each network's official stablecoins and wrapped native coin. Never edit by hand |
| `tools/build.py` | Rebuilds `dist/`. Run `python tools/build.py` after any change to `networks/` |
| `tools/check.py` | The checker. Run `python tools/check.py` before every commit. It refuses a `dist/` that does not match a fresh build |

## Entry fields

| Field | Meaning |
|---|---|
| `address` | Full address, checksummed (EIP-55 on EVM, base58check on TRON) |
| `network` | Same as the file name |
| `owner` · `name` | Who runs it, and its own name for the contract |
| `kind` | router · bridge · factory · pool · pool-manager · position-manager · permit2 · quoter · lens · launchpad · lending · issuer · cex · cex-hot · cex-cold · gas-supplier · solver · mixer · relayer · staking · burn · contract · proxy · deposit · governance · vault · vesting · token · registry · verifier · grant · donation · fund · fee-manager · swap · mining. The kind says what the address does, as its tag names it (a pool is a pool, a router a router, a proxy a proxy). `cex` is an exchange wallet whose tag states no role; its `name` is the tag as written. `gas-supplier` is a service's wallet that pays gas for its users. `solver` is a service's wallet that fills cross-chain orders. `mixer` is a contract its tag calls a mixer; `relayer` sends withdrawals out for others; `contract` is one whose tag names no role; `staking` holds staked tokens; `burn` is an address tokens are sent to be destroyed |
| `basis` · `source` · `read_at` | Why it is in, the page it came from, when that page was read (UTC) |
| `status` | `current`, or `deprecated` when the owner says so. Deprecated entries stay, so old transactions still get a name |
| `logo_key` · `hex` · `note` | Logo key (letters a-z only; its image is in `logos/logos.json`), the 0x form of a TRON address, anything else worth knowing |
| `symbol` · `token_role` · `official` | On a token contract only (kind `issuer`): its symbol, `stablecoin` or `wrapped-native`, and whether the issuer publishes it for this network (`false` for a pegged copy such as Binance-Peg BSC-USD) |

## Logos

A logo is the owner's own mark where one is recorded (`owner-published`); otherwise DefiLlama's icon fills the gap as an `aggregator-lead`. The images are their owners' trademarks and are not stored here: `logos.json` points to them and records the source file's sha256.

## Licence

CC0 1.0 Universal. See `LICENSE`.

Optional field `service`: `mixer` on every entry of an owner that runs a mixer (Tornado.Cash, Privacy Pools), whatever the entry's kind. RC Watch shows the end of the public trail on these, as on exchange wallets.
