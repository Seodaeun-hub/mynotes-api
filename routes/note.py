from fastapi import APIRouter, FastAPI, Request, status, Form, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.exceptions import HTTPException
from sqlalchemy import Connection, text
from sqlalchemy.exc import SQLAlchemyError
from db.database import context_get_conn, direct_get_conn
from schemas import note_schema, event_schema
from services import note_svc, auth_svc

router = APIRouter(tags=["notes"])
templates = Jinja2Templates(directory="templates")

# CARD 안에 최근 메모, 일정 넣기
@router.get("/")
async def home(request: Request, conn: Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    user_id = user["id"] if user else None

    # user가 있으면 본인 메모/일정만, 없으면 전체 메모/일정 또는 빈 리스트
    if user_id:
        memos, events = await note_svc.home(conn, user_id)
    else:
        memos, events = [], []

    return templates.TemplateResponse(
        "index.html",
        {"request": request, "memos": memos, "events": events, "user": user}
    )

# 새 메모 ui
@router.get("/memos/new")
async def new_memo_ui(request: Request):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    return templates.TemplateResponse(
        request=request,
        name = "memo_form.html",
        context = {"user":user}
    )

# 새 메모 작성
@router.post("/memos/new")
async def new_memo(request: Request,
             title : str =Form(min_length=2, max_length=200),
             content : str =Form(min_length=2, max_length=4000),
             conn: Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    await note_svc.new_memo(conn=conn, title=title, content=content, user_id=user_id)
    return RedirectResponse("/memos", status_code=status.HTTP_303_SEE_OTHER)

    
# 새 이벤트 ui   
@router.get("/events/new")
async def new_event_ui(request: Request):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    return templates.TemplateResponse(
        request=request,
        name = "event_form.html",
        context={"user":user}
    )

# 새 이벤트 작성
@router.post("/events/new")
async def new_event(request:Request,
              title : str =Form(min_length=2, max_length=200),
              description : str =Form(min_length=2, max_length=4000),
              start_at: str = Form(...),
              end_at : str = Form(...),
              conn : Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    await note_svc.new_event(conn=conn, title=title, description=description, start_at=start_at, end_at=end_at, user_id=user_id)
    return RedirectResponse("/events", status_code=status.HTTP_302_FOUND)
    
    
@router.get("/memos")
async def memos_index(request: Request, conn: Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    memo_list = await note_svc.memos_index(conn, user_id)

    return templates.TemplateResponse(
        request=request,
        name="memos.html",
        context={"memos":memo_list, "user": user}
    )


@router.get("/events")
async def events_index(request: Request, conn: Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    event_list = await note_svc.events_index(conn, user_id)

    return templates.TemplateResponse(
        request=request,
        name="events.html",
        context={"events":event_list, "user":user}
    )


@router.get("/memos/{id}")
async def memos_index_detail(request:Request,
                       id : int,
                       conn: Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    memo_obj = await note_svc.memos_index_detail(conn, id, user_id)

    return templates.TemplateResponse(
        request=request,
        name = "memo_detail.html",
        context={"memo" : memo_obj, "user":user}
    )


@router.get("/events/{id}")
async def events_index_detail(request:Request,
                       id : int,
                       conn: Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    event_obj = await note_svc.events_index_detail(conn,id, user_id)

    return templates.TemplateResponse(
        request=request,
        name = "event_detail.html",
        context={"event" : event_obj, "user":user}
    )
    

# 메모 수정 ui
@router.get("/memos/{id}/edit")
async def memos_edit_ui(request: Request,
                  id: int,
                  conn: Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]

    memo = await note_svc.memos_edit_ui(conn,id, user_id)
    return templates.TemplateResponse(
        request=request,
        name="memo_edit.html",
        context={"memo": memo, "user": user}
    )

# 메모 수정
@router.post("/memos/{id}/edit")
async def memos_edit(request : Request,
               id : int,
               title : str = Form(min_length=2,max_length=200),
               content : str = Form(min_length=2, max_length=4000),
               conn : Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    await note_svc.memos_edit(conn=conn, id=id, title=title, content=content, user_id=user_id)
    return RedirectResponse(f"/memos/{id}",status_code=status.HTTP_302_FOUND)
    

# 일정 수정 ui
@router.get("/events/{id}/edit")
async def events_edit_ui(request: Request,
                  id: int,
                  conn: Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
        
    event = await note_svc.events_edit_ui(conn,id, user_id)
    return templates.TemplateResponse(
        request=request,
        name="event_edit.html",
        context={"event":event, "user": user}
    )
# 일정 수정
@router.post("/events/{id}/edit")
async def events_edit(request : Request,
               id : int,
               title : str = Form(min_length=2,max_length=200),
               description : str  = Form(min_length=2, max_length=4000),
               conn : Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    await note_svc.events_edit(conn=conn, id=id, title=title, description=description, user_id=user_id)
    return RedirectResponse(f"/events/{id}",status_code=status.HTTP_302_FOUND)
    

# 메모 삭제 ui
@router.get("/memos/{id}/delete")
async def delete_memo_ui(request: Request,
                  id: int,
                  conn: Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    memo = await note_svc.delete_memo_ui(conn,id, user_id)
    return templates.TemplateResponse(
        request=request,
        name="memo_delete.html",
        context={"memo":memo,"user":user}
    )

    
# 메모 삭제 
@router.post("/memos/{id}/delete")
async def delete_memo(request : Request,
               id : int,
               conn : Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    await note_svc.delete_memo(conn=conn, id=id, user_id=user_id)
    return RedirectResponse("/memos",status_code=status.HTTP_302_FOUND)
    


# 일정 삭제 ui
@router.get("/events/{id}/delete")
async def delete_event_ui(request: Request,
                  id: int,
                  conn: Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    event = await note_svc.delete_event_ui(conn,id, user_id)
    return templates.TemplateResponse(
        request=request,
        name="event_delete.html",
        context={"event" :event, "user":user}
    )


# 일정 삭제
@router.post("/events/{id}/delete")
async def delete_event(request : Request,
               id : int,
               conn : Connection = Depends(context_get_conn)):
    user = request.state.session.get("user") if hasattr(request.state, "session") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="로그인이 필요합니다.")
    user_id = user["id"]
    await note_svc.delete_event(conn=conn, id=id, user_id=user_id)
    return RedirectResponse("/events",status_code=status.HTTP_302_FOUND)
    