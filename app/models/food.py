"""Food model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.database import Base

if TYPE_CHECKING:
    from app.models.nutrient import Nutrient


class Food(Base):
    """Food model representing a food item from COFID dataset."""

    __tablename__ = "foods"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    nutrients: Mapped[list["Nutrient"]] = relationship(
        "Nutrient",
        back_populates="food",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # Indexes
    __table_args__ = (
        Index("idx_foods_name", "name"),
        Index("idx_foods_category", "category"),
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<Food(id={self.id}, name='{self.name}')>"

