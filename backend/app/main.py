from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine, Base
from app.routers import (
    auth_router,
    users_router,
    assets_router,
    vulnerabilities_router,
    knowledge_router,
    statistics_router,
    dictionaries_router,
    scanners_router,
    notifications_router,
    notifications_internal_router
)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(assets_router)
app.include_router(vulnerabilities_router)
app.include_router(knowledge_router)
app.include_router(statistics_router)
app.include_router(dictionaries_router)
app.include_router(scanners_router)
app.include_router(notifications_router)
app.include_router(notifications_internal_router)


@app.get("/")
async def root():
    return {"message": "漏洞管理系统 API", "version": settings.APP_VERSION}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
