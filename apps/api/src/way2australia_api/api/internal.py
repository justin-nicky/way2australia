"""GET /internal/limits (Spec 018 R8): today's count for the operator on the
server. Registered only while limits are on; hidden from the public proxy."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from way2australia_api.limits import PROXY_ADDRESS, RateLimiter, peer_address

router = APIRouter(include_in_schema=False)


@router.get("/internal/limits")
def get_limits(request: Request) -> JSONResponse:
    limiter: RateLimiter | None = getattr(request.app.state, "limiter", None)
    if limiter is None or peer_address(request) == PROXY_ADDRESS:
        raise HTTPException(status_code=404)
    day, count = limiter.today()
    return JSONResponse(
        {
            "enabled": True,
            "day": day,
            "count": count,
            "daily_cap": limiter.config.daily_cap,
            "per_visitor_per_minute": limiter.config.per_visitor_per_minute,
        }
    )
