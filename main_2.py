from fastapi import FastAPI, Request, status, Form, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.exceptions import HTTPException
from sqlalchemy import Connection, text
from sqlalchemy.exc import SQLAlchemyError
from db.database import context_get_conn, direct_get_conn
from schemas import note_schema, event_schema
app = FastAPI()
templates = Jinja2Templates(directory="templates")

# CARD 안에 최근 메모, 일정 넣기
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    conn = None
    try:
        conn = direct_get_conn()
        memos = conn.execute(text(
            "SELECT id, title, content, created_at FROM notes \
            ORDER BY created_at DESC LIMIT 3" 
            )).fetchall()
        
        events = conn.execute(text(
            "SELECT id, title, description, start_at FROM events \
            ORDER BY start_at DESC LIMIT 3"
            )).fetchall()
        return templates.TemplateResponse(
            request=request,
            name = "index.html",
            context={
                "memos":memos,
                "events":events
            }
        )
    finally:
        if conn:
            conn.close()
            
# 홈 화면
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request}
    )
# 새 메모 ui
@app.get("/memos/new", response_class=HTMLResponse)
def new_memo_ui(request: Request):
    return templates.TemplateResponse(
        "memo_form.html",
        {"request": request}
    )
# 새 메모 작성
@app.post("/memos/new")
def new_memo(request: Request,
             title : str =Form(min_length=2, max_length=200),
             content : str =Form(min_length=2, max_length=4000),
             conn: Connection = Depends(context_get_conn)):
    try:
        query = """
        INSERT INTO notes(title, content, created_at, updated_at)
        VALUES (:title, :content, NOW(), NULL)
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(title=title, content=content)
        conn.execute(bind_stmt)
        conn.commit()

        return RedirectResponse("/memos", status_code=status.HTTP_303_SEE_OTHER)

    except SQLAlchemyError as e:
        print(e)
        conn.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")
    
# 새 이벤트 ui   
@app.get("/events/new", response_class=HTMLResponse)
def new_event_ui(request: Request):
    return templates.TemplateResponse(
        "event_form.html",
        {"request": request}
    )

# 새 이벤트 작성
@app.post("/events/new")
def new_event(request:Request,
              title : str =Form(min_length=2, max_length=200),
              description : str =Form(min_length=2, max_length=4000),
              start_at: str = Form(...),
              end_at : str = Form(...),
              conn : Connection = Depends(context_get_conn)):
    try:
        # "2025-08-13T15:00" → "2025-08-13 15:00:00"
        start_sql = start_at.replace("T", ":00 ")
        start_sql = start_at.replace("T", " ") + ":00"
        end_sql = end_at.replace("T", " ") + ":00"

        query = """
        INSERT INTO events(title, description, start_at, end_at)
        VALUES (:title, :description, :start_at, :end_at)
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(title=title, description=description,
                                    start_at=start_sql, end_at=end_sql)
        conn.execute(bind_stmt)
        conn.commit()

        return RedirectResponse("/events", status_code=status.HTTP_302_FOUND)
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")
    
@app.get("/memos")
def memos_index(request: Request):
    conn = None
    try:
        conn = direct_get_conn()
        query = f"""
        SELECT id, title, content, created_at, updated_at FROM notes 
        """
        result = conn.execute(text(query))
        memo_list = [
            note_schema.NoteData(
                id=row.id,
                title=row.title,
                content=row.content,
                created_at=row.created_at,
                updated_at=row.updated_at
            )
            for row in result
        ]
        result.close()

        return templates.TemplateResponse(
            request=request,
            name="memos.html",
            context={"memos":memo_list}
        )
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")
    except Exception as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="알 수 없는 이유로 서비스 오류가 발생하였습니다.")
    finally:
        if conn:
            conn.close()

@app.get("/events", response_class=HTMLResponse)
def events_index(request: Request):
    conn = None
    try:
        conn = direct_get_conn()
        query = f"""
        SELECT id, title, description, start_at, end_at FROM events 
        """
        result = conn.execute(text(query))
        event_list = [
            event_schema.EventData(
                id=row.id,
                title=row.title,
                description=row.description,
                start_at=row.start_at,
                end_at=row.end_at
            )
            for row in result
        ]
        result.close()

        return templates.TemplateResponse(
            request=request,
            name="events.html",
            context={"events":event_list}
        )
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")
    except Exception as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="알 수 없는 이유로 서비스 오류가 발생하였습니다.")
    finally:
        if conn:
            conn.close()

@app.get("/memos/{id}")
def memos_index_detail(request:Request,
                       id : int,
                       conn: Connection = Depends(context_get_conn)):
    try:
        query=f"""
        SELECT id, title, content, created_at, updated_at FROM notes
        WHERE id = :id
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id)
        result = conn.execute(bind_stmt)

        if result.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        row = result.fetchone()
        memo_obj = note_schema.NoteData(
                id=row.id,
                title=row.title,
                content=row.content,
                created_at=row.created_at,
                updated_at=row.updated_at)
        result.close()

        return templates.TemplateResponse(
            request=request,
            name = "memo_detail.html",
            context={"memo" : memo_obj}
        )
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")
    except Exception as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="알 수 없는 이유로 서비스 오류가 발생하였습니다.")



@app.get("/events/{id}")
def events_index_detail(request:Request,
                       id : int,
                       conn: Connection = Depends(context_get_conn)):
    try:
        query=f"""
        SELECT id, title, description, start_at, end_at FROM events 
        WHERE id = :id
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id)
        result = conn.execute(bind_stmt)

        if result.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        row = result.fetchone()
        event_obj = event_schema.EventData(
                id=row.id,
                title=row.title,
                description=row.description,
                start_at=row.start_at,
                end_at=row.end_at
            )
        result.close()

        return templates.TemplateResponse(
            request=request,
            name = "event_detail.html",
            context={"event" : event_obj}
        )
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")
    except Exception as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="알 수 없는 이유로 서비스 오류가 발생하였습니다.")

# 메모 수정 ui
@app.get("/memos/{id}/edit")
def memos_edit_ui(request: Request,
                  id: int,
                  conn: Connection = Depends(context_get_conn)):
    try:
        query = f"""
        SELECT id, title, content FROM notes
            WHERE id = :id     
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id)
        result = conn.execute(bind_stmt)

        if result.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        row = result.fetchone()

        memo = {"id":row.id,
                "title":row.title,
                "content":row.content
                }
        
        return templates.TemplateResponse(
            request=request,
            name="memo_edit.html",
            context={"memo": memo}
        )
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")
# 메모 수정
@app.post("/memos/{id}/edit")
def memos_edit(request : Request,
               id : int,
               title : str = Form(min_length=2,max_length=200),
               content : str = Form(min_length=2, max_length=4000),
               conn : Connection = Depends(context_get_conn)):
    try:
        query=f"""
        UPDATE notes
        SET title = :title, content = :content
        WHERE id = :id
        """
        bind_stmt = text(query).bindparams(id=id, title=title,content=content)
        
        result = conn.execute(bind_stmt)
        if result.rowcount == 0 :
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        conn.commit()
        return RedirectResponse(f"/memos/{id}",status_code=status.HTTP_302_FOUND)
    
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")

# 일정 수정 ui
@app.get("/events/{id}/edit")
def events_edit_ui(request: Request,
                  id: int,
                  conn: Connection = Depends(context_get_conn)):
    try:
        query = f"""
        SELECT id, title, description FROM events 
            WHERE id = :id    
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id)
        result = conn.execute(bind_stmt)
        if result.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        row = result.fetchone()
        event = {
                "id":row.id,
                "title":row.title,
                "description":row.description
                }
        return templates.TemplateResponse(
            request=request,
            name="event_edit.html",
            context={"event":event}
        )
    except SQLAlchemyError as e:
        print(e)
        conn.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")
# 일정 수정
@app.post("/events/{id}/edit")
def events_edit(request : Request,
               id : int,
               title : str = Form(min_length=2,max_length=200),
               description : str  = Form(min_length=2, max_length=4000),
               conn : Connection = Depends(context_get_conn)):
    try:
        query=f"""
        UPDATE events
        SET title = :title, description = :description
        WHERE id = :id
        """
        bind_stmt = text(query).bindparams(id=id, title=title,description=description)
        
        result = conn.execute(bind_stmt)
        if result.rowcount == 0 :
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        conn.commit()
        return RedirectResponse(f"/events/{id}",status_code=status.HTTP_302_FOUND)
    
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")

# 메모 삭제 ui
@app.get("/memos/{id}/delete")
def delete_memo_ui(request: Request,
                  id: int,
                  conn: Connection = Depends(context_get_conn)):
    try:
        query = f"""
        SELECT id, title, content FROM notes
        WHERE id = :id     
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id)
        result = conn.execute(bind_stmt)

        if result.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        row = result.fetchone()
        memo = {
                "id":row.id,
                "title":row.title,
                "content":row.content
                }
        return templates.TemplateResponse(
            request=request,
            name="memo_delete.html",
            context={"memo":memo}
        )
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")
    
# 메모 삭제 
@app.post("/memos/{id}/delete")
def delete_memo(request : Request,
               id : int,
               conn : Connection = Depends(context_get_conn)):
    try:
        query=f"""
        DELETE FROM notes
        where id = :id
        """
        bind_stmt = text(query).bindparams(id=id)
        
        result = conn.execute(bind_stmt)
        if result.rowcount == 0 :
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        conn.commit()
        return RedirectResponse("/memos",status_code=status.HTTP_302_FOUND)
    
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")

# 일정 삭제 ui
@app.get("/events/{id}/delete")
def delete_event_ui(request: Request,
                  id: int,
                  conn: Connection = Depends(context_get_conn)):
    try:
        query = f"""
        SELECT id, title, description FROM events
        WHERE id = :id     
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id)
        result = conn.execute(bind_stmt)

        if result.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        row = result.fetchone()
        event = {
                "id":row.id,
                "title":row.title,
                "description":row.description
                }

        return templates.TemplateResponse(
            request=request,
            name="event_delete.html",
            context={"event" :event}
        )
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")

# 일정 삭제
@app.post("/events/{id}/delete")
def delete_event(request : Request,
               id : int,
               conn : Connection = Depends(context_get_conn)):
    try:
        query=f"""
        DELETE FROM events
        where id = :id
        """
        bind_stmt = text(query).bindparams(id=id)
        
        result = conn.execute(bind_stmt)
        if result.rowcount == 0 :
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        conn.commit()
        return RedirectResponse("/events",status_code=status.HTTP_302_FOUND)
    
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")