#!/usr/bin/env python3
"""rc-watch-registry checker. Run from the repository root:  python tools/check.py
Checks every networks/*.json file and exits non-zero on any fault:
  - the file shape (schema, network, entries) and every entry's required fields;
  - kind, basis and status are from the allowed lists; an aggregator-lead name ends "(<aggregator> lead)";
  - each address's checksum: base58check for TRON (T...), EIP-55 for EVM (0x...);
  - the entry's network matches its file; no address twice in a file;
  - every logo_key is letters a-z only and has its image in logos/logos.json, and every logos key is used;
  - a token entry (token_role) has its symbol and official flag;
  - dist/ matches a fresh build from networks/ and logos/ (tools/build.py).
Standard library only."""
import hashlib, json, pathlib, sys

KINDS = {"router", "bridge", "factory", "pool", "pool-manager", "position-manager", "permit2", "quoter", "lens",
         "launchpad", "lending", "issuer", "cex", "cex-hot", "cex-cold",
         "gas-supplier", "solver", "mixer", "relayer", "staking", "burn", "contract",
         # N1209.2059 (CrYptOG): the kind says what the address does, as its tag names it
         "proxy", "deposit", "governance", "vault", "vesting", "token", "registry", "verifier", "grant", "donation", "fund",
         "fee-manager", "swap", "mining"}
SERVICES = {"mixer"}  # optional: the owner's service, so a mixer's every contract ends the public trail whatever its kind
BASES = {"owner-published", "explorer-tag", "aggregator-lead"}
AGGREGATORS = ("DefiLlama", "Arkham", "OKLink", "DeBank", "CoinGecko")  # an aggregator-lead name ends "(<aggregator> lead)"
STATUS = {"current", "deprecated"}
REQUIRED = ("address", "network", "owner", "kind", "name", "basis", "source", "read_at", "status")
import re
KEY_RE = re.compile(r"^[a-z]+$")   # RC Watch takes a logo key of letters only (its /media/owner/<key> route)
TOKEN_ROLES = {"stablecoin", "wrapped-native"}
LOGO_REQUIRED = ("key", "name", "basis", "url", "source", "read_at")

# Keccak-256 (the pre-NIST padding Ethereum uses), for EIP-55. hashlib.sha3_256 is NOT the same hash.
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B,
       0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088,
       0x0000000080008009, 0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1
