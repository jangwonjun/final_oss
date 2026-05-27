"""
Code & Bite - Streamlit Frontend

사용자 입력을 받아 FastAPI 백엔드 (/recommend) 에 전송하고,
반환된 추천 결과를 화면에 표시한다.
"""

import os
from typing import Optional

import requests
import streamlit as st

# Docker compose 네트워크에서는 서비스명(backend)으로 접근, 로컬에서는 localhost.
# 환경변수 BACKEND_URL 로 오버라이드 가능.
BACKEND_URL = os.environ.get("BACKEND_URL", "http://backend:8000")

# -----------------------------------------------------------------------------
# Page config
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Code & Bite - 코딩하는 밤 야식 추천",
    page_icon="🍜",
    layout="centered",
)

# -----------------------------------------------------------------------------
# Header
# -----------------------------------------------------------------------------
st.title("🍜 Code & Bite")
st.caption("코딩하는 밤, 무엇을 먹을지 고민될 때")
st.markdown(
    """
    <div style='background: linear-gradient(135deg, #1f2937 0%, #111827 100%); 
                padding: 16px; border-radius: 12px; color: #f9fafb; margin-bottom: 16px;'>
        🌙 새벽까지 코딩하는 당신을 위한 <b>맞춤 야식 추천 서비스</b><br/>
        몇 가지 입력만 해주시면 가장 잘 어울리는 메뉴를 골라드릴게요.
    </div>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# Sidebar - Backend status
# -----------------------------------------------------------------------------
with st.sidebar:
    st.subheader("🔧 시스템 상태")
    st.write(f"**Backend URL**: `{BACKEND_URL}`")
    try:
        r = requests.get(f"{BACKEND_URL}/health", timeout=2)
        if r.ok:
            st.success("FastAPI 서버 연결 정상 ✅")
        else:
            st.error(f"FastAPI 응답 오류: HTTP {r.status_code}")
    except requests.RequestException as e:
        st.error("FastAPI 서버에 연결할 수 없어요 ❌")
        st.caption(f"({type(e).__name__})")

    st.divider()
    st.caption("Powered by Streamlit + FastAPI + Docker on AWS EC2")
    st.caption("👨‍💻 장원준 (2024404085)")

# -----------------------------------------------------------------------------
# Input form
# -----------------------------------------------------------------------------
st.subheader("📝 오늘 밤 당신은…")

with st.form("recommend_form"):
    col1, col2 = st.columns(2)
    with col1:
        time_label = st.radio(
            "지금 몇 시쯤이에요?",
            ["저녁 (18~22시)", "심야 (22~02시)", "새벽 (02~06시)"],
            index=1,
        )
        budget_label = st.radio(
            "오늘 예산은?",
            ["5천원 이하", "5천원~1만원", "1만원 이상"],
            index=1,
        )
        hunger_label = st.radio(
            "얼마나 배고프세요?",
            ["가볍게 먹고 싶음", "적당히", "든든하게 채우고 싶음"],
            index=1,
        )
    with col2:
        spicy_label = st.radio(
            "매운 거 어때요?",
            ["순한 맛", "보통", "매워야 잠 깸"],
            index=1,
        )
        need_caffeine = st.toggle("☕ 카페인 필요해요 (졸려요)", value=False)
        vegetarian = st.toggle("🥗 채식 메뉴만 보여주세요", value=False)

    submitted = st.form_submit_button("🍽️ 야식 추천받기!", use_container_width=True)


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def label_to_value(label: str, mapping: dict) -> str:
    for key, val in mapping.items():
        if label.startswith(key):
            return val
    return list(mapping.values())[0]


def fetch_recommendation(payload: dict) -> Optional[dict]:
    try:
        resp = requests.post(f"{BACKEND_URL}/recommend", json=payload, timeout=5)
    except requests.RequestException as e:
        st.error(f"백엔드 통신 오류: {e}")
        return None

    if resp.status_code == 200:
        return resp.json()

    try:
        detail = resp.json().get("detail", resp.text)
    except Exception:
        detail = resp.text
    st.error(f"추천 실패 (HTTP {resp.status_code}): {detail}")
    return None


def render_menu_card(title: str, menu: dict, accent: str = "#f59e0b"):
    tags = " ".join([f"`{t}`" for t in menu.get("tags", [])])
    st.markdown(
        f"""
        <div style='border: 2px solid {accent}; border-radius: 12px; padding: 16px;
                    margin-bottom: 12px; background-color: #fff7ed;'>
            <div style='color:{accent}; font-weight:bold; font-size:14px;'>{title}</div>
            <div style='font-size:22px; font-weight:bold; color: #111;'>🍴 {menu['name']}</div>
            <div style='color:#374151; margin-top:8px;'>
                🔥 {menu['kcal']} kcal &nbsp;|&nbsp;
                ☕ 카페인 {menu['caffeine_mg']} mg &nbsp;|&nbsp;
                ⭐ 집중 점수 {menu['focus_score']}/5
            </div>
            <div style='margin-top:8px; color:#1f2937;'>💡 {menu['tip']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(f"태그: {tags}")


# -----------------------------------------------------------------------------
# Submit handler
# -----------------------------------------------------------------------------
if submitted:
    payload = {
        "time_slot": label_to_value(
            time_label,
            {"저녁": "evening", "심야": "midnight", "새벽": "dawn"},
        ),
        "budget": label_to_value(
            budget_label,
            {"5천원 이하": "low", "5천원~1만원": "mid", "1만원 이상": "high"},
        ),
        "hunger": label_to_value(
            hunger_label,
            {"가볍게": "light", "적당히": "medium", "든든하게": "heavy"},
        ),
        "spicy": label_to_value(
            spicy_label,
            {"순한 맛": "low", "보통": "medium", "매워야": "high"},
        ),
        "need_caffeine": bool(need_caffeine),
        "vegetarian": bool(vegetarian),
    }

    with st.expander("🛰️ FastAPI 로 보낸 입력값", expanded=False):
        st.json(payload)

    with st.spinner("🍳 메뉴를 고르는 중..."):
        result = fetch_recommendation(payload)

    if result:
        st.success("추천 완료!")
        st.divider()
        st.subheader("🎯 오늘 밤 당신의 메뉴")

        render_menu_card("MAIN MENU", result["main"], accent="#ef4444")
        if result.get("side"):
            render_menu_card("+ SIDE", result["side"], accent="#10b981")

        col1, col2, col3 = st.columns(3)
        col1.metric("매칭 점수", f"{result['score']} 점")
        col2.metric("총 칼로리", f"{result['total_kcal']} kcal")
        col3.metric("총 카페인", f"{result['total_caffeine_mg']} mg")

        st.info(f"📌 추천 사유: {result['reason']}")

        with st.expander("📦 FastAPI 응답 원본 (JSON)", expanded=False):
            st.json(result)

# -----------------------------------------------------------------------------
# Footer
# -----------------------------------------------------------------------------
st.divider()
st.caption(
    "이 앱은 Streamlit → FastAPI(POST /recommend) 로 요청을 보내고, "
    "FastAPI 가 반환한 JSON 을 화면에 표시합니다. "
    "전체 스택은 Docker 컨테이너로 묶여 AWS EC2 에서 실행됩니다."
)
