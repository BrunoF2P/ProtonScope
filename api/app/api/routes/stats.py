from fastapi import APIRouter, Depends, HTTPException, Query

from ...db import get_stats_service
from ...core.cache import get_or_set_cache
from ...core.config import settings
from ...schemas.stats import (
    AppStat,
    BenchmarkResponse,
    GpuStat,
    InsightsResponse,
    MonthlyStat,
    OsCompareResponse,
    OsStat,
    PagedAppStats,
    PagedGpuStats,
    PagedMonthlyStats,
    PagedOsStats,
    PaginationMeta,
    RecommendationResponse,
    SummaryResponse,
)
from ...services.stats_service import StatsService

router = APIRouter(prefix="/api/v1/stats", tags=["stats"])


def build_pagination(total: int, limit: int, offset: int) -> PaginationMeta:
    next_offset = offset + limit if (offset + limit) < total else None
    return PaginationMeta(total=total, limit=limit, offset=offset, next_offset=next_offset)


@router.get("/summary", response_model=SummaryResponse, summary="Dataset summary")
def stats_summary(service: StatsService = Depends(get_stats_service)) -> SummaryResponse:
    row = get_or_set_cache(
        "stats:summary",
        settings.CACHE_TTL_SECONDS,
        service.get_summary,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Summary not available")
    return SummaryResponse(**row)


@router.get("/monthly", response_model=PagedMonthlyStats, summary="Monthly trend")
def stats_monthly(
    limit: int = Query(default=120, ge=1, le=240),
    offset: int = Query(default=0, ge=0, le=100000),
    from_month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    to_month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    service: StatsService = Depends(get_stats_service),
) -> PagedMonthlyStats:
    if from_month and to_month and from_month > to_month:
        raise HTTPException(status_code=400, detail="from_month must be <= to_month")

    rows = get_or_set_cache(
        f"stats:monthly:{limit}:{offset}:{from_month or '-'}:{to_month or '-'}",
        settings.CACHE_TTL_SECONDS,
        lambda: service.get_monthly_filtered(
            limit=limit,
            offset=offset,
            from_month=from_month,
            to_month=to_month,
        ),
    )
    total = get_or_set_cache(
        f"stats:monthly:count:{from_month or '-'}:{to_month or '-'}",
        settings.CACHE_TTL_SECONDS,
        lambda: service.count_monthly(from_month=from_month, to_month=to_month),
    )
    return PagedMonthlyStats(
        items=[MonthlyStat(**row) for row in rows],
        pagination=build_pagination(total=total, limit=limit, offset=offset),
    )


@router.get("/apps/top", response_model=PagedAppStats, summary="Top apps by report count")
def stats_apps_top(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000),
    sort_by: str = Query(default="total_reports", pattern=r"^(total_reports|success_rate)$"),
    sort_dir: str = Query(default="desc", pattern=r"^(asc|desc)$"),
    service: StatsService = Depends(get_stats_service),
) -> PagedAppStats:
    rows = get_or_set_cache(
        f"stats:apps:top:{limit}:{offset}:{sort_by}:{sort_dir}",
        settings.CACHE_TTL_SECONDS,
        lambda: service.get_top_apps(limit=limit, offset=offset, sort_by=sort_by, sort_dir=sort_dir),
    )
    total = get_or_set_cache(
        "stats:apps:count",
        settings.CACHE_TTL_SECONDS,
        lambda: service.count_apps(),
    )
    return PagedAppStats(
        items=[AppStat(**row) for row in rows],
        pagination=build_pagination(total=total, limit=limit, offset=offset),
    )


@router.get("/apps/best", response_model=PagedAppStats, summary="Best apps by success rate")
def stats_apps_best(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000),
    sort_by: str = Query(default="success_rate", pattern=r"^(success_rate|total_reports)$"),
    sort_dir: str = Query(default="desc", pattern=r"^(asc|desc)$"),
    min_reports: int = Query(default=50, ge=1, le=50000),
    service: StatsService = Depends(get_stats_service),
) -> PagedAppStats:
    rows = get_or_set_cache(
        f"stats:apps:best:{min_reports}:{limit}:{offset}:{sort_by}:{sort_dir}",
        settings.CACHE_TTL_SECONDS,
        lambda: service.get_best_apps(
            min_reports=min_reports,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_dir=sort_dir,
        ),
    )
    total = get_or_set_cache(
        f"stats:apps:count:{min_reports}",
        settings.CACHE_TTL_SECONDS,
        lambda: service.count_apps(min_reports=min_reports),
    )
    return PagedAppStats(
        items=[AppStat(**row) for row in rows],
        pagination=build_pagination(total=total, limit=limit, offset=offset),
    )


