from fastapi import FastAPI
from routes import note, auth
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware
from utils import exc_handler
from utils.middleware import RedisSessionMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()
app.add_middleware(RedisSessionMiddleware, session_cookie="session_redis_id", max_age=3600)

app.include_router(note.router)
app.include_router(auth.router)

app.add_exception_handler(StarletteHTTPException, exc_handler.custom_http_exception_handler)
app.add_exception_handler(RequestValidationError, exc_handler.validation_exception_handler)

app.add_middleware(CORSMiddleware,
                   allow_origins=["*"],
                   allow_methods=["*"],
                   allow_headers=["*"],
                   allow_credentials=True,
                   max_age=-1
                   )