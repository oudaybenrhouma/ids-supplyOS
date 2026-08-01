"""
Generic base repository providing common CRUD operations.
All repositories inherit from this class.
"""
from __future__ import annotations

import uuid
from typing import Any, Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.infrastructure.database.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """
    Generic async repository with standard CRUD operations.
    Subclass for each ORM model.
    """

    model_class: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, id_: uuid.UUID) -> ModelT:
        """Fetch by primary key. Raises NotFoundError if missing."""
        result = await self.session.get(self.model_class, id_)
        if result is None:
            raise NotFoundError(
                f"{self.model_class.__name__} with id={id_} not found"
            )
        return result

    async def get_by_id_or_none(self, id_: uuid.UUID) -> ModelT | None:
        """Fetch by primary key. Returns None if missing."""
        return await self.session.get(self.model_class, id_)

    async def create(self, **kwargs: Any) -> ModelT:
        """Create and persist a new instance."""
        instance = self.model_class(**kwargs)
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def save(self, instance: ModelT) -> ModelT:
        """Persist changes to an existing instance."""
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def delete(self, instance: ModelT) -> None:
        """Hard delete. Use only when appropriate."""
        await self.session.delete(instance)
        await self.session.flush()

    async def count(self) -> int:
        """Count all rows in the table."""
        result = await self.session.execute(
            select(func.count()).select_from(self.model_class)
        )
        return result.scalar_one()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[ModelT]:
        """List all rows with pagination. Avoid on large tables."""
        result = await self.session.execute(
            select(self.model_class).offset(offset).limit(limit)
        )
        return list(result.scalars().all())
