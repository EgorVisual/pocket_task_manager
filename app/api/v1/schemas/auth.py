from pydantic import Field, EmailStr, BaseModel


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserRead(BaseModel):
    id: int
    email: EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TelegramBindCodeRead(BaseModel):
    code: str
    expires_in_seconds: int
