"""The adopted teaching rubric is traceable and keeps the agreed assessment contract."""
import json
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "revit-addin/rubric/bim-insight-arch-65-v1.json"


def profile():
    assert PROFILE.is_file(), "The finalized profile must exist separately from the retained draft."
    return json.loads(PROFILE.read_text(encoding="utf-8"), parse_float=Decimal)


def test_adopted_profile_keeps_65_criteria_and_agreed_weights():
    rubric = profile()
    assert rubric["status"] == "project_baseline" and rubric["version"] == "1.0.0"
    rows = rubric["criteria"]
    assert {x["id"] for x in rows} == {f"D{i:02}" for i in range(1, 32)} | {f"M{i:02}" for i in range(1, 35)}
    assert len(rows) == 65
    for group, count, points in [("drawing", 31, 60), ("model", 34, 40)]:
        selected = [x for x in rows if x["group"] == group]
        assert len(selected) == count and sum(x["max_points"] for x in selected) == points
    assert sum(x["mode"] == "automatic" for x in rows) == 52
    assert sum(x["max_points"] for x in rows if x["mode"] == "manual") == Decimal("23.5")


def test_every_criterion_explains_its_basis_and_measurement_limits():
    rubric = profile()
    sources = {x["id"]: x for x in rubric["sources"]}
    assert len(sources) == len(rubric["sources"])
    assert {urlparse(x["url"]).hostname for x in sources.values()} >= {"help.autodesk.com", "www.cmu.edu", "teaching.cornell.edu"}
    for source in sources.values():
        assert urlparse(source["url"]).scheme == "https"
        assert source["accessed_on"] == "2026-11-21" and source["supports"] and source["limitation"]
    for row in rubric["criteria"]:
        assert row["rationale"] and row["limitation"] and row["requirement"]
        assert row["source_ids"] and set(row["source_ids"]) <= sources.keys()
    assert rubric["adopted_on"] == "2026-11-21" and rubric["adoption_basis"]
    assert rubric["assignment_brief"] and rubric["scoring_policy"]


def test_manual_criteria_have_observable_zero_half_full_descriptors():
    for row in profile()["criteria"]:
        levels = row["scoring_levels"]
        if row["mode"] == "manual":
            assert [x["fraction"] for x in levels] == [0, Decimal("0.5"), 1]
            assert len({x["description"] for x in levels}) == 3
            assert all(len(x["description"]) >= 30 for x in levels)
        else:
            assert levels == [], "Automatic checks use their declared binary condition."


def test_source_and_distributable_select_baseline_without_destroying_draft():
    rubric = profile()
    draft = json.loads((PROFILE.parent / "bim-insight-arch-65-draft-v1.json").read_text(encoding="utf-8"))
    assert draft["status"] == "draft_for_review" and draft["id"] != rubric["id"]
    csproj = (ROOT / "revit-addin/BimInsight.Revit2027/BimInsight.Revit2027.csproj").read_text(encoding="utf-8")
    assert '../rubric/bim-insight-arch-65-v1.json' in csproj
