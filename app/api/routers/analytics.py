from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.api.deps import get_current_user
from app.db.session import get_session
from app.services.analytics_service import safe_identifier
import httpx


router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/me")
async def me(user=Depends(get_current_user)):
    return {"email": user.email_address, "name": user.name, "status": user.status}

@router.get("/mv/{view_name}")
async def query_materialized_view(
    view_name: str,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
    user=Depends(get_current_user),
):
    v = safe_identifier(view_name)
    sql = text(f"SELECT * FROM {v} LIMIT :limit OFFSET :offset")
    res = await session.execute(sql, {"limit": limit, "offset": offset})
    rows = [dict(r._mapping) for r in res.fetchall()]
    return {"rows": rows, "count": len(rows)}

@router.post("/mv/{view_name}/refresh")
async def refresh_materialized_view(
    view_name: str,
    concurrently: bool = False,
    session: AsyncSession = Depends(get_session),
    user=Depends(get_current_user),
):
    v = safe_identifier(view_name)
    sql = text(
        f"REFRESH MATERIALIZED VIEW{' CONCURRENTLY' if concurrently else ''} {v}"
    )
    await session.execute(sql)
    await session.commit()
    return {"ok": True, "view": v, "concurrently": concurrently}

@router.get("/analytics/system-overview")
async def get_system_overview(
    session: AsyncSession = Depends(get_session),
    user=Depends(get_current_user),
):
    """
    Fetches overall oil collection statistics (actual, forecast, variance, etc.)
    from the vw_system_contract_perf view.
    """
    sql = text("SELECT * FROM public.vw_system_contract_perf;")
    result = await session.execute(sql)
    row = result.mappings().first()  # Expecting only one row

    if not row:
        return {"message": "No data found", "data": {}}

    return {
        "message": "System overview stats fetched successfully",
        "data": dict(row)
    }

@router.get("/analytics/region-overview")
async def get_region_overview(
    status: str | None = Query(None, description="Filter by performance status (e.g., 'Over', 'Under')"),
    region: str | None = Query(None, description="Filter by specific region name"),
    session: AsyncSession = Depends(get_session),
    user=Depends(get_current_user),
):
    """
    Fetches region-level oil collection stats (actual, forecast, variance, etc.)
    from the vw_region_contract_perf view.
    Supports optional filters: status and region.
    """

    # Base query
    base_query = "SELECT * FROM public.vw_region_contract_perf"
    filters = []
    params = {}

    # Dynamically build WHERE clause
    if status:
        filters.append("status = :status")
        params["status"] = status
    if region:
        filters.append("region = :region")
        params["region"] = region

    if filters:
        base_query += " WHERE " + " AND ".join(filters)

    sql = text(base_query + ";")
    result = await session.execute(sql, params)
    rows = [dict(r._mapping) for r in result.fetchall()]

    if not rows:
        return {"message": "No matching region data found", "data": []}

    return {
        "message": "Region overview stats fetched successfully",
        "filters": {"status": status, "region": region},
        "count": len(rows),
        "data": rows,
    }

@router.get("/analytics/sustainability/system")
async def get_sustainability_system(
    session: AsyncSession = Depends(get_session),
    user=Depends(get_current_user),
):
    sql = text("SELECT * FROM public.vw_system_sustainability;")
    res = await session.execute(sql)
    row = res.mappings().first()
    return {"message": "System sustainability fetched", "data": dict(row) if row else {}}


@router.get("/analytics/sustainability/regions")
async def get_sustainability_regions(
    region: str | None = Query(None),
    export_sensitivity: str | None = Query(None, pattern="^(Low|Medium|High)$"),
    session: AsyncSession = Depends(get_session),
    user=Depends(get_current_user),
):
    base = "SELECT * FROM public.mv_region_sustainability"
    filters, params = [], {}
    if region:
        filters.append("region = :region")
        params["region"] = region
    if export_sensitivity:
        filters.append("export_sensitivity = :sens")
        params["sens"] = export_sensitivity
    if filters:
        base += " WHERE " + " AND ".join(filters)
    sql = text(base + " ORDER BY region;")
    res = await session.execute(sql, params)
    rows = [dict(r._mapping) for r in res.fetchall()]
    return {"message": "Region sustainability fetched", "count": len(rows), "data": rows}
