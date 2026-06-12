from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(..., max_length=50)
    type: str = Field(..., pattern=r'^(software|tool)$')
    sort_order: int = 0


class CategoryUpdate(BaseModel):
    name: str | None = Field(None, max_length=50)
    type: str | None = Field(None, pattern=r'^(software|tool)$')
    sort_order: int | None = None


class CategoryOut(BaseModel):
    id: int
    name: str
    type: str
    sort_order: int

    model_config = {"from_attributes": True}
