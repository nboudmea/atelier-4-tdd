from fastapi import Depends, FastAPI
from pydantic import BaseModel

from file_selector import FileSelector


def get_selector() -> FileSelector:
    return FileSelector()


def create_app() -> FastAPI:
    app = FastAPI()

    class EntriesRequest(BaseModel):
        entries: list[str]

    @app.get("/entries")
    def list_entries(
        directory: str, selector: FileSelector = Depends(get_selector)
    ) -> dict:
        return {"entries": selector.list_entries(directory)}

    @app.post("/select")
    def select_entries(
        payload: EntriesRequest, selector: FileSelector = Depends(get_selector)
    ) -> dict:
        selector.select(payload.entries)
        return {"selection": selector.get_selection()}

    @app.get("/selection")
    def get_selection(selector: FileSelector = Depends(get_selector)) -> dict:
        return {"selection": selector.get_selection()}

    return app


app = create_app()
