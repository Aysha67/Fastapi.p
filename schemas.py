from pydantic import BaseModel, Field

# --- User Schemas ---
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    password: str = Field(..., min_length=6, max_length=50)

class UserOut(BaseModel):
    id: int
    username: str
    # Notice: Password yahan nahi hai, is liye response mein hide rahega!
    class Config:
        from_attributes = True

# --- Token Schemas ---
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

# --- Task Schemas (CRUD + Validation) ---
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=300)

class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=100)
    completed: bool | None = None

class TaskOut(BaseModel):
    id: int
    title: str
    description: str | None
    completed: bool
    owner_id: int
    class Config:
        from_attributes = True
