"""
Code & Bite - 코딩하는 밤 야식 추천 API

Streamlit 프론트엔드로부터 사용자의 입력(시간대, 예산, 배고픔 등)을 받아
가장 적합한 야식 메뉴를 점수 기반(rule-based)으로 추천하여 JSON 으로 반환합니다.
"""

import json
import random
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

DATA_FILE = Path(__file__).parent / "menus.json"


# -----------------------------------------------------------------------------
# Schemas
# -----------------------------------------------------------------------------
class RecommendRequest(BaseModel):
    """Streamlit 에서 전송되는 사용자 입력."""

    time_slot: str = Field(..., description="저녁(evening) / 심야(midnight) / 새벽(dawn)")
    budget: str = Field(..., description="low(<5천원) / mid(<1만원) / high(1만원+)")
    hunger: str = Field(..., description="light / medium / heavy")
    spicy: str = Field(..., description="low / medium / high")
    need_caffeine: bool = Field(False, description="카페인이 필요한가")
    vegetarian: bool = Field(False, description="채식 선호 여부")


class MenuItem(BaseModel):
    id: str
    name: str
    category: str
    kcal: int
    caffeine_mg: int
    focus_score: int
    tip: str
    tags: List[str]


class RecommendResponse(BaseModel):
    main: MenuItem
    side: Optional[MenuItem] = None
    reason: str
    score: int
    total_kcal: int
    total_caffeine_mg: int


# -----------------------------------------------------------------------------
# Data loading
# -----------------------------------------------------------------------------
def load_menus() -> List[dict]:
    """menus.json 을 안전하게 읽어 list 반환."""
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return []


# -----------------------------------------------------------------------------
# Recommendation Engine (rule-based)
# -----------------------------------------------------------------------------
def score_menu(menu: dict, req: RecommendRequest) -> int:
    """입력값과 메뉴 속성의 매칭 점수를 계산한다 (높을수록 적합)."""
    score = 0

    if menu.get("price_range") == req.budget:
        score += 30
    elif (req.budget == "high") or (req.budget == "mid" and menu.get("price_range") == "low"):
        score += 10

    if menu.get("hunger") == req.hunger:
        score += 25

    if menu.get("spicy") == req.spicy:
        score += 15

    if req.need_caffeine and menu.get("caffeine"):
        score += 25
    elif (not req.need_caffeine) and (not menu.get("caffeine")):
        score += 5

    if req.vegetarian and not menu.get("vegetarian"):
        return -1
    if req.vegetarian and menu.get("vegetarian"):
        score += 10

    if req.time_slot == "dawn" and menu.get("focus_score", 0) >= 4:
        score += 15
    if req.time_slot == "midnight" and menu.get("hunger") in ("light", "medium"):
        score += 10
    if req.time_slot == "evening" and menu.get("hunger") == "heavy":
        score += 10

    return score


def build_reason(req: RecommendRequest, main: dict) -> str:
    """추천 사유 문구를 동적으로 생성한다."""
    parts = []
    time_label = {"evening": "저녁", "midnight": "심야", "dawn": "새벽"}.get(req.time_slot, req.time_slot)
    parts.append(f"{time_label} 시간대")

    if req.need_caffeine:
        parts.append("카페인 보충이 필요한 상황")
    if req.vegetarian:
        parts.append("채식 선호")
    if req.spicy == "high":
        parts.append("매운 맛으로 잠 깨우기")
    elif req.spicy == "low":
        parts.append("자극적이지 않은 맛")

    hunger_label = {"light": "가볍게", "medium": "적당히", "heavy": "든든하게"}.get(req.hunger, req.hunger)
    parts.append(f"{hunger_label} 먹고 싶은 정도")

    summary = ", ".join(parts)
    return (
        f"{summary}을(를) 종합 분석한 결과, "
        f"'{main['name']}'이(가) 가장 잘 어울려요. "
        f"집중 점수 {main['focus_score']}/5, 칼로리 {main['kcal']}kcal."
    )


def recommend(req: RecommendRequest) -> RecommendResponse:
    menus = load_menus()
    if not menus:
        raise HTTPException(status_code=500, detail="메뉴 데이터를 불러올 수 없습니다.")

    scored = [(score_menu(m, req), m) for m in menus]
    scored = [pair for pair in scored if pair[0] > 0]
    if not scored:
        raise HTTPException(
            status_code=404,
            detail="조건에 맞는 메뉴를 찾을 수 없어요. 입력을 조금 바꿔보세요!",
        )

    scored.sort(key=lambda x: x[0], reverse=True)
    top_score = scored[0][0]
    top_candidates = [m for s, m in scored if s == top_score]
    main = random.choice(top_candidates)

    side = None
    if req.hunger != "light":
        side_pool = [
            m for s, m in scored
            if m["id"] != main["id"]
            and m.get("category") in ("drink", "salad", "dessert")
        ]
        if side_pool:
            side = random.choice(side_pool[: min(3, len(side_pool))])

    total_kcal = main["kcal"] + (side["kcal"] if side else 0)
    total_caffeine = main["caffeine_mg"] + (side["caffeine_mg"] if side else 0)

    return RecommendResponse(
        main=MenuItem(**main),
        side=MenuItem(**side) if side else None,
        reason=build_reason(req, main),
        score=top_score,
        total_kcal=total_kcal,
        total_caffeine_mg=total_caffeine,
    )


# -----------------------------------------------------------------------------
# FastAPI app
# -----------------------------------------------------------------------------
app = FastAPI(
    title="Code & Bite API",
    description="코딩하는 밤을 위한 야식 추천 API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "입력 형식이 올바르지 않습니다.", "errors": exc.errors()},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": f"서버 오류: {type(exc).__name__}: {exc}"},
    )


@app.get("/")
def root():
    return {
        "service": "Code & Bite API",
        "description": "코딩하는 밤 야식 추천 서비스",
        "endpoints": ["GET /health", "GET /menus", "POST /recommend"],
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/menus")
def get_menus():
    return load_menus()


@app.post("/recommend", response_model=RecommendResponse)
def post_recommend(req: RecommendRequest):
    return recommend(req)
