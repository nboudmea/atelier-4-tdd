from fastapi import Depends, FastAPI
from pydantic import BaseModel

from file_selector import FileError, FileSelector


def get_selector() -> FileSelector:
    return FileSelector()


def selection_payload(selector: FileSelector) -> dict:
    return {"selection": selector.get_selection()}


def serialize_failures(failures: list[FileError]) -> list[dict]:
    return [{"path": failure.path, "error": failure.error} for failure in failures]


def create_app() -> FastAPI:
    app = FastAPI()

    class EntriesRequest(BaseModel):
        entries: list[str]

    class CopyRequest(BaseModel):
        destination_dir: str | None = None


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
        return selection_payload(selector)

    @app.get("/selection")
    def get_selection(selector: FileSelector = Depends(get_selector)) -> dict:
        return selection_payload(selector)

    @app.post("/copy")
    def copy_selection(
        payload: CopyRequest, selector: FileSelector = Depends(get_selector)
    ) -> dict:
        failures = selector.copy_selection(payload.destination_dir)
        return {
            "failures": serialize_failures(failures),
            "selection": selection_payload(selector)["selection"],
        }

    return app


app = create_app()
