from pydantic import BaseModel, ConfigDict


class OwnerOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str


class LookupsResponse(BaseModel):
    """Options for the workspace filter dropdowns."""

    categories: list[str]
    procurement_owners: list[OwnerOption]
