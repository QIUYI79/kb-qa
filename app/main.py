"""装配层：create_app 组装路由，只做装配不写业务"""
from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="kb-qa", version="0.1.0")

    @app.get("/health", tags=["meta"])
    def health():
        return {"status": "ok"}

    # 路由后面再加
    return app

app = create_app()


