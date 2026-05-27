# 🍜 Code & Bite — 코딩하는 밤 야식 추천 서비스

> **오픈소스소프트웨어실습 — 기말고사 대체 과제**  
> Streamlit + FastAPI + Docker + AWS EC2 통합 추천 웹 애플리케이션

- **이름**: 장원준
- **학번**: 2024404085

---

## 1. 프로젝트 소개

새벽까지 코딩하는 학생/개발자를 위한 **맞춤형 야식 추천 서비스**입니다.

사용자가 Streamlit 화면에서 *시간대 / 예산 / 배고픔 정도 / 매운맛 선호 / 카페인 필요 여부 / 채식 여부* 를 입력하면, FastAPI 백엔드가 **점수 기반(rule-based) 알고리즘**으로 12개 메뉴 후보 중 가장 적합한 메인 + 사이드 메뉴를 골라 JSON 으로 반환하고, Streamlit 이 결과를 카드 UI 로 보여줍니다.

### 흐름

```
사용자 입력 (Streamlit)
  ──HTTP POST /recommend──▶ FastAPI (rule-based scoring)
                            └── menus.json 데이터셋
  ◀────── JSON 응답 ──────────
결과 카드 표시 (Streamlit)
```

### 입력 항목 (개인 차별화 포인트)

| 항목 | 옵션 |
| --- | --- |
| 시간대 | 저녁 / 심야 / 새벽 |
| 예산 | 5천원 이하 / 5천원~1만원 / 1만원 이상 |
| 배고픔 | 가볍게 / 적당히 / 든든하게 |
| 매운맛 | 순한 맛 / 보통 / 매워야 잠 깸 |
| 카페인 | 토글 (필요 / 불필요) |
| 채식 | 토글 (채식 메뉴만 보기) |

### 추천 결과에 포함되는 정보

- 메인 메뉴 + (조건부) 사이드 메뉴
- 칼로리 / 카페인 함량 / **집중 점수(★1~5)**
- 메뉴별 조리·주문 팁
- 추천 사유 (입력값 기반 동적 생성)
- 매칭 점수 (얼마나 잘 맞는지)

---

## 2. 프로젝트 구조

```
final/
├── back/                          # FastAPI 백엔드 컨테이너
│   ├── main.py                    # 추천 API (GET /menus, POST /recommend)
│   ├── menus.json                 # 12개 야식 메뉴 데이터
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── front/                         # Streamlit 프론트엔드 컨테이너
│   ├── app.py                     # UI + FastAPI 호출
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── docker-compose.yml             # 두 컨테이너 + 내부 네트워크 정의
├── .gitignore
└── README.md
```

---

## 3. 핵심 설계 결정

### (1) Streamlit ↔ FastAPI 분리
- **두 개의 컨테이너**로 분리하여 단일 책임 원칙(SRP)을 지킵니다.
- Streamlit 안에서 추천 로직을 직접 계산하지 **않고**, 반드시 `requests.post(BACKEND_URL + "/recommend", json=...)` 로 FastAPI 를 호출합니다.

### (2) Docker 내부 네트워크
- `cnb-net` 브리지 네트워크를 정의하여 컨테이너 간 통신을 격리합니다.
- 프론트엔드는 환경변수 `BACKEND_URL=http://backend:8000` 로 백엔드를 찾습니다.
- 백엔드는 외부에 노출되지 않고(`expose: 8000`) 오직 프론트엔드만 80번 포트로 외부에 노출합니다.

### (3) 외부 80번 포트 사용
- `docker-compose.yml`: `"80:8501"` — 외부 80 → Streamlit 8501.
- 브라우저에서 `http://<EC2-IP>` 로 바로 접속 가능 (포트 입력 불필요).

### (4) `restart: always` 정책
- 두 컨테이너 모두 `restart: always` 적용 — EC2 재부팅 시 자동 복구.

### (5) 추천 알고리즘 (rule-based)
- 6가지 입력값을 메뉴 속성과 비교해 가중치 점수를 합산.
- 동점일 경우 무작위 선택으로 다양성 확보.
- 채식 토글이 켜지면 비채식 메뉴는 점수 0 처리.

---

## 4. 로컬 실행 (테스트)

> 로컬에서 80번 포트가 다른 프로세스와 충돌할 경우 `docker-compose.yml` 의 `"80:8501"` 을 `"8080:8501"` 등으로 임시 변경하세요. **EC2 배포 시에는 반드시 80번**을 사용해야 합니다.

```bash
cd final
docker compose up -d --build

# 컨테이너 상태 확인
docker ps

# 브라우저: http://localhost (또는 http://localhost:8080)
```

