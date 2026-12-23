"""Per-tool wording and flags for the generated ESET tools (read by generated.py)."""
import re

from .generated_ops import OPS

NEVER_SERVED = frozenset()

# No live account has run any of these tools.
UNTESTED = True

PAGING_PARAMS = (("page_size", "page_token"),)

# Never returned by any tool except the secret tools below.
DROP_FIELDS = ("deviceToken", "device_token", "password", "client_secret", "access_token", "refresh_token",
               "downloadUrl", "enrollmentLinks", "enrollmentLink")

# A read sent as POST is safe to repeat like a GET.
READ_POST_KWARGS = {"read_only": True}

_SECRET_WHAT = {
    "installers_get_installer": "the installer's download URL, which installs the agent and enrolls the device into this tenant without further credentials",
    "installers_create_installer": "the new installer, including its download URL, which installs the agent and enrolls the device into this tenant without further credentials",
    "installers_generate_gpo_sccm_file": "a generated GPO/SCCM file (base64) that deploys the agent and enrolls devices into this tenant",
    "batch_get_enrollment_links": "per-device mobile enrollment links; anyone holding a link can finish enrolling a device into this tenant until it expires",
}
SECRET_TOOLS = {}
for _op in OPS:
    for _k, _v in _SECRET_WHAT.items():
        if _op["name"].endswith(_k) or (_k == "batch_get_enrollment_links" and "batchGetEnrollmentLinks" in _op["path"]):
            SECRET_TOOLS[_op["name"]] = _v
SECRET_TOOLS = {n: "Returns " + w + "." for n, w in SECRET_TOOLS.items()}

_UNDO = " It cannot be undone from here."
_REVERSE = " Sending the same request again changes nothing more; undo by sending the opposite change."


def _SENSITIVE(path: str) -> str:
    for key, what in (("quarantined-objects/count", "a count of quarantined objects"),
                      ("quarantine", "quarantined files and emails: names, senders, recipients, subjects, hashes"),
                      ("user-accounts", "ESET user accounts: names and email addresses"),
                      ("user-management", "protected users: names, email addresses and licence state"),
                      ("role-assignments", "who holds which role and scope"), ("permissions", "the access permissions in the tenant"),
                      ("indicators", "incident indicators: file paths, process command lines, network and user details"),
                      ("device_tasks", "device task definitions, targets and run results"),
                      ("policies", "security policy settings, which can include exclusions and proxy settings"),
                      ("installers", "installer records (download links withheld)"),
                      ("enrollment", "mobile device enrollment links"),
                      ("devices", "device details: hostnames, IP addresses, operating system, products, components, tags")):
        if key in path:
            return "Returns " + what + "."
    return "Returns personal, account or security details."


def _effect(op) -> str | None:
    m, p, s = op["method"], op["path"], op["summary"].split(". ")[0].lower()
    if op["cls"] not in ("write", "high_risk"):
        if op["cls"] == "restricted_read" and op["name"] not in SECRET_TOOLS:
            return _SENSITIVE(p)
        if op["name"] in SECRET_TOOLS:
            return "The content is shown only in this answer and is not logged or kept by this server."
        return None
    if "unblock" in p:
        return "Lifts the block so the executable can run again. Block it again to undo."
    if "quarantine" in p:
        if "restore" in p.lower():
            return "Restores quarantined files to their original location; they may be malicious." + _UNDO
        return "Permanently deletes quarantined files in ESET." + _UNDO
    if "gpo-sccm" in p:
        return "Generates a file; nothing in ESET is changed, but the file grants enrollment (the content is shown only in this answer and is not logged or kept by this server)."
    if m == "DELETE" or s.startswith("delete"):
        extra = " Subgroups under it are deleted too." if "/groups/" in p else ""
        return "Deletes it permanently in ESET." + extra + _UNDO + " Create it again to get an equivalent one back."
    if "batchImport" in p:
        return "Imports devices into ESET; each call can add devices again." + _UNDO
    if "batchActivateProduct" in p:
        return "Starts a product activation task on the mobile devices, which consumes licence units." + _UNDO
    if "assignRole" in p or "revokeRole" in p:
        return "Changes what the subject is allowed to do in ESET." + _REVERSE
    if "device_tasks" in p and m == "POST" and not p.endswith(("Targets", "Triggers")):
        return "Creates a device task that can run on devices; every call creates another task." + _UNDO
    if "resolve" in p:
        return "Marks detections as resolved." + _UNDO
    if m == "POST" and re.search(r"(/groups|/edr-rules|/edr-rule-exclusions|/roles|/policies|/policy-assignments|/comments|/installers)$", p):
        return "Creates a new record; every call creates another one. Delete it to undo."
    return f"Changes the record in ESET ({op['summary'].split('. ')[0].rstrip('.')})." + _REVERSE


EFFECTS = {op["name"]: e for op in OPS if (e := _effect(op))}

# Calls that create a record each time they are sent.
NOT_IDEMPOTENT = frozenset(
    op["name"] for op in OPS
    if op["cls"] in ("write", "high_risk") and op["method"] == "POST"
    and re.search(r"(/groups|/edr-rules|/edr-rule-exclusions|/roles|/policies|/policy-assignments|/comments|/installers|/device_tasks|:batchImport|:generate)$", op["path"])
)

# POST calls that replace a stored value.
OVERWRITES = frozenset(
    op["name"] for op in OPS
    if op["cls"] in ("write", "high_risk") and op["method"] in ("POST", "PUT", "PATCH")
    and re.search(r":(rename|move|update\w*|resolve|setMasterDevice|unsetMasterDevice|disable)$|basic-attributes:update|text:update", op["path"])
)