def _rol(x, n): return ((x << n) | (x >> (64 - n))) & _M if n else x
def _f(A):
    for rc in _RC:
        C = [A[x][0] ^ A[x][1] ^ A[x][2] ^ A[x][3] ^ A[x][4] for x in range(5)]
        D = [C[(x - 1) % 5] ^ _rol(C[(x + 1) % 5], 1) for x in range(5)]
        A = [[A[x][y] ^ D[x] for y in range(5)] for x in range(5)]
        B = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2 * x + 3 * y) % 5] = _rol(A[x][y], _ROT[x][y])
        A = [[B[x][y] ^ (~B[(x + 1) % 5][y] & B[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
        A[0][0] ^= rc
    return A
def keccak256(data: bytes) -> bytes:
    rate = 136; p = bytearray(data) + b"\x01"
    while len(p) % rate: p += b"\x00"
    p[-1] |= 0x80
    A = [[0] * 5 for _ in range(5)]
    for i in range(0, len(p), rate):
        blk = p[i:i + rate]
        for j in range(rate // 8): A[j % 5][j // 5] ^= int.from_bytes(blk[8 * j:8 * j + 8], "little")
        A = _f(A)
    return b"".join(A[j % 5][j // 5].to_bytes(8, "little") for j in range(4))

def eip55_ok(a):
    if len(a) != 42 or not a.startswith("0x"): return False
    h = a[2:]
    try: int(h, 16)
    except ValueError: return False
    d = keccak256(h.lower().encode()).hex()
    return all((c.upper() if int(d[i], 16) >= 8 else c.lower()) == c for i, c in enumerate(h))

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
def tron_ok(a):
    if len(a) != 34 or not a.startswith("T") or any(c not in B58 for c in a): return False
    n = 0
    for c in a: n = n * 58 + B58.index(c)
    try: b = n.to_bytes(25, "big")
    except OverflowError: return False
    return b[0] == 0x41 and hashlib.sha256(hashlib.sha256(b[:21]).digest()).digest()[:4] == b[21:]

def check_file(path):
    faults = []
    try: j = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e: return [f"{path.name}: not JSON ({e})"]
    net = path.stem
    if j.get("network") != net: faults.append(f"{path.name}: network is {j.get('network')!r}, file says {net!r}")
    if not str(j.get("schema", "")).startswith("rc-watch-registry/"): faults.append(f"{path.name}: schema missing")
    ents = j.get("entries")
    if not isinstance(ents, list) or not ents: return faults + [f"{path.name}: no entries list"]
    seen = {}
    for i, e in enumerate(ents):
        where = f"{path.name} #{i + 1} {e.get('address', '?')}"
        for k in REQUIRED:
            if not str(e.get(k, "")).strip(): faults.append(f"{where}: {k} missing")
        if e.get("network") != net: faults.append(f"{where}: network {e.get('network')!r} in {net} file")
        if e.get("kind") not in KINDS: faults.append(f"{where}: kind {e.get('kind')!r} not allowed")
        if "service" in e and e["service"] not in SERVICES: faults.append(f"{where}: service {e.get('service')!r} not allowed")
        if e.get("basis") not in BASES: faults.append(f"{where}: basis {e.get('basis')!r} not allowed")
        if e.get("status") not in STATUS: faults.append(f"{where}: status {e.get('status')!r} not allowed")
        if e.get("basis") == "aggregator-lead" and not any(str(e.get("name", "")).endswith(f"({g} lead)") for g in AGGREGATORS):
            faults.append(f"{where}: an aggregator-lead name must end with '(<aggregator> lead)'")
        lk = e.get("logo_key", "")
        if lk and not KEY_RE.match(str(lk)): faults.append(f"{where}: logo_key {lk!r} must be letters a-z only")
        if lk and LOGO_KEYS is not None and lk not in LOGO_KEYS: faults.append(f"{where}: logo_key {lk!r} has no entry in logos/logos.json")
        if "token_role" in e:
            if e["token_role"] not in TOKEN_ROLES: faults.append(f"{where}: token_role {e.get('token_role')!r} not allowed")
            if not str(e.get("symbol", "")).strip(): faults.append(f"{where}: a token entry needs its symbol")
            if not isinstance(e.get("official"), bool): faults.append(f"{where}: official must be true or false")
        a = str(e.get("address", ""))
        ok = tron_ok(a) if net.startswith("tron") else eip55_ok(a)
        if not ok: faults.append(f"{where}: checksum fails")
        key = a.lower()
        if key in seen: faults.append(f"{where}: same address as #{seen[key]}")
        else: seen[key] = i + 1
    return faults

LOGO_KEYS = None
def check_logos(root):
    """logos/logos.json: every key letters only and once; each entry's fields; url https; sha256 of the source file given."""
    global LOGO_KEYS
    p = pathlib.Path(root, "logos", "logos.json")
    try: j = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e: LOGO_KEYS = set(); return [f"logos/logos.json: missing or not JSON ({e})"]
    faults, keys = [], set()
    if j.get("schema") != "rc-watch-logos/1": faults.append("logos/logos.json: schema missing")
    for i, e in enumerate(j.get("entries") or []):
        where = f"logos/logos.json #{i + 1} {e.get('key', '?')}"
        for k in LOGO_REQUIRED:
            if not str(e.get(k, "")).strip(): faults.append(f"{where}: {k} missing")
        if not KEY_RE.match(str(e.get("key", ""))): faults.append(f"{where}: key must be letters a-z only")
        if e.get("key") in keys: faults.append(f"{where}: key twice")
        keys.add(e.get("key"))
        if e.get("basis") not in ("owner-published", "aggregator-lead"): faults.append(f"{where}: basis {e.get('basis')!r} not allowed")
        if not str(e.get("url", "")).startswith("https://"): faults.append(f"{where}: url must be https")
        if "file_sha256" in e and not re.fullmatch(r"[0-9a-f]{64}", str(e["file_sha256"])): faults.append(f"{where}: file_sha256 is not a sha256")
    if not keys: faults.append("logos/logos.json: no entries")
    LOGO_KEYS = keys
    return faults

def main(root="."):
    files = sorted(pathlib.Path(root, "networks").glob("*.json"))
    if not files: print("FAIL: no networks/*.json found (refusing an empty pass)"); return 2
    allf, n = check_logos(root), 0
    used = set()
    for f in files:
        try: used |= {e.get("logo_key") for e in json.loads(f.read_text(encoding="utf-8")).get("entries", []) if e.get("logo_key")}
        except Exception: pass
    for k in sorted((LOGO_KEYS or set()) - used): allf.append(f"logos/logos.json: key {k!r} is used by no entry")
    for f in files:
        fl = check_file(f); allf += fl
        n += len(json.loads(f.read_text(encoding="utf-8")).get("entries", []) or []) if not any("not JSON" in x for x in fl) else 0
    # dist/ must be exactly what tools/build.py makes from networks/ today, so the two never drift apart.
    if not any("not JSON" in x for x in allf):
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import build
        for name, text in build.build(root).items():
            p = pathlib.Path(root, "dist", name)
            if not p.exists(): allf.append(f"dist/{name}: missing (run python tools/build.py)")
            elif p.read_bytes() != text.encode("utf-8"): allf.append(f"dist/{name}: out of date (run python tools/build.py)")
    for x in allf: print("FAIL", x)
    print(f"{len(files)} file(s), {n} entries, {len(allf)} fault(s)")
    return 1 if allf else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