@router.get("/os/top", response_model=PagedOsStats, summary="Top operating systems")
def stats_os_top(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000),
    sort_by: str = Query(default="total_reports", pattern=r"^(total_reports|success_rate)$"),
    sort_dir: str = Query(default="desc", pattern=r"^(asc|desc)$"),
    service: StatsService = Depends(get_stats_service),
) -> PagedOsStats:
    rows = get_or_set_cache(
        f"stats:os:top:{limit}:{offset}:{sort_by}:{sort_dir}",
        settings.CACHE_TTL_SECONDS,
        lambda: service.get_top_os(limit=limit, offset=offset, sort_by=sort_by, sort_dir=sort_dir),
    )
    total = get_or_set_cache(
        "stats:os:count",
        settings.CACHE_TTL_SECONDS,
        lambda: service.count_os(),
    )
    return PagedOsStats(
        items=[OsStat(**row) for row in rows],
        pagination=build_pagination(total=total, limit=limit, offset=offset),
    )


@router.get("/os/best", response_model=PagedOsStats, summary="Best operating systems by success rate")
def stats_os_best(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000),
    sort_by: str = Query(default="success_rate", pattern=r"^(success_rate|total_reports)$"),
    sort_dir: str = Query(default="desc", pattern=r"^(asc|desc)$"),
    min_reports: int = Query(default=200, ge=1, le=50000),
    service: StatsService = Depends(get_stats_service),
) -> PagedOsStats:
    rows = get_or_set_cache(
        f"stats:os:best:{min_reports}:{limit}:{offset}:{sort_by}:{sort_dir}",
        settings.CACHE_TTL_SECONDS,
        lambda: service.get_best_os(
            min_reports=min_reports,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_dir=sort_dir,
        ),
    )
    total = get_or_set_cache(
        f"stats:os:count:{min_reports}",
        settings.CACHE_TTL_SECONDS,
        lambda: service.count_os(min_reports=min_reports),
    )
    return PagedOsStats(
        items=[OsStat(**row) for row in rows],
        pagination=build_pagination(total=total, limit=limit, offset=offset),
    )


@router.get("/gpu/top", response_model=PagedGpuStats, summary="Top GPUs")
def stats_gpu_top(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000),
    sort_by: str = Query(default="total_reports", pattern=r"^(total_reports|success_rate)$"),
    sort_dir: str = Query(default="desc", pattern=r"^(asc|desc)$"),
    service: StatsService = Depends(get_stats_service),
) -> PagedGpuStats:
    rows = get_or_set_cache(
        f"stats:gpu:top:{limit}:{offset}:{sort_by}:{sort_dir}",
        settings.CACHE_TTL_SECONDS,
        lambda: service.get_top_gpu(limit=limit, offset=offset, sort_by=sort_by, sort_dir=sort_dir),
    )
    total = get_or_set_cache(
        "stats:gpu:count",
        settings.CACHE_TTL_SECONDS,
        lambda: service.count_gpu(),
    )
    return PagedGpuStats(
        items=[GpuStat(**row) for row in rows],
        pagination=build_pagination(total=total, limit=limit, offset=offset),
    )


@router.get("/os/compare", response_model=OsCompareResponse, summary="Compare two operating systems")
def stats_os_compare(
    left_os: str = Query(..., min_length=2, max_length=200),
    right_os: str = Query(..., min_length=2, max_length=200),
    service: StatsService = Depends(get_stats_service),
) -> OsCompareResponse:
    left = service.get_os_by_name(left_os)
    right = service.get_os_by_name(right_os)

    winner: str | None = None
    if left and right:
        if left["success_rate"] > right["success_rate"]:
            winner = left_os
        elif right["success_rate"] > left["success_rate"]:
            winner = right_os

    return OsCompareResponse(
        left_os=left_os,
        right_os=right_os,
        left=OsStat(**left) if left else None,
        right=OsStat(**right) if right else None,
        winner_by_success_rate=winner,
    )


