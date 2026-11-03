import re
import uuid
from math import ceil
from pathlib import Path

from fastapi import Depends, FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import func, select, text, update
from sqlalchemy.orm import Session
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.auth import current_user, hash_token, require_roles
from app.config import settings
from app.database import get_db
from app.errors import APIError
from app.models import DeveloperConfig, Project, PropertyOffering, User, UserSession, utc_now
from app.inbox import router as inbox_router
from app.simulator import router as simulator_router
from app.documents import router as documents_router
from app.connectors import router as connectors_router
from app.sales import router as sales_router
from app.oauth import router as oauth_router


REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,80}$")

app = FastAPI(title="Breakpoint Property Desk API", version="1.0.0")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)
app.include_router(inbox_router)
app.include_router(simulator_router)
app.include_router(documents_router)
app.include_router(connectors_router)
app.include_router(sales_router)
app.include_router(oauth_router)


def request_id(request: Request) -> str:
    return request.state.request_id


def user_view(user: User) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "displayName": user.display_name,
        "status": user.status,
        "tenantSlug": user.developer.slug,
        "roles": sorted(role.name for role in user.roles),
        "createdAt": user.created_at.isoformat(),
    }


class DevelopmentLogin(BaseModel):
    token: str = Field(min_length=8, max_length=512)


@app.middleware("http")
async def secure_request_context(request: Request, call_next):
    if request.url.path in {"/", "/index.html"} and not request.cookies.get(
        "breakpoint_session"
    ):
        return RedirectResponse("/login.html", status_code=307)
    supplied = request.headers.get("X-Request-ID", "")
    request.state.request_id = supplied if REQUEST_ID_PATTERN.fullmatch(supplied) else str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(APIError)
async def api_error_handler(request: Request, exc: APIError):
    body = {
        "error": {
            "code": exc.code,
            "message": exc.message,
            "requestId": request_id(request),
        }
    }
    if exc.details is not None:
        body["error"]["details"] = exc.details
    headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
    return JSONResponse(body, status_code=exc.status_code, headers=headers)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    details = [
        {"location": list(error["loc"]), "message": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        {
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Request validation failed",
                "requestId": request_id(request),
                "details": details,
            }
        },
        status_code=422,
    )


@app.get("/api/v1/health", include_in_schema=False)
def liveness(request: Request):
    return {"data": {"status": "ok"}, "requestId": request_id(request)}


@app.get("/api/v1/health/readiness")
def readiness(
    request: Request,
    _: User = Depends(require_roles("DEVELOPER_ADMIN")),
    db: Session = Depends(get_db),
):
    db.execute(text("SELECT 1"))
    return {
        "data": {"status": "ready", "database": "ok"},
        "requestId": request_id(request),
    }


@app.get("/api/v1/me")
def me(request: Request, user: User = Depends(current_user)):
    return {"data": user_view(user), "requestId": request_id(request)}


@app.post("/api/v1/auth/development-login", include_in_schema=False)
def development_login(
    payload: DevelopmentLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    if settings.environment not in {"local", "test"}:
        raise APIError(404, "NOT_FOUND", "Resource was not found")
    user = db.scalar(
        select(User).join(DeveloperConfig).where(
            User.token_hash == hash_token(payload.token),
            User.status == "ACTIVE",
            DeveloperConfig.slug == settings.tenant_slug,
        )
    )
    if user is None:
        raise APIError(401, "INVALID_CREDENTIALS", "Credentials are invalid")
    response.set_cookie(
        "breakpoint_session",
        payload.token,
        httponly=True,
        secure=not settings.local_insecure_cookie,
        samesite="strict",
        max_age=8 * 60 * 60,
        path="/",
    )
    return {"data": user_view(user), "requestId": request_id(request)}


@app.post("/api/v1/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    cookie_token = request.cookies.get("breakpoint_session")
    if cookie_token:
        db.execute(
            update(UserSession)
            .where(UserSession.token_hash == hash_token(cookie_token), UserSession.revoked_at.is_(None))
            .values(revoked_at=utc_now())
        )
        db.commit()
    response.delete_cookie(
        "breakpoint_session", path="/", httponly=True, samesite="strict"
    )


@app.get("/api/v1/team")
def list_team(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    user: User = Depends(require_roles("DEVELOPER_ADMIN")),
    db: Session = Depends(get_db),
):
    tenant_filter = User.developer_id == user.developer_id
    total = db.scalar(select(func.count()).select_from(User).where(tenant_filter)) or 0
    members = db.scalars(
        select(User)
        .where(tenant_filter)
        .order_by(User.created_at, User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).unique().all()
    return {
        "data": [user_view(member) for member in members],
        "pagination": {
            "page": page,
            "pageSize": page_size,
            "totalItems": total,
            "totalPages": ceil(total / page_size) if total else 0,
        },
        "requestId": request_id(request),
    }


@app.get("/api/v1/projects")
def list_projects(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    projects = db.scalars(
        select(Project)
        .where(Project.developer_id == user.developer_id)
        .order_by(Project.created_at, Project.id)
    ).all()
    data = []
    for project in projects:
        offerings = db.scalars(
            select(PropertyOffering)
            .where(PropertyOffering.project_id == project.id)
            .order_by(PropertyOffering.price_min_inr)
        ).all()
        data.append(
            {
                "id": str(project.id),
                "name": project.name,
                "location": project.location,
                "publishStatus": project.publish_status,
                "effectiveAt": project.effective_at.isoformat(),
                "offerings": [
                    {
                        "id": str(offering.id),
                        "configuration": offering.configuration,
                        "carpetAreaSqft": offering.carpet_area_sqft,
                        "priceMinInr": offering.price_min_inr,
                        "possession": offering.possession,
                        "isDisplayed": offering.is_displayed,
                        "sourceLabel": offering.source_label,
                    }
                    for offering in offerings
                ],
            }
        )
    return {"data": data, "requestId": request_id(request)}


frontend_directory = Path(__file__).resolve().parent.parent / "dist"
app.mount("/", StaticFiles(directory=frontend_directory, html=True), name="frontend")

