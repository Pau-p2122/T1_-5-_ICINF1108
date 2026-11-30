import os

from dotenv import load_dotenv
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.presentation.handlers.error_handlers import register_exception_handlers
from app.presentation.routers.auth_router import router as auth_router
from app.presentation.routers.card_router import router as card_router
from app.presentation.routers.inventory_router import router as inventory_router
from app.presentation.routers.session_router import router as session_router
from app.presentation.routers.trade_router import router as trade_router

load_dotenv()

# Lista de orígenes permitidos, separados por coma, en el .env
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:3000,http://localhost:5173"
    ).split(",")
    if origin.strip()
]


def _safe_validation_errors(errors) -> list[dict]:
    """Deja solo dónde falló y por qué. Quita 'input' y 'ctx', que pueden
    contener lo que el cliente envió (por ejemplo, una contraseña)."""
    return [
        {
            "loc": list(error.get("loc", [])),
            "msg": error.get("msg", ""),
            "type": error.get("type", ""),
        }
        for error in errors
    ]


def create_app() -> FastAPI:
    app = FastAPI(
        title="TCG Marketplace API",
        description="API REST para la gestión de inventario y mercado de cartas coleccionables",
        version="1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
        expose_headers=["X-CSRF-Token"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Los datos enviados no cumplen con el esquema o validaciones requeridas",
                    "details": _safe_validation_errors(exc.errors()),
                }
            },
        )

    register_exception_handlers(app)

    @app.get("/health", tags=["Health"])
    def health_check():
        return {"status": "ok"}

    app.include_router(auth_router, prefix="/api/v1/auth", tags=["Auth & Users"])
    app.include_router(session_router, prefix="/api/v1/auth", tags=["Auth & Users"])
    app.include_router(card_router, prefix="/api/v1/cards", tags=["Cards Catalog"])
    app.include_router(
        inventory_router, prefix="/api/v1/inventory", tags=["User Inventory"]
    )
    app.include_router(trade_router, prefix="/api/v1/trades", tags=["Trades & Market"])

    return app


app = create_app()
