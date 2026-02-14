from fastapi import Depends, FastAPI
from pydantic import BaseModel

from file_selector import FileError, FileSelector


def get_selector() -> FileSelector:
    return FileSelector()


def create_app() -> FastAPI:
    app = FastAPI()

    class EntriesRequest(BaseModel):
        entries: list[str]

    class CopyRequest(BaseModel):
        destination_dir: str | None = None

    def serialize_failures(failures: list[FileError]) -> list[dict]:
        return [{"path": failure.path, "error": failure.error} for failure in failures]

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

    @app.post("/copy")
    def copy_selection(
        payload: CopyRequest, selector: FileSelector = Depends(get_selector)
    ) -> dict:
        failures = selector.copy_selection(payload.destination_dir)
        return {
            "failures": serialize_failures(failures),
            "selection": selector.get_selection(),
        }

    return app


app = create_app()
