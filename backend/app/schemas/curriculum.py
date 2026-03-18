"""Schemas for curriculum subject catalogs."""

from pydantic import BaseModel


class SubjectCatalogItem(BaseModel):
    code: str
    name: str
    stage: str
    required: bool = True


class SubjectCatalogResponse(BaseModel):
    items: list[SubjectCatalogItem]
    total: int
