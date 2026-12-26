"""Local evidence checks only. Each docstring is also a model tool description."""
import inspect
import re
import tomllib
from pathlib import Path
from typing import Literal

from pydantic import ConfigDict, create_model

POLICY = tomllib.loads(Path(__file__).with_name("policy.toml").read_text())
Stage = Literal["DEV", "QA", "PROD"]


def analyze_error(error: str):
    """Classify signals in a reported error. Multiple causes may remain possible."""
    signals = {
        "authentication": r"oauth|expired|login|credential|aadsts|authentication",
        "authorization": r"privilege|not authorized|denied|permission|grant",
        "resource or visibility": r"does not exist|warehouse|not found",
        "connectivity": r"timeout|network|gateway|dns|connection refused",
        "ownership": r"owner|take over",
    }
    return [k for k, v in signals.items() if re.search(v, error, re.I)] or ["inconclusive"]


def policy():
    """Retrieve synthetic identity, environment, layer and administrator rules."""
    return POLICY


def inspect_m(code: str):
    """Extract literal Snowflake.Databases warehouse, role and navigation names from M without execution."""
    calls = re.findall(r'Snowflake\.Databases\s*\(\s*[^,]+,\s*"([^"]+)"', code, re.I)
    return dict(warehouses=calls, roles=re.findall(r'\bRole\s*=\s*"([^"]+)"', code, re.I),
                navigation=re.findall(r'\bName\s*=\s*"([^"]+)"', code, re.I),
                limitation="Literal hints only. Check comments, parameters and active query manually.")


def validate_environment(target: Stage, warehouse: str = "", database: str = "",
                         role: str = "", layer: str = "", technical_investigation: bool = False):
    """Compare reported resources with target policy. Technical ETL use needs separate authorization."""
    expected = dict(POLICY[target], layer=POLICY["reporting_layer"])
    observed = dict(warehouse=warehouse, database=database, role=role, layer=layer)
    result = {k: ("unknown" if not v else "matches" if v.upper() == expected[k]
                  else f"expected {expected[k]}") for k, v in observed.items()}
    if technical_investigation and layer.upper() == POLICY["technical_layer"]:
        result["layer"] = "Verify technical authorization before ETL investigation"
    return result


def check_identity(shared: bool, scheduled: bool, identity: str = ""):
    """Check reported ownership and authentication against policy. Verify connector support separately."""
    allowed = POLICY["shared" if shared else "personal"]
    if scheduled:
        allowed = [i for i in allowed if i in POLICY["refresh"]]
    return dict(allowed=allowed, matches=identity in allowed if identity else None,
                verify="Confirm owner, connector support and saved refresh credentials with administrator")


def permissions(evidence: str):
    """Find grant types mentioned in reported evidence. Mentions do not establish effective privileges."""
    needs = ["USAGE on warehouse", "USAGE on database", "USAGE on schema", "SELECT on view or table"]
    return dict(mentions=re.findall(r"\b(?:usage|select|revoke|denied|insufficient privileges)\b",
                                    evidence, re.I), verify_with_admin=needs,
                authority=POLICY["permission_changes"])


def propose(target: Stage):
    """Draft approved reporting settings for a specified environment. No changes are applied."""
    return dict(**POLICY[target], layer=POLICY["reporting_layer"],
                verify="Check role access with admin, test a copy, then verify refresh history.")


def escalate(objective: str, reported: str, suspected: str, attempted: str, request: str):
    """Draft a downloadable support report for user approval. Include uncertainties and least privilege request."""
    return f"""DataBridge | Local draft only
Objective: {objective}
User reported: {reported}
Hypothesis (unverified): {suspected}
Attempts: {attempted}
Administrator review requested: {request}
{POLICY['permission_changes']}
No live access or delivery."""


Status = Literal["investigating", "proposed", "blocked", "escalated", "unverified"]


def respond(message: str, status: Status):
    """End this turn with a natural reply and task status. Only the user can mark resolved."""
    return message


FUNCTIONS = {f.__name__: f for f in (analyze_error, policy, inspect_m, validate_environment,
                                      check_identity, permissions, propose, escalate, respond)}
SCHEMAS = {}
TOOLS = []
for name, func in FUNCTIONS.items():
    fields = {k: (p.annotation, ... if p.default is inspect.Parameter.empty else p.default)
              for k, p in inspect.signature(func).parameters.items()}
    schema = create_model(name, __config__=ConfigDict(extra="forbid", strict=True), **fields)
    SCHEMAS[name] = schema
    TOOLS.append(dict(type="function", function=dict(name=name, description=func.__doc__,
                                                    parameters=schema.model_json_schema())))
