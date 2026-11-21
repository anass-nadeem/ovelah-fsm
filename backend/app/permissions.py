from fastapi import HTTPException

OPERATIONAL = {"customers", "branches", "jobs", "items", "quotations", "invoices"}
FINANCIAL = {"credits", "balances", "expenses", "assets"}
ALL = OPERATIONAL | FINANCIAL | {"settings", "users", "activity", "assignments"}
PERMISSIONS = {
    "owner": {f"{module}.{action}" for module in ALL for action in ("read","write","delete")},
    "office": {f"{module}.{action}" for module in OPERATIONAL | {"assignments"} for action in ("read","write")}
              | {"settings.read"},
    "technician": {"jobs.read","jobs.progress","customers.read","branches.read","assignments.read"},
    "legacy": {f"{module}.{action}" for module in OPERATIONAL | FINANCIAL | {"settings"} for action in ("read","write","delete")},
}
for role in ("owner", "office"):
    PERMISSIONS[role].add("jobs.progress")
for role in ("owner", "office", "technician"):
    PERMISSIONS[role].update({"attachments.read","attachments.write"})


def check(role, permission):
    if permission not in PERMISSIONS.get(role, set()):
        raise HTTPException(403, "Your account does not have this permission.")
