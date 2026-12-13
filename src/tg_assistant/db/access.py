from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import AccessRequest

PENDING, APPROVED, DENIED = "pending", "approved", "denied"


async def get_request(session: AsyncSession, user_id: int) -> AccessRequest | None:
    return await session.get(AccessRequest, user_id)


async def create_request(
    session: AsyncSession, user_id: int, username: str | None, first_name: str
) -> AccessRequest:
    request = AccessRequest(
        user_id=user_id, username=username, first_name=first_name, status=PENDING
    )
    session.add(request)
    await session.commit()
    return request


async def set_status(session: AsyncSession, user_id: int, status: str) -> AccessRequest | None:
    request = await session.get(AccessRequest, user_id)
    if request is not None:
        request.status = status
        await session.commit()
    return request


async def approved_ids(session: AsyncSession) -> set[int]:
    rows = await session.scalars(
        select(AccessRequest.user_id).where(AccessRequest.status == APPROVED)
    )
    return set(rows)
