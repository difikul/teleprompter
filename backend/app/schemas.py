from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


MIN_PASSWORD_LEN = 10
MAX_TITLE_LEN = 200
MAX_CONTENT_LEN = 500_000  # ~500 KB text
MAX_FOLDER_NAME_LEN = 120


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=MIN_PASSWORD_LEN, max_length=200)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class ChangePasswordIn(BaseModel):
    old_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=MIN_PASSWORD_LEN, max_length=200)


class DeleteAccountIn(BaseModel):
    password: str = Field(min_length=1, max_length=200)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: datetime


class ScriptCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=MAX_TITLE_LEN)
    content: str = Field(default="", max_length=MAX_CONTENT_LEN)
    folder_id: int | None = None


class ScriptUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=MAX_TITLE_LEN)
    content: str | None = Field(default=None, max_length=MAX_CONTENT_LEN)
    folder_id: int | None = Field(default=None)
    clear_folder: bool = False


class ScriptSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    folder_id: int | None
    updated_at: datetime
    word_count: int


class ScriptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    folder_id: int | None
    created_at: datetime
    updated_at: datetime


class FolderCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=MAX_FOLDER_NAME_LEN)


class FolderUpdateIn(BaseModel):
    name: str = Field(min_length=1, max_length=MAX_FOLDER_NAME_LEN)


class FolderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


class ConfigOut(BaseModel):
    speed: float | None = None
    fontSize: float | None = None
    focusPercent: float | None = None
    mode: str | None = None
    sttLang: str | None = None
    isMirrored: bool | None = None
    selectedAudioDeviceId: str | None = None
    last_script_id: int | None = None


class ConfigIn(BaseModel):
    model_config = ConfigDict(extra="allow")

    speed: float | None = Field(default=None, ge=0.1, le=20)
    fontSize: float | None = Field(default=None, ge=0.5, le=12)
    focusPercent: float | None = Field(default=None, ge=0.05, le=0.95)
    mode: str | None = Field(default=None, max_length=30)
    sttLang: str | None = Field(default=None, max_length=20)
    isMirrored: bool | None = None
    selectedAudioDeviceId: str | None = Field(default=None, max_length=200)
    last_script_id: int | None = None

    def to_storage(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)
