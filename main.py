import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from passlib.context import CryptContext

from config import settings
from database import engine, Base, get_db
from models import User
import auth
import tasks

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = round(time.time() - start_time, 4)
    print(f"LOG: {request.method} {request.url.path} - Completed in {process_time}s")
    response.headers["X-Process-Time"] = str(process_time)
    return response

templates = Jinja2Templates(directory="templates")

@app.get("/")
async def home_page(request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User))
    users = result.scalars().all()
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "total_users": len(users),
            "users": users
        }
    )

@app.post("/register-ui")
async def register_from_ui(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: AsyncSession = Depends(get_db)
):
    
    existing = await db.execute(select(User).where(User.username == username))
    if existing.scalar_one_or_none():
        msg = f"❌ '{username}' Already Register!"
        msg_type = "error"
    else:
        new_user = User(username=username, hashed_password=pwd_context.hash(password))
        db.add(new_user)
        await db.commit()
        msg = f"✅ Congratulations! '{username}' Successfully added!"
        msg_type = "success"


    result = await db.execute(select(User))
    users = result.scalars().all()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "total_users": len(users),
            "users": users,
            "message": msg,
            "msg_type": msg_type
        }
    )

app.include_router(auth.router)
app.include_router(tasks.router)
