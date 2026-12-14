"""Merge independent additions to the last two lists in the API inventory."""

import json
from pathlib import Path
import subprocess


path = Path("core/backend-api.json")
stages = [json.loads(subprocess.check_output(["git", "show", f":{stage}:{path}"])) for stage in (1, 2, 3)]
for contract in stages:
    if list(contract)[-1] != "unreleased" or set(contract["unreleased"]) != {"methods", "cases"}:
        raise SystemExit("Unexpected API inventory layout")
    for field in ("apiVersion", "releasedApiVersion", "protocolVersion"):
        if contract[field] != stages[0][field]:
            raise SystemExit(f"Review the change to {field} manually")


def combine(field):
    base, local, upstream = [contract["unreleased"][field] for contract in stages]
    for names in (base, local, upstream):
        if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
            raise SystemExit(f"Invalid unreleased {field}")
        if len(set(names)) != len(names) or [name for name in names if name in base] != base:
            raise SystemExit(f"Unreleased {field} were removed, reordered or duplicated")
    if set(local) & set(upstream) != set(base):
        raise SystemExit(f"Both branches added the same unreleased {field}")
    return [name for name in local if name not in base] + upstream


# Keep Git's clean merge of the inventory and fixtures byte for byte. A
# conflict anywhere before the final section would leave invalid JSON.
prefix, marker, conflict = path.read_text().partition('\n  "unreleased": ')
if not marker or "<<<<<<< " not in conflict or "<<<<<<< " in prefix:
    raise SystemExit("Conflict outside the unreleased lists")
unreleased = {field: combine(field) for field in ("methods", "cases")}
tail = json.dumps(unreleased, ensure_ascii=False, indent=2).replace("\n", "\n  ")
text = prefix + marker + tail + "\n}\n"
merged = json.loads(text)
for field, inventory in (("methods", merged["methods"]), ("cases", [c["name"] for c in merged["contractCases"]])):
    if len(set(inventory)) != len(inventory) or not set(unreleased[field]).issubset(inventory):
        raise SystemExit(f"Missing or duplicate {field} in the merged contract")
path.write_text(text)
