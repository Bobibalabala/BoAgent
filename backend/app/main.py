"""FastAPI 进程入口。"""

from fastapi import FastAPI


def create_app() -> FastAPI:
    """Assemble middleware, exception handlers, and routers."""
    return FastAPI(title='BoAgent')


app = create_app()
