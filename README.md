# MyNotes API

개인 메모와 일정을 관리할 수 있는 FastAPI 기반 웹 애플리케이션입니다.  
사용자는 회원가입/로그인 후 자신의 메모와 일정을 CRUD(생성, 조회, 수정, 삭제)할 수 있습니다.

---

## 주요 기능

- 회원가입 및 로그인 (세션/Redis 기반)
- 사용자별 메모/일정 관리 (본인 데이터만 조회/수정/삭제 가능)
- Bootstrap 기반 반응형 UI
- MySQL 연동 (SQLAlchemy, 비동기 지원)
- Jinja2 템플릿 엔진 사용

---

## 설치 및 실행

1. **의존성 설치**
    ```
    pip install -r requirements.txt
    ```

2. **DB 준비**
    - MySQL에 DB 및 테이블 생성  
      (user, notes, events 테이블에 user_id 컬럼 포함)

3. **환경 변수(.env) 설정**
    ```
    DATABASE_CONN=mysql+aiomysql://user:password@localhost:3306/notes_db
    REDIS_URL=redis://localhost:6379/0
    SECRET_KEY=your-secret-key
    ```

4. **서버 실행**
    ```
    uvicorn main:app --reload --port=8081
    ```

---

## 폴더 구조

```
.
├── main.py
├── routes/
├── services/
├── schemas/
├── templates/
├── static/
├── db/
├── utils/
└── README.md
```

---

## 사용 기술

- FastAPI
- SQLAlchemy (Async)
- MySQL
- Redis (세션)
- Jinja2
- Bootstrap 5

