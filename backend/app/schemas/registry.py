from pydantic import BaseModel


class RowErrorOut(BaseModel):
    line: int
    error: str


class ImportResultOut(BaseModel):
    dry_run: bool
    total_rows: int
    created: int
    updated: int
    unchanged: int
    deactivated: int
    error_count: int
    errors: list[RowErrorOut]
