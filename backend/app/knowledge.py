"""Source-backed advisory context; never a substitute for project/expert approval."""
from functools import lru_cache
import json
from pathlib import Path


ROUTING_TYPES = {"IfcPipeSegment", "IfcPipeFitting", "IfcDuctSegment", "IfcDuctFitting", "IfcCableCarrierSegment", "IfcCableCarrierFitting", "IfcFlowSegment", "IfcFlowFitting", "IfcCableSegment"}
BUILDING_TYPES = {"IfcDoor", "IfcWindow", "IfcWall", "IfcWallStandardCase", "IfcSlab", "IfcBeam", "IfcColumn",
                  "IfcStair", "IfcStairFlight", "IfcMember", "IfcPlate", "IfcFooting", "IfcCurtainWall",
                  "IfcRailing", "IfcRoof", "IfcCovering", "IfcRamp", "IfcRampFlight"}


@lru_cache(maxsize=1)
def knowledge_bundle():
    return json.loads(Path(__file__).with_name("arch_str_knowledge.json").read_text(encoding="utf-8"))


def building_pair(issue):
    return all(issue[side]["ifc_type"] in BUILDING_TYPES for side in ("a", "b"))


def coordination_case_group(issue):
    types = {issue[side]["ifc_type"] for side in ("a", "b")}
    if types & {"IfcDoor", "IfcWindow"} and types & {"IfcBeam", "IfcColumn"}:
        return "AS01"
    if types & {"IfcStair", "IfcStairFlight"} and types & {"IfcBeam", "IfcSlab"}:
        return "AS02"
    if types & {"IfcWall", "IfcWallStandardCase"} and types & {"IfcBeam", "IfcColumn"}:
        return "AS03"
    if "IfcSlab" in types and types & {"IfcWall", "IfcWallStandardCase", "IfcBeam", "IfcColumn"}:
        return "AS05"
    return None


def coordination_checks(issue):
    if not building_pair(issue):
        return []
    return {"AS01": ["opening_relationship"], "AS02": ["stair_relationship"],
            "AS03": ["load_bearing_role", "connection_relationship"],
            "AS05": ["load_bearing_role", "connection_relationship"]}.get(coordination_case_group(issue), [])


def knowledge_references(issue):
    if not building_pair(issue):
        return []
    data = knowledge_bundle()
    types = {issue[side]["ifc_type"] for side in ("a", "b")}
    group = coordination_case_group(issue)
    pair_rule = {"AS01": "AS-K06", "AS02": "AS-K07", "AS03": "AS-K08", "AS05": "AS-K13"}.get(group)
    def score(rule):
        priority = 100 if (issue["kind"] == "surface_review" and rule["id"] == "AS-K04") or (issue["kind"] == "clearance" and rule["id"] == "AS-K09") else 0
        role = 25 if group in {"AS03", "AS05"} and rule["id"] == "AS-K12" else 0
        return -(priority + role + 50 * (rule["id"] == pair_rule) + 10 * len(types.intersection(rule["ifc_types"])) + (issue["kind"] in rule["kinds"])), rule["id"]
    selected = sorted(data["rules"], key=score)[:2]
    return [{"id": f"knowledge:{rule['id']}:v{data['version']}", "title": rule["title"], "version": data["version"],
             "scope": "source_grounded_advisory_not_a_standard", "trust": "app_guidance", "status": rule["status"],
             "source_urls": [data["sources"][key]["url"] for key in rule["sources"]],
             "prompt_text": rule["prompt_text"],
             "text": rule["text"] + " " + rule["limitations"]} for rule in selected]
