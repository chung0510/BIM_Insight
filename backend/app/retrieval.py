import re

from fastapi import HTTPException
from app.knowledge import ROUTING_TYPES, building_pair, knowledge_references


GUIDES = {
    "intersection": "Giao hình học: xác minh đúng bộ nguồn và hệ tọa độ. Ưu tiên xem xét đổi tuyến cơ điện; giữ yêu cầu vận hành. Lỗ mở chỉ là phương án phối hợp sau phê duyệt kết cấu. Luôn kiểm tra lại hình học sau thay đổi.",
    "clearance": "Thiếu khoảng hở theo ngưỡng người dùng chọn: kiểm tra yêu cầu cách nhiệt, bảo trì, lắp đặt và cao độ tuyến. Chưa coi ngưỡng thử nghiệm là quy chuẩn. Xem xét đổi tuyến cơ điện rồi kiểm tra lại hình học.",
    "surface_review": "Giao hoặc tiếp xúc bề mặt chưa đủ để khẳng định xuyên khối. Chỉ đề xuất xác minh hình học, ý đồ thiết kế và mô hình kín. Chưa đề xuất di chuyển cấu kiện khi bằng chứng còn mơ hồ.",
}

BUILDING_GUIDES = {
    "no_clash": "Không giao chỉ trong phạm vi cặp hình học đã kiểm chứng. Không suy thành toàn công trình an toàn, đúng thiết kế hoặc đạt quy chuẩn; kiểm yêu cầu dự án và dữ liệu còn thiếu.",
    "intersection": "Rà soát phối hợp Kiến trúc–Kết cấu: kiểm nguồn, tọa độ, cấu kiện chủ và ý đồ thiết kế. Giao hình học chưa tự là lỗi. Không tự di chuyển dầm/cột; kiểm lại sau phương án được duyệt.",
    "clearance": "Kiểm khoảng hở theo yêu cầu đã được xác nhận. Khoảng cách mesh không tự là tĩnh không hoặc vùng sử dụng cửa/thang. Cần căn cứ dự án và rà soát thiết kế.",
    "surface_review": GUIDES["surface_review"],
}

GENERAL_GUIDES = {
    "intersection": "Đối chiếu nguồn, hệ tọa độ, loại và vai trò của hai cấu kiện. Xác minh ý đồ thiết kế trước khi đề xuất thay đổi; không tự di chuyển kết cấu hoặc suy bộ môn từ đối tượng chưa phân loại.",
    "clearance": "Đối chiếu yêu cầu dự án và phạm vi đo trước khi diễn giải khoảng cách; cần người phụ trách xác nhận, không tự coi ngưỡng thử là quy chuẩn.",
    "surface_review": GUIDES["surface_review"],
}


def retrieve(projects, project_id, revision, issue, document_ids):
    kind = issue["kind"]
    building = building_pair(issue)
    routing = any(issue[side]["ifc_type"] in ROUTING_TYPES for side in ("a", "b"))
    prefix, guides = ("building:", BUILDING_GUIDES) if building else ("", GUIDES) if routing else ("general:", GENERAL_GUIDES)
    references = [{"id": f"guide:{prefix}{kind}:v1", "title": "Hướng dẫn phối hợp trong BIM Insight", "version": "1", "scope": "general_coordination_guidance_not_a_standard", "trust": "app_guidance", "text": guides[kind]}]
    keywords = "pipe duct beam ống dầm tuyến" if routing else "cửa cửa sổ thang chiếu nghỉ tường dầm cột sàn lỗ mở"
    terms = set(re.findall(r"\w+", f"{issue['a']['ifc_type']} {issue['b']['ifc_type']} {keywords}".lower()))
    candidates = []
    for identifier in dict.fromkeys(document_ids):
        report = projects.read_report(identifier)
        if report.get("project_id") != str(project_id) or report.get("kind") != "pdf" or report.get("status") not in {"completed", "partial"}:
            raise HTTPException(422, "ai_reference_invalid")
        for page in (report.get("result") or {}).get("pages", []):
            text = page.get("text_preview", "").strip()
            if not text:
                continue
            score = len(terms.intersection(re.findall(r"\w+", text.lower())))
            candidates.append((score, {"id": f"pdf:{identifier}:p{page['page']}", "inspection_id": identifier, "title": report["name"], "version": report["sha256"][:12], "sha256": report["sha256"], "page": page["page"], "scope": "first_2000_characters_of_page_no_ocr", "trust": "untrusted_reference_text", "text": text[:600]}))
    if document_ids and not candidates:
        raise HTTPException(422, "ai_reference_no_text")
    documents = [item for _, item in sorted(candidates, key=lambda item: item[0], reverse=True)[:2]]
    knowledge = knowledge_references(issue)
    # Keep the existing three-reference/context budget and an explicitly selected PDF.
    references.extend(([knowledge[0], documents[0]] if documents else knowledge) if knowledge else documents)
    return references
