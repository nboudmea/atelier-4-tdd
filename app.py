from fastapi import Depends, FastAPI

from file_selector import FileSelector


def get_selector() -> FileSelector:
    return FileSelector()


def create_app() -> FastAPI:
    app = FastAPI()
    return app


app = create_app()
