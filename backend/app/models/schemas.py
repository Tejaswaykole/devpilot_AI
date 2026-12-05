from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=1000)


class ProjectResponse(BaseModel):
    id: str
    owner_id: str
    name: str
    description: str
    created_at: datetime
    updated_at: datetime


class FileCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    parent_id: Optional[str] = None
    is_folder: bool = False
    language: Optional[str] = None
    content: str = ""


class FileRename(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)


class FileSaveContent(BaseModel):
    content: str
    version: int = Field(..., ge=1)


class FileNodeResponse(BaseModel):
    id: str
    project_id: str
    parent_id: Optional[str]
    name: str
    path: str
    is_folder: bool
    language: Optional[str]
    content: str
    version: int
    created_at: datetime
    updated_at: datetime


class FileTreeNode(BaseModel):
    id: str
    project_id: str
    parent_id: Optional[str]
    name: str
    path: str
    is_folder: bool
    language: Optional[str]
    version: int
    updated_at: datetime
    children: list["FileTreeNode"] = Field(default_factory=list)
