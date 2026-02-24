# FocusMate (스마트 타임 트래커)

> **Vibe Coding 프로젝트 평가 제출용 README**

---

## 1. 📌 프로젝트 설명 : 목표와 필요성

FocusMate는 단순 타이머가 아니라, **작업(Task)별 집중 기록을 누적**해 생산성을 높이는 도구입니다.  
사용자는 할 일을 선택한 뒤 포커스 세션(25분)을 완료하고, 완료 횟수(`focus_count`)를 통해 실제 집중 패턴을 확인할 수 있습니다.  
즉, "얼마나 오래 켰는지"가 아니라 **"무엇에 집중했는지"를 데이터로 관리**하는 데 목적이 있습니다.

---

## 2. 🧠 핵심 로직

### 2-1) 타이머 상태 전환
- `시작`: `25:00`(1500초)에서 1초씩 감소
- `일시정지`: 카운트다운 중단
- `초기화`: 타이머를 `25:00`으로 복귀
- `완료(00:00)`: 알림 표시 → 선택된 Task가 있으면 집중 카운트 API 호출 → 타이머 자동 초기화

### 2-2) 집중 세션 카운트 증가
- 프론트엔드가 타이머 완료 시 선택된 `task_id`로 `PATCH /api/tasks/{task_id}/focus` 호출
- 백엔드는 해당 Task를 조회해 `focus_count += 1` 처리 후 최신 Task 반환
- 존재하지 않는 `task_id`는 `404` + `Task not found` 반환

### 2-3) 대시보드 누적/집계 로직
- 타이머 완료 시 세션 데이터(`taskId`, `taskTitle`, `durationMinutes`, `timestamp`)를 `localStorage`에 누적 저장
- 저장된 세션을 기준으로 **일일/주간/월간 지표**(집중시간) 자동 집계
- 월간 기준으로 **Top 업무**(가장 집중 시간이 높은 업무) 계산
- 선택 업무별 목표시간(h)을 저장하고, 실투입 대비 진척도/완료예정일/다음달 예상 추가투입 시간 계산
- 진행상태를 `정상진행중`, `Delay`, `잘 진행중`, `초과달성`으로 표시

---

## 3. 🧪 핵심 로직에 대한 테스트 코드 설명 (테스트코드가 무엇인지)

### 테스트코드란?
테스트코드는 "작성한 기능이 의도대로 동작하는지 자동 검증하는 코드"입니다.  
FocusMate는 `pytest`와 `FastAPI TestClient`를 이용해 API와 핵심 비즈니스 로직을 자동으로 확인합니다.

### 현재 테스트 파일
- `test_main.py`

### 테스트가 검증하는 핵심 항목
- `GET /api/tasks`가 초기 상태에서 빈 목록을 반환하는지
- `POST /api/tasks`가 Task를 정상 생성하는지
- `PATCH /api/tasks/{task_id}/focus`가 `focus_count`를 1 증가시키는지
- 존재하지 않는 `task_id` 요청 시 `404`를 반환하는지

---

## 4. 🔌 API 설명 (요청/응답 구조 포함)

### 데이터 모델 (`Task`)
```json
{
	"id": 1,
	"title": "Deep Work",
	"focus_count": 0,
	"completed": false
}
```

### API 명세
| Method | Endpoint | Request 구조 | Response 구조 (예시) | 기능 설명 |
|---|---|---|---|---|
| GET | `/api/tasks` | 없음 | `[Task, ...]` | 전체 할 일 조회 |
| POST | `/api/tasks` | Body: `{"title":"문서 작성"}` | `Task` | 새 할 일 추가 |
| PATCH | `/api/tasks/{task_id}/focus` | Path: `task_id` (int) | `Task` | 해당 할 일의 `focus_count` +1 |
| DELETE | `/api/tasks/{task_id}` | Path: `task_id` (int) | 없음 (`204 No Content`) | 특정 할 일 삭제 |

### 요청/응답 예시

