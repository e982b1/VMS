from app.routers.auth import router as auth_router
from app.routers.users import router as users_router
from app.routers.assets import router as assets_router
from app.routers.vulnerabilities import router as vulnerabilities_router
from app.routers.knowledge import router as knowledge_router
from app.routers.statistics import router as statistics_router
from app.routers.dictionaries import router as dictionaries_router
from app.routers.scanners import router as scanners_router
from app.routers.notifications import router as notifications_router
from app.routers.notifications_internal import router as notifications_internal_router

__all__ = [
    "auth_router",
    "users_router",
    "assets_router",
    "vulnerabilities_router",
    "knowledge_router",
    "statistics_router",
    "dictionaries_router",
    "scanners_router",
    "notifications_router",
    "notifications_internal_router",
]
