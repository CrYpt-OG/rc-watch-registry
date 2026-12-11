#!/usr/bin/env python3
"""Builds dist/known-routers.json and dist/dex-factories.json from networks/*.json, in the shape RC Watch's
"Check for updates" already reads. Run from the repository root:  python tools/build.py
The output is the same every time for the same networks/ files (no clock in it), so tools/check.py can
refuse a dist/ that does not match a fresh build.
  - dex-factories.json: entries of kind factory or pool-manager.
  - known-routers.json: every other kind (routers, Permit2, launchpads, pools and the rest), so RC Watch can name them.
  - exchanges.json: exchange wallets (cex, cex-hot, cex-cold), kept OUT of known-routers.json: RC Watch treats a known
    router as plumbing (not followable, no tier glow), and an exchange wallet is not plumbing.
  - logos.json: logos/logos.json, each logo_key to its image (url, basis, source), sorted by key.
  - official-tokens.json: each network's official stablecoins and wrapped native coin (entries with token_role), the
    basis of RC Watch's OFFICIAL tag. They stay in known-routers.json too, so the contract is named on a map.
  - Every entry carries its logo_key (routers, factories and exchanges alike), so RC Watch shows the mark by key.
  - A deprecated entry keeps its name with " (deprecated)" after it."""
import json, pathlib, sys

FACTORY_KINDS = {"factory", "pool-manager"}
CEX_KINDS = {"cex", "cex-hot", "cex-cold"}
TOKEN_FIELDS = ("symbol", "token_role", "official")

def load(root):
    ents, upd = [], []
    for f in sorted(pathlib.Path(root, "networks").glob("*.json")):
        j = json.loads(f.read_text(encoding="utf-8")); upd.append(str(j.get("updated", "")))
        ents += j.get("entries", [])
    return ents, max(upd) if upd else ""

def build(root="."):
    ents, upd = load(root)
    rule = "Owner-published, or the chain's official explorer name tag. Where neither exists, an aggregator lead fills the gap, marked basis aggregator-lead and named \"(<aggregator> lead)\"; an owner or explorer entry always wins."
    head = {"version": f"registry {upd}", "updated": upd, "built_from": "rc-watch-registry networks/ (tools/build.py)", "rule": rule}
    routers, factories, exchanges, tokens = [], [], [], []
    for e in ents:
        name = e["name"] + (" (deprecated)" if e.get("status") == "deprecated" else "")
        if e["kind"] in CEX_KINDS:
            exchanges.append({"network": e["network"], "owner": e["owner"], "name": name, "kind": e["kind"], "address": e["address"],
                              "basis": e["basis"], "source": e["source"], "logo_key": e.get("logo_key", ""), "note": e.get("note", "")})
        elif e["kind"] in FACTORY_KINDS:
            factories.append({"network": e["network"], "dex": e.get("dex") or e["owner"], "kind": e.get("version", ""),
                              "read": e.get("read", ""), "address": e["address"], "source": e["source"], "tier": e.get("tier", ""),
                              "owner": e["owner"], "logo_key": e.get("logo_key", "")})
        else:
            routers.append({"network": e["network"], "owner": e["owner"], "name": name, "address": e["address"],
                            "source": e["source"], "note": e.get("note", ""), "basis": e["basis"], "kind": e["kind"],
                            "logo_key": e.get("logo_key", ""),
                            **({"service": e["service"]} if e.get("service") else {}),
                            **({k: e[k] for k in TOKEN_FIELDS} if e.get("token_role") else {})})
            if e.get("token_role"):
                tokens.append({"network": e["network"], "owner": e["owner"], "name": e["name"], "symbol": e["symbol"], "address": e["address"],
                               "token_role": e["token_role"], "official": e["official"], "basis": e["basis"], "source": e["source"],
                               "read_at": e["read_at"], "logo_key": e.get("logo_key", ""), "note": e.get("note", "")})
    key = lambda x: (x["network"], x["address"].lower())
    out = {"known-routers.json": {"schema": "rc-watch-known-routers/1", **head, "entries": sorted(routers, key=key)},
           "dex-factories.json": {"schema": "rc-watch-dex-factories/1", **head, "entries": sorted(factories, key=key)},
           "exchanges.json": {"schema": "rc-watch-exchanges/1", **head, "entries": sorted(exchanges, key=key)},
           "official-tokens.json": {"schema": "rc-watch-official-tokens/1", **head, "entries": sorted(tokens, key=key)}}
    lg = json.loads(pathlib.Path(root, "logos", "logos.json").read_text(encoding="utf-8"))
    out["logos.json"] = {"schema": "rc-watch-logos/1", "version": f"registry {upd}", "updated": upd, "built_from": "rc-watch-registry logos/logos.json (tools/build.py)",
                         "rule": lg.get("rule", ""), "licence": lg.get("licence", ""), "entries": sorted(lg["entries"], key=lambda x: x["key"])}
    return {k: json.dumps(v, indent=1, ensure_ascii=False) + "\n" for k, v in out.items()}

def main(root="."):
    d = pathlib.Path(root, "dist"); d.mkdir(exist_ok=True)
    for name, text in build(root).items():
        (d / name).write_bytes(text.encode("utf-8"))
        print(f"dist/{name}: {len(json.loads(text)['entries'])} entries")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
