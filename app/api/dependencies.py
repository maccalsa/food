"""Shared API dependencies."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_db

# Database session dependency
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]

