from fastapi import status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.exceptions import HTTPException
from sqlalchemy import Connection, text
from sqlalchemy.exc import SQLAlchemyError
from schemas import note_schema, event_schema
from typing import List


# CARD 안에 최근 메모, 일정 넣기
async def home(conn: Connection, user_id: int) -> List:
    result = await conn.execute(
        text("SELECT id, title, content, created_at FROM notes WHERE user_id = :user_id ORDER BY created_at DESC LIMIT 3"),
        {"user_id": user_id}
    )
    memos = result.fetchall()
    
    result = await conn.execute(
        text("SELECT id, title, description, start_at FROM events WHERE user_id = :user_id ORDER BY start_at DESC LIMIT 3"),
        {"user_id": user_id}
    )
    
    events = result.fetchall()
    return memos, events

            
# 새 메모 작성
async def new_memo(conn : Connection,
             title: str,
             content : str,
             user_id: int):
    try:
        query = """
        INSERT INTO notes(title, content, user_id, created_at, updated_at)
        VALUES (:title, :content, :user_id, NOW(), NULL)
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(title=title, content=content, user_id=user_id)
        await conn.execute(bind_stmt)
        await conn.commit()

    except SQLAlchemyError as e:
        print(e)
        await conn.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")


# 새 이벤트 작성
async def new_event(conn: Connection,
              title: str,
              description: str,
              start_at: str,
              end_at: str,
              user_id: int):
    try:
        # "2025-08-13T15:00" → "2025-08-13 15:00:00"
        start_sql = start_at.replace("T", " ") + ":00"
        end_sql = end_at.replace("T", " ") + ":00"

        query = """
        INSERT INTO events(title, description, start_at, end_at, user_id)
        VALUES (:title, :description, :start_at, :end_at, :user_id)
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(title=title, description=description,
                                    start_at=start_sql, end_at=end_sql, user_id=user_id)
        await conn.execute(bind_stmt)
        await conn.commit()

    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")
    

async def memos_index(conn: Connection, user_id:int) -> List:
    try:
        query = f"""
        SELECT id, title, content, created_at, updated_at FROM notes
        WHERE user_id = :user_id
        """
        result = await conn.execute(text(query), {"user_id": user_id})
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
        return memo_list
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")
    except Exception as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="알 수 없는 이유로 서비스 오류가 발생하였습니다.")

async def events_index(conn: Connection, user_id: int) -> List:
    try:
        query = f"""
        SELECT id, title, description, start_at, end_at FROM events 
        WHERE user_id = :user_id
        """
        result = await conn.execute(text(query), {"user_id": user_id})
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
        return event_list

    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")
    except Exception as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="알 수 없는 이유로 서비스 오류가 발생하였습니다.")


async def memos_index_detail(conn: Connection,
                       id: int, user_id: int):
    try:
        query=f"""
        SELECT id, title, content, created_at, updated_at FROM notes
        WHERE id = :id AND user_id = :user_id
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id, user_id=user_id)
        result = await conn.execute(bind_stmt)
        row = result.fetchone()

        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        memo_obj = note_schema.NoteData(
                id=row.id,
                title=row.title,
                content=row.content,
                created_at=row.created_at,
                updated_at=row.updated_at)
        result.close()
        return memo_obj

    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")
    except Exception as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="알 수 없는 이유로 서비스 오류가 발생하였습니다.")



async def events_index_detail(conn: Connection,
                        id: int, user_id: int):
    try:
        query=f"""
        SELECT id, title, description, start_at, end_at FROM events 
        WHERE id = :id AND user_id= :user_id
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id, user_id=user_id)
        result = await conn.execute(bind_stmt)
        row = result.fetchone()

        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        
        event_obj = event_schema.EventData(
                id=row.id,
                title=row.title,
                description=row.description,
                start_at=row.start_at,
                end_at=row.end_at
            )
        result.close()
        return event_obj
    
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")
    except Exception as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="알 수 없는 이유로 서비스 오류가 발생하였습니다.")