#### GET `/api/tasks`
**Response 200**
```json
[
	{
		"id": 1,
		"title": "Deep Work",
		"focus_count": 2,
		"completed": false
	}
]
```

#### POST `/api/tasks`
**Request Body**
```json
{
	"title": "README 정리"
}
```
**Response 201**
```json
{
	"id": 2,
	"title": "README 정리",
	"focus_count": 0,
	"completed": false
}
```

#### PATCH `/api/tasks/{task_id}/focus`
**Response 200**
```json
{
	"id": 2,
	"title": "README 정리",
	"focus_count": 1,
	"completed": false
}
```
**Response 404**
```json
{
	"detail": "Task not found"
}
```

#### DELETE `/api/tasks/{task_id}`
**Response 204**
```text
No Content
```
**Response 404**
```json
{
	"detail": "Task not found"
}
```

---

## 5. 🖥️ UI

- 단일 파일 `index.html` 기반 (Vanilla HTML/CSS/JS)
- 중앙 카드형 레이아웃 + 큰 타이머 텍스트
- 할 일 추가/목록/선택(active)/삭제 기능
- `focus_count`만큼 불꽃(`🔥`) 아이콘 표시
- 타이머 통계(리셋 횟수, 총 경과시간) 우측 표시
- 총 경과시간은 `localStorage`에 저장되어 새로고침 후에도 유지
- 타이머 오른쪽에 **실제 대시보드** 표시
	- 현재 시각, 일일/주간/월간 집중시간, 월간 Top 업무
	- 선택 업무 목표시간 입력/저장, 진행상태/완료예정일/다음달 예상 추가투입
- `가상 대시보드 열기` 버튼으로 `dashboard.html` 새 창 오픈
	- 2월 1일/2일 샘플 일일 데이터 + 주간/월간 예시 지표 제공

---

## 6. ✅ 실제로 실행 가능한 상태인지 여부

현재 프로젝트는 아래 조건에서 **실행 가능한 상태**로 구성되어 있습니다.

- 백엔드: `main.py` (FastAPI) + SQLite + SQLAlchemy
- 프론트엔드: `index.html`에서 API 호출
- 테스트: `test_main.py` + `pytest`
- 의존성: `requirements.txt` 제공

> 즉, Python 환경과 패키지 설치만 완료되면 로컬에서 바로 실행/검증 가능합니다.

---

## 7. 📦 제출물 - GitHub Repository

- Repository URL: `https://github.com/beat755-jung/FocusMate`

---

## 8. 🚀 제출물 - 실행 방법

### 8-1) 저장소 클론
```bash
git clone https://github.com/beat755-jung/FocusMate.git
cd FocusMate
```

### 8-2) 가상환경(venv) 생성/활성화

#### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

#### macOS / Linux
```bash
python -m venv .venv
source .venv/bin/activate
```

### 8-3) 패키지 설치
```bash
pip install -r requirements.txt
```

### 8-4) 백엔드 실행
```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### 8-5) 프론트엔드 실행
- `index.html` 파일을 브라우저에서 열기

### 8-6) 대시보드 확인 방법
- 메인 화면 오른쪽 패널에서 실제 누적 대시보드 확인
- 업무 선택 후 목표시간(h) 입력 → `목표 저장` 클릭
- `가상 대시보드 열기` 클릭 시 샘플 대시보드(`dashboard.html`)를 새 창으로 확인

### 8-7) 테스트 실행
```bash
pytest -q
```

---

## 9. 📸 제출물 - 실행 화면 캡처

> 아래는 캡처 자리표시자(Placeholder)입니다.  
> **불꽃(🔥) 아이콘이 잘 보이도록** 할 일 목록 영역을 포함해 캡처해 주세요.

![메인화면](./images/screenshot0.png)

![할일목록추가화면](./images/screenshot1.png)

![집중완료화면](./images/screenshot2.png)

![작업선택_불꽃표시화면](./images/screenshot3.png)

![목표저정_및_선택업무목표화면](./images/screenshot4.png)

![가상대쉬보드화면](./images/screenshot5.png)