
from typing import Any
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException

from app.core.config import get_settings
from app.core.security import get_current_user


async def get_tenant_context(
    organization_id: UUID,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """
    Verify the authenticated user's active membership
    in an active organization using their own JWT and RLS.
    """

    user_id = user.get("id")
    access_token = user.get("_access_token")

    if not user_id or not access_token:
        raise HTTPException(
            status_code=401,
            detail="Authenticated user context is incomplete.",
        )

    settings = get_settings()

    url = (
        f"{settings.supabase_url.rstrip('/')}"
        "/rest/v1/organization_memberships"
    )

    params = {
        "select": (
            "id,organization_id,user_id,role,status,"
            "organizations!inner(id,name,slug,status)"
        ),
        "organization_id": f"eq.{organization_id}",
        "user_id": f"eq.{user_id}",
        "status": "eq.active",
        "organizations.status": "eq.active",
    }

    headers = {
        "apikey": settings.supabase_publishable_key,
        "Authorization": f"Bearer {access_token}",
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                url,
                params=params,
                headers=headers,
            )
    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Organization authorization service unavailable.",
        )

    if response.status_code == 401:
        raise HTTPException(
            status_code=401,
            detail="Authentication token is invalid or expired.",
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=503,
            detail="Unable to verify organization access.",
        )

    memberships = response.json()

    if not isinstance(memberships, list) or len(memberships) != 1:
        raise HTTPException(
            status_code=403,
            detail="No active access to this organization.",
        )

    membership = memberships[0]

    if str(membership.get("user_id")) != str(user_id):
        raise HTTPException(
            status_code=403,
            detail="Membership does not belong to the authenticated user.",
        )

    if str(membership.get("organization_id")) != str(organization_id):
        raise HTTPException(
            status_code=403,
            detail="Membership does not belong to the requested organization.",
        )

    organization = membership.get("organizations")

    if not isinstance(organization, dict):
        raise HTTPException(
            status_code=403,
            detail="Organization is unavailable or suspended.",
        )

    if membership.get("status") != "active":
        raise HTTPException(
            status_code=403,
            detail="Organization membership is not active.",
        )

    if organization.get("status") != "active":
        raise HTTPException(
            status_code=403,
            detail="Organization is suspended.",
        )

    return {
        "user_id": user_id,
        "organization_id": str(organization_id),
        "membership_id": membership["id"],
        "role": membership["role"],
        "organization": organization,
    }