# 메모 수정 ui
async def memos_edit_ui(conn: Connection,
                  id: int, user_id: int):
    try:
        query = f"""
        SELECT id, title, content FROM notes
            WHERE id = :id AND user_id = :user_id
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id, user_id=user_id)
        result = await conn.execute(bind_stmt)
        row = result.fetchone()

        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        

        memo = {"id":row.id,
                "title":row.title,
                "content":row.content
                }
        result.close()
        return memo
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")
# 메모 수정
async def memos_edit(conn: Connection,
               id: int,
               title: str,
               content: str,
               user_id : int):
    try:
        query=f"""
        UPDATE notes
        SET title = :title, content = :content
        WHERE id = :id AND user_id = :user_id
        """
        bind_stmt = text(query).bindparams(id=id, title=title,content=content, user_id=user_id)
        
        result = await conn.execute(bind_stmt)
        if result.rowcount == 0 :
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        result.close()
        await conn.commit()
    
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")

# 일정 수정 ui
async def events_edit_ui(conn: Connection,
                   id: int, user_id: int):
    try:
        query = f"""
        SELECT id, title, description FROM events 
            WHERE id = :id AND user_id = :user_id   
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id, user_id=user_id)
        result = await conn.execute(bind_stmt)
        if result.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        row = result.fetchone()
        event = {
                "id":row.id,
                "title":row.title,
                "description":row.description
                }
        result.close()
        return event
    except SQLAlchemyError as e:
        print(e)
        await conn.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")
# 일정 수정
async def events_edit(conn: Connection,
                id: int,
                title: str,
                description: str,
                user_id: int):
    try:
        query=f"""
        UPDATE events
        SET title = :title, description = :description
        WHERE id = :id AND user_id = :user_id
        """
        bind_stmt = text(query).bindparams(id=id, title=title,description=description, user_id=user_id)
        
        result = await conn.execute(bind_stmt)
        if result.rowcount == 0 :
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        result.close()
        await conn.commit()
    
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")

# 메모 삭제 ui
async def delete_memo_ui(conn: Connection,
                   id: int, user_id : int):
    try:
        query = f"""
        SELECT id, title, content FROM notes
        WHERE id = :id AND user_id = :user_id   
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id,user_id=user_id)
        result = await conn.execute(bind_stmt)
        row = result.fetchone()

        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        memo = {
                "id":row.id,
                "title":row.title,
                "content":row.content
                }
        result.close()
        return memo
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")
    
# 메모 삭제 
async def delete_memo(conn: Connection,
                id: int, user_id: int):
    try:
        query=f"""
        DELETE FROM notes
        where id = :id AND user_id = :user_id
        """
        bind_stmt = text(query).bindparams(id=id, user_id=user_id)
        
        result = await conn.execute(bind_stmt)
        if result.rowcount == 0 :
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        result.close()
        await conn.commit()
    
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")

# 일정 삭제 ui
async def delete_event_ui(conn: Connection,
                    id: int, user_id : int):
    try:
        query = f"""
        SELECT id, title, description FROM events
        WHERE id = :id AND user_id = :user_id
        """
        stmt = text(query)
        bind_stmt = stmt.bindparams(id=id, user_id=user_id)
        result = await conn.execute(bind_stmt)

        if result.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        
        row = result.fetchone()
        event = {
                "id":row.id,
                "title":row.title,
                "description":row.description
                }
        result.close()
        return event
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="요청데이터가 제대로 전달되지 않았습니다.")

# 일정 삭제
async def delete_event(conn: Connection,
                 id: int, user_id : int):
    try:
        query=f"""
        DELETE FROM events
        where id = :id AND user_id = :user_id
        """
        bind_stmt = text(query).bindparams(id=id, user_id=user_id)
        
        result = await conn.execute(bind_stmt)
        if result.rowcount == 0 :
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"해당 id {id}는(은) 존재하지 않습니다.")
        result.close()
        await conn.commit()
    
    except SQLAlchemyError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="요청하신 서비스가 잠시 내부적으로 문제가 발생하였습니다.")