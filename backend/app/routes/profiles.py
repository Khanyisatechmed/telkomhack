from fastapi import APIRouter, HTTPException
from app.models import Profile360
from app.services import store

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("/{b_number}", response_model=Profile360)
async def get_profile(b_number: str):
    """Get 360° customer profile by B-number"""

    profile = store.get_profile(b_number)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    return profile
