"""Conservative Windows path admission for native completion recapture jobs."""
from pathlib import Path
import re


def native_reopen_directory(workspace: Path, nonce: str) -> Path:
    if not isinstance(nonce, str) or re.fullmatch(r"[a-f0-9]{32}", nonce) is None:
        raise ValueError("A fresh hexadecimal UUID is required for the reopen attempt")
    root = Path(workspace).resolve()
    directory = root / ".local" / "r65r" / nonce
    # Revit creates this nested path. Windows PowerShell 5 cannot reliably read
    # it beyond MAX_PATH, even when Revit successfully writes the JSON itself.
    longest_report = directory / "capture" / "uploaded-source" / ("0" * 32) / "private" / "reviews" / ("99991231-235959-" + "0" * 32) / "BIMInsight-plan-2.1.json"
    if len(str(longest_report)) > 239:
        raise ValueError("The workspace exceeds the conservative native report path budget")
    if directory.exists():
        raise FileExistsError("Existing native attempt must be preserved")
    return directory


def validate_room_origin_claims(bindings: list[dict], parent_room_ids: list[str], renamed_rooms: list[dict]) -> None:
    """Reject authored Room IDs labelled as renamed parent-source Rooms."""
    parents = {str(value) for value in parent_room_ids}
    ids = [str(row["native_room_id"]) for row in bindings]
    if len(set(ids)) != len(ids):
        raise ValueError("A duplicate native Room cannot represent two authored zones")
    for row, identifier in zip(bindings, ids, strict=True):
        claimed_parent = row.get("source_room_renamed_in_copy")
        if type(claimed_parent) is not bool or claimed_parent != (identifier in parents):
            raise ValueError("Room parent/source origin contradicts the frozen parent inventory")
    renamed = [str(row["element_id"]) for row in renamed_rooms]
    if len(set(renamed)) != len(renamed) or set(renamed) != set(ids) & parents:
        raise ValueError("Room rename records do not match the resolved parent Room origins")
