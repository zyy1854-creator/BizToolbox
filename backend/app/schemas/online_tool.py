from pydantic import BaseModel


class OnlineToolOut(BaseModel):
    id: int
    name: str
    description: str | None
    category: str
    type: str
    component_path: str | None
    processor: str | None
    icon: str | None
    sort_order: int
    is_active: bool

    model_config = {"from_attributes": True}


class ToolListOut(BaseModel):
    category: str
    tools: list[OnlineToolOut]
