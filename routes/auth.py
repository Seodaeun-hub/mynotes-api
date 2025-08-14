from fastapi import APIRouter, Request, Depends, Form, status
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.exceptions import HTTPException
from fastapi.templating import Jinja2Templates
from db.database import context_get_conn
from services import auth_svc
from sqlalchemy import Connection
from passlib.context import CryptContext
from pydantic import EmailStr

router = APIRouter(prefix="/auth", tags=["auth"])

templates = Jinja2Templates(directory="templates")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
#hash_password로 만들는 함수
def get_hashed_password(password: str):
    return pwd_context.hash(password)

# password가 맞는지 확인하는 함수
def verify_password(plain_password: str, hashed_password:str):
    return pwd_context.verify(plain_password, hashed_password)

#회원가입 ui
@router.get("/register")
async def register_user_ui(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="register_user.html",
        context={}
    )
#회원가입
@router.post("/register")
async def register_user(name: str = Form(min_length=2, max_length=100),
                        email: str = Form(...),
                        password: str = Form(min_length=2, max_length=30),
                        conn: Connection = Depends(context_get_conn)):
    user = await auth_svc.get_user_by_email(conn=conn, email=email)
    if user is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="해당 Email은 이미 등록되어 있습니다.")
    hashed_password = get_hashed_password(password)
    await auth_svc.register_user(conn=conn, name=name, email=email,
                           hashed_password=hashed_password)
    
    return RedirectResponse("/", status_code=status.HTTP_302_FOUND)

# 로그인 ui
@router.get("/login")
async def login_ui(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={}
    )

# 로그인
@router.post("/login")
async def login(request:Request,
                email: EmailStr = Form(...),
                password: str = Form(min_length=2, max_length=30),
                conn: Connection = Depends(context_get_conn)):
    userpass = await auth_svc.get_userpass_by_email(conn=conn, email=email)
    if userpass is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="해당 Email 사용자는 존재하지 않습니다.")
    
    is_correct_pw = verify_password(plain_password=password,
                                    hashed_password=userpass.hashed_password)
    if not is_correct_pw:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="등록하신 이메일과 패스워드 정보가 입력 정보와 맞지 않습니다.")
    request.state.session["user"] = {
        "id": userpass.id,
        "name": userpass.name,
        "email": userpass.email
    }
    return RedirectResponse("/", status_code=status.HTTP_302_FOUND)

@router.get("/logout")
async def logout(request:Request):
    request.state.session.clear()
    return RedirectResponse("/", status_code=status.HTTP_302_FOUND)
    