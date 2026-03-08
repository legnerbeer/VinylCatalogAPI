from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from contextlib import asynccontextmanager
import database  # Your logic file


# 1. Define the Data Schemas
class RegisterSchema(BaseModel):
    username: str
    password: str
    email: EmailStr


class LoginSchema(BaseModel):
    username: str
    password: str


class VerifySchema(BaseModel):
    username: str
    code: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    print("Database connection established.")
    yield


app = FastAPI(lifespan=lifespan)


# 2. Register Route
@app.post("/register")
async def register(user: RegisterSchema):
    # This now returns a DICT: {"status": "success", "message": "..."}
    result = database.register_user_with_email(user.username, user.password, user.email)

    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result


# 3. Login Route
@app.post("/login")
async def login(user: LoginSchema):
    # This now returns a DICT: {"status": "success", "token": "..."}
    result = database.login_user(user.username, user.password)

    if result["status"] == "error":
        # Check if it's a wrong password or unverified account
        status_code = 401 if "credentials" in result["message"] else 403
        raise HTTPException(status_code=status_code, detail=result["message"])

    return {"access_token": result["token"], "token_type": "bearer"}


# 4. Verify Route
@app.post("/verify")
async def verify(data: VerifySchema):
    result = database.verify_code(data.username, data.code)

    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result