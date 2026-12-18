from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List
from database import get_db
from models import Task, User
from schemas import TaskCreate, TaskUpdate, TaskOut
from auth import get_current_user

router = APIRouter(prefix="/tasks", tags=["Tasks CRUD"])

# Background Task Function (Log file mein entry likhne ke liye)
def write_task_log(username: str, task_title: str):
    with open("task_activity.log", "a") as f:
        f.write(f"User '{username}' ne naya task banaya: {task_title}\n")

# CREATE Task + Background Task
@router.post("/", response_model=TaskOut)
async def create_task(
    task_in: TaskCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_task = Task(**task_in.model_dump(), owner_id=current_user.id)
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)

    # Background mein log likhein (user ko intezar nahi karna parega)
    background_tasks.add_task(write_task_log, current_user.username, new_task.title)
    return new_task

# READ All Tasks (Sirf logged-in user ke)
@router.get("/", response_model=List[TaskOut])
async def get_my_tasks(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Task).where(Task.owner_id == current_user.id))
    return result.scalars().all()

# UPDATE Task
@router.put("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: int,
    task_in: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Task).where(Task.id == task_id, Task.owner_id == current_user.id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task nahi mila")

    if task_in.title is not None:
        task.title = task_in.title
    if task_in.completed is not None:
        task.completed = task_in.completed

    await db.commit()
    await db.refresh(task)
    return task

# DELETE Task
@router.delete("/{task_id}")
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Task).where(Task.id == task_id, Task.owner_id == current_user.id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task nahi mila")

    await db.delete(task)
    await db.commit()
    return {"message": "The task deleted."}
