from fastapi import APIRouter

from app.config import settings

router = APIRouter(prefix="/openbb", tags=["openbb"])


@router.get("/status")
async def openbb_status() -> dict:
    """OpenBB integration stub — full widgets deferred to Phase 4+."""
    return {
        "configured": False,
        "provider": "openbb",
        "message": "OpenBB widgets not configured. See docs/terminal/PHASE4_IMPLEMENTATION_PLAN.md",
        "docs_url": "https://docs.openbb.co/",
        "env_hint": "Set OPENBB_API_KEY when integrating ODP backend",
        "enabled_in_env": bool(getattr(settings, "openbb_api_key", "")),
    }
