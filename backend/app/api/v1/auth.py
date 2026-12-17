
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.tenancy.context import get_tenant_context

router = APIRouter()


@router.get("/me", tags=["Authentication"])
async def get_me(
    user: Annotated[dict, Depends(get_current_user)],
):
    return {
        "id": user["id"],
        "email": user.get("email"),
        "authenticated": True,
    }


@router.get("/tenant-context", tags=["Tenant Security"])
async def get_my_tenant_context(
    context: Annotated[dict, Depends(get_tenant_context)],
):
    """
    Return the authenticated user's verified organization context.
    Organization ID is supplied as a query parameter.
    """
    return {
        "authorized": True,
        "tenant": context,
    }