종료:

```bash
docker compose down
```

---

## 5. AWS EC2 (Learner Lab) 배포 가이드

### Step 1. EC2 인스턴스 준비
- AMI: **Amazon Linux 2023** (또는 Ubuntu 22.04)
- 인스턴스 유형: `t2.micro` 이상 (Streamlit 메모리 고려 시 `t3.small` 권장)
- **보안 그룹 인바운드 규칙**:
  - `SSH (22)` ← 본인 IP
  - **`HTTP (80)` ← `0.0.0.0/0`** (필수)

### Step 2. SSH 접속

```bash
ssh -i <your-key.pem> ec2-user@<EC2-PUBLIC-IP>
# Ubuntu 의 경우 ubuntu@<EC2-PUBLIC-IP>
```

### Step 3. Docker 및 Git 설치

**Amazon Linux 2023:**
```bash
sudo dnf update -y
sudo dnf install -y docker git
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
exit  # 권한 적용을 위해 재접속 필요
```

**Ubuntu 22.04:**
```bash
sudo apt-get update
sudo apt-get install -y docker.io docker-compose-plugin git
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
exit
```

재접속 후 `docker compose version` 으로 정상 설치 확인.

### Step 4. 프로젝트 클론 & 실행

```bash
git clone https://github.com/jangwonjun/<이-과제-저장소이름>.git
cd <이-과제-저장소이름>

docker compose up -d --build
docker ps
```

`cnb-frontend`, `cnb-backend` 두 컨테이너가 `Up` 상태로 보이면 성공.

### Step 5. 브라우저 접속

```
http://<EC2-PUBLIC-IP>
```

Streamlit UI 가 즉시 열리고, 사이드바의 "FastAPI 서버 연결 정상 ✅" 표시로 백엔드 연동을 확인할 수 있습니다.

---

## 6. 데모 영상 체크리스트

- [ ] EC2 SSH 터미널에 접속한 화면
- [ ] `docker ps` 실행 결과 (`cnb-frontend`, `cnb-backend` 두 컨테이너 `Up`)
- [ ] 브라우저 주소창에 `http://<EC2-IP>` 입력 후 Streamlit UI 접속
- [ ] **사용자 입력**: 시간대, 예산, 배고픔, 매운맛 등 선택
- [ ] **추천 요청 버튼** 클릭
- [ ] **추천 결과** 메인 메뉴 카드 + 사이드 메뉴 카드 + 매칭 점수 표시
- [ ] (선택) "FastAPI 응답 원본 (JSON)" 영역 펼쳐서 백엔드 연동 증빙

핵심 흐름:
```
입력 → 추천 요청 → FastAPI 처리 결과 → Streamlit 결과 출력
```

---

## 7. API 직접 테스트 (선택)

백엔드 컨테이너는 외부 80번 포트로는 노출되지 않지만, EC2 안에서 직접 호출은 가능:

```bash
# EC2 SSH 접속 상태에서
docker exec -it cnb-backend curl -s http://localhost:8000/menus | head

curl -s -X POST http://localhost \
  -H "Content-Type: application/json" \
  -d '{"time_slot":"dawn","budget":"low","hunger":"medium","spicy":"high","need_caffeine":true,"vegetarian":false}'
# → 80번 포트는 Streamlit 이라 위 호출은 HTML 을 반환합니다.
# API 만 외부 노출이 필요하다면 docker-compose.yml 의 backend 서비스에 ports 를 추가하세요.
```

---

## 8. 평가 기준 자체 점검

| 평가 항목 | 충족 여부 |
| --- | --- |
| Streamlit 프론트엔드 정상 구성 | ✅ `front/app.py` |
| FastAPI 백엔드 정상 동작 | ✅ `back/main.py` (`/recommend`) |
| Streamlit → FastAPI 실제 HTTP 요청 | ✅ `requests.post` 사용 |
| FastAPI 가 JSON 으로 응답 | ✅ Pydantic `RecommendResponse` |
| Streamlit 결과 적절히 출력 | ✅ 카드 UI + 메트릭 + 사유 |
| Docker 환경 구성 | ✅ Dockerfile 2개 + docker-compose.yml |
| EC2 실행 가능 | ✅ 본 README 가이드 참고 |
| 외부 80번 포트 사용 | ✅ `"80:8501"` |
| `restart: always` | ✅ 두 서비스 모두 적용 |
| 개인 차별성 | ✅ 독창적 주제(코딩 야식) + 6개 입력 차원 + 풍부한 응답 |

---

## 9. 라이선스

학습 목적의 과제 프로젝트입니다.
