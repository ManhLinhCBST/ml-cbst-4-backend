from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import time

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # cho phép frontend gọi
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ======================================================
# DATA MODEL
# ======================================================
class InputData(BaseModel):
    problem: str
    area: str
    goal: str
    people: str
    decision_source: str  # "one" | "many" | "unclear"
    pain: str


# ======================================================
# CONSTANTS & NOTES (TRỤC GIỮ HỆ)
# ======================================================
SYSTEM_TYPES = {
    "A": "Overloaded system",
    "B": "Role-overlap system",
    "C": "Decision-bottleneck system",
    "D": "Goal-ambiguity system",
    "E": "Dependency system"
}

STRUCTURAL_KEYWORDS = [
    "ai", "làm", "việc", "quyết", "chờ",
    "phụ thuộc", "phải", "xử lý", "vai"
]

EMOTIONAL_KEYWORDS = [
    "cảm thấy", "stress", "áp lực",
    "lo lắng", "mệt mỏi", "chán", "buồn"
]

META_KEYWORDS = [
    "vì sao tôi", "bản chất", "ý nghĩa",
    "tại sao tôi", "nhận thức", "tư duy"
]

COOLDOWN_SECONDS = 0
LAST_ANALYSIS_TIME = {}

SCOPE_NOTE = (
    "Kết quả này chỉ áp dụng cho vấn đề bạn vừa mô tả, "
    "không đại diện cho toàn bộ con người hay cuộc sống của bạn."
)

RESPONSIBILITY_NOTE = (
    "Phân tích này mô tả cấu trúc vận hành, "
    "không đánh giá đúng–sai hay năng lực của bất kỳ cá nhân nào."
)

CONFIDENCE_NOTE = (
    "Hệ của bạn có nhiều yếu tố chồng lên nhau. "
    "Engine chọn điểm nghẽn có ảnh hưởng lớn nhất để xử lý trước."
)


# ======================================================
# HELPER FUNCTIONS
# ======================================================
def contains_any(text, keywords):
    text = text.lower()
    return any(k in text for k in keywords)


def is_structural_enough(data: InputData):
    text = f"{data.problem} {data.pain}".lower()
    return contains_any(text, STRUCTURAL_KEYWORDS)


def is_emotional_only(data: InputData):
    text = f"{data.problem} {data.pain}".lower()
    return (
        contains_any(text, EMOTIONAL_KEYWORDS)
        and not contains_any(text, STRUCTURAL_KEYWORDS)
    )


def is_meta_question(data: InputData):
    text = f"{data.problem} {data.goal}".lower()
    return contains_any(text, META_KEYWORDS)


# ======================================================
# SYSTEM CLASSIFICATION (SCORING-BASED)
# ======================================================
def classify_system(data: InputData):
    score = {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0}
    text = f"{data.problem} {data.pain}".lower()

    if "nhiều" in text or "quá tải" in text:
        score["A"] += 2

    if data.decision_source == "one":
        score["C"] += 2
        score["E"] += 1

    if "phụ thuộc" in text:
        score["E"] += 2

    if "không rõ mục tiêu" in text or "không biết để làm gì" in text:
        score["D"] += 2

    return max(score, key=score.get)


# ======================================================
# BOTTLENECK & INTERVENTION
# ======================================================
def detect_bottleneck(system_type):
    return {
        "A": "Không có giới hạn cho dòng việc đi vào hệ",
        "B": "Một vai gánh nhiều trách nhiệm xung đột",
        "C": "Quyết định bị dồn vào một điểm duy nhất",
        "D": "Hành động tồn tại nhưng mục tiêu không rõ",
        "E": "Hệ phụ thuộc vào một cá nhân"
    }.get(system_type, "Chưa xác định rõ điểm nghẽn")


def minimal_intervention(system_type):
    actions = {
        "A": [
            "Giới hạn số việc đang xử lý đồng thời ≤ 3",
            "Đặt một tiêu chí cố định để từ chối việc mới"
        ],
        "B": [
            "Tách vai có trách nhiệm xung đột",
            "Mỗi vai chỉ giữ một loại quyết định"
        ],
        "C": [
            "Tách quyết định nhỏ ra khỏi điểm trung tâm",
            "Chỉ giữ quyết định ảnh hưởng phạm vi hoặc thời hạn"
        ],
        "D": [
            "Viết rõ một mục tiêu đo được",
            "Loại bỏ các việc không liên quan mục tiêu đó"
        ],
        "E": [
            "Chỉ định người thay thế quyết định trong 7 ngày",
            "Biến quyết định lặp lại thành quy tắc cố định"
        ]
    }
    return actions.get(system_type, [])[:3]


# ======================================================
# MAIN ENGINE ENDPOINT
# ======================================================
@app.post("/analyze")
def analyze(data: InputData):
    user_key = "anonymous"
    now = time.time()

    # ------------------
    # Cooldown Guard
    # ------------------
    if user_key in LAST_ANALYSIS_TIME:
        if now - LAST_ANALYSIS_TIME[user_key] < COOLDOWN_SECONDS:
            return {
                "notice": (
                    "Hãy thử áp dụng hành động đã đề xuất trước khi soi lại."
                )
            }

    # ------------------
    # Scope Guards
    # ------------------
    if is_meta_question(data):
        return {
            "notice": (
                "Engine 4.0 chỉ phân tích cấu trúc vận hành, "
                "không trả lời câu hỏi bản chất hay ý nghĩa."
            )
        }

    if is_emotional_only(data):
        return {
            "notice": (
                "Công cụ này không xử lý cảm xúc. "
                "Hãy mô tả ai làm gì, ai quyết, vướng ở đâu."
            )
        }

    if not is_structural_enough(data):
        return {
            "error": (
                "Mô tả chưa đủ cấu trúc. "
                "Hãy viết theo dạng: ai làm gì, ai quyết, vướng ở đâu."
            )
        }

    # ------------------
    # Run Engine
    # ------------------
    system_type = classify_system(data)
    bottleneck = detect_bottleneck(system_type)
    actions = minimal_intervention(system_type)

    LAST_ANALYSIS_TIME[user_key] = now

    return {
        "system_type": SYSTEM_TYPES[system_type],
        "core_issue": bottleneck,
        "actions": actions,
        "note": "Chỉ chọn 1 hành động để làm trước. Quay lại sau khi đã thử.",
        "scope_note": SCOPE_NOTE,
        "responsibility_note": RESPONSIBILITY_NOTE,
        "confidence_note": CONFIDENCE_NOTE
    }