@router.get("/insights", response_model=InsightsResponse, summary="High-level analytics insights")
def stats_insights(
    min_reports: int = Query(default=200, ge=1, le=50000),
    service: StatsService = Depends(get_stats_service),
) -> InsightsResponse:
    data = get_or_set_cache(
        f"stats:insights:{min_reports}",
        settings.CACHE_TTL_SECONDS,
        lambda: service.get_insights(min_reports=min_reports),
    )

    return InsightsResponse(
        min_reports=min_reports,
        most_used_os=OsStat(**data["most_used_os"]) if data["most_used_os"] else None,
        best_os=OsStat(**data["best_os"]) if data["best_os"] else None,
        most_used_gpu=GpuStat(**data["most_used_gpu"]) if data["most_used_gpu"] else None,
        best_app=AppStat(**data["best_app"]) if data["best_app"] else None,
    )


@router.get("/benchmark", response_model=BenchmarkResponse, summary="Benchmark OS + GPU combination")
def stats_benchmark(
    os_name: str = Query(..., min_length=2, max_length=200),
    gpu_name: str = Query(..., min_length=2, max_length=300),
    service: StatsService = Depends(get_stats_service),
) -> BenchmarkResponse:
    os_row = service.get_os_by_name(os_name)
    gpu_row = service.get_gpu_by_name(gpu_name)

    if not os_row and not gpu_row:
        return BenchmarkResponse(confidence="none")

    estimated: float | None = None
    confidence = "low"
    if os_row and gpu_row:
        estimated = round(((float(os_row["success_rate"]) * 0.55) + (float(gpu_row["success_rate"]) * 0.45)), 2)
        confidence = "medium"
        if int(os_row["total_reports"]) >= 2000 and int(gpu_row["total_reports"]) >= 2000:
            confidence = "high"
    elif os_row:
        estimated = round(float(os_row["success_rate"]), 2)
    elif gpu_row:
        estimated = round(float(gpu_row["success_rate"]), 2)

    return BenchmarkResponse(
        os=OsStat(**os_row) if os_row else None,
        gpu=GpuStat(**gpu_row) if gpu_row else None,
        estimated_success_rate=estimated,
        confidence=confidence,
    )


@router.get("/recommendation", response_model=RecommendationResponse, summary="Recommend OS and GPU by profile")
def stats_recommendation(
    profile: str = Query(default="balanced", pattern=r"^(stability|balanced|adoption)$"),
    min_reports: int = Query(default=200, ge=1, le=50000),
    service: StatsService = Depends(get_stats_service),
) -> RecommendationResponse:
    if profile == "stability":
        os_rows = service.get_best_os(min_reports=min_reports, limit=1)
        gpu_rows = service.get_best_gpu(min_reports=min_reports, limit=1)
        rationale = "Prioriza maior taxa de sucesso com base minima de reports."
    elif profile == "adoption":
        os_rows = service.get_top_os(limit=1)
        gpu_rows = service.get_top_gpu(limit=1)
        rationale = "Prioriza ecossistema mais usado para melhor previsibilidade."
    else:
        os_best = service.get_best_os(min_reports=min_reports, limit=1)
        os_top = service.get_top_os(limit=1)
        gpu_best = service.get_best_gpu(min_reports=min_reports, limit=1)
        gpu_top = service.get_top_gpu(limit=1)
        os_rows = os_best if os_best else os_top
        gpu_rows = gpu_best if gpu_best else gpu_top
        rationale = "Equilibra taxa de sucesso e volume de uso."

    return RecommendationResponse(
        profile=profile,
        min_reports=min_reports,
        recommended_os=OsStat(**os_rows[0]) if os_rows else None,
        recommended_gpu=GpuStat(**gpu_rows[0]) if gpu_rows else None,
        rationale=rationale,
    )
