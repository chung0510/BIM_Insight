from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


def test_reopen_report_fits_windows_native_path_budget_at_the_real_workspace():
    # Regression: a 264-character report existed, but Test-Path returned false.
    from backend.research.revit65_native_completion import native_reopen_directory

    workspace = Path("D:/dowload/BIM_Insight")
    directory = native_reopen_directory(workspace, "a" * 32)
    report = directory / "capture" / "uploaded-source" / ("b" * 32) / "private" / "reviews" / ("20261216-190420-" + "c" * 32) / "BIMInsight-plan-2.1.json"
    assert directory.is_relative_to(workspace.resolve() / ".local")
    assert len(str(report)) <= 239


@pytest.mark.parametrize("nonce", ["../escape", "a/b", "", "a" * 33, "G" * 32])
def test_reopen_rejects_non_unique_or_path_shaped_identifiers(nonce):
    from backend.research.revit65_native_completion import native_reopen_directory

    with pytest.raises(ValueError):
        native_reopen_directory(Path.cwd(), nonce)


def test_reopen_rejects_workspace_that_cannot_fit_native_report_before_launch(tmp_path):
    from backend.research.revit65_native_completion import native_reopen_directory

    with pytest.raises(ValueError, match="path budget"):
        native_reopen_directory(tmp_path / ("x" * 150), "a" * 32)


def test_reopen_directory_never_overwrites_an_existing_attempt():
    from backend.research.revit65_native_completion import native_reopen_directory

    # pytest's deeply nested Windows temp root itself exceeds this API's budget.
    workspace_root = Path(__file__).resolve().parents[2]
    with TemporaryDirectory(prefix="t-", dir=workspace_root / ".local") as temporary:
        workspace = Path(temporary)
        directory = native_reopen_directory(workspace, "a" * 32)
        directory.mkdir(parents=True)
        with pytest.raises(FileExistsError):
            native_reopen_directory(workspace, "a" * 32)


def test_native_room_origins_distinguish_parent_room_from_authored_circuit_room():
    from backend.research.revit65_native_completion import validate_room_origin_claims

    validate_room_origin_claims(
        [{"native_room_id": "10", "source_room_renamed_in_copy": True},
         {"native_room_id": "11", "source_room_renamed_in_copy": False}],
        ["10"], [{"element_id": "10"}],
    )


def test_authored_room_cannot_be_promoted_to_parent_room_by_a_rename_record():
    from backend.research.revit65_native_completion import validate_room_origin_claims

    with pytest.raises(ValueError, match="parent"):
        validate_room_origin_claims(
            [{"native_room_id": "11", "source_room_renamed_in_copy": True}],
            [], [{"element_id": "11"}],
        )


def test_parent_room_rename_and_origin_must_agree_with_each_other():
    from backend.research.revit65_native_completion import validate_room_origin_claims

    with pytest.raises(ValueError, match="rename"):
        validate_room_origin_claims(
            [{"native_room_id": "10", "source_room_renamed_in_copy": True}],
            ["10"], [],
        )


def test_two_authored_zones_cannot_reuse_the_same_native_room():
    from backend.research.revit65_native_completion import validate_room_origin_claims

    with pytest.raises(ValueError, match="duplicate"):
        validate_room_origin_claims(
            [{"native_room_id": "11", "source_room_renamed_in_copy": False},
             {"native_room_id": "11", "source_room_renamed_in_copy": False}],
            [], [],
        )
