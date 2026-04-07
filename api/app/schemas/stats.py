from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str


class SummaryResponse(BaseModel):
    total_reports: int
    unique_apps: int
    unique_os: int
    unique_gpus: int
    first_month: str
    last_month: str


class MonthlyStat(BaseModel):
    month: str
    total_reports: int
    yes_reports: int
    no_reports: int
    missing_reports: int


class AppStat(BaseModel):
    app_id: str
    app_title: str | None = None
    total_reports: int
    yes_reports: int
    no_reports: int
    success_rate: float


class OsStat(BaseModel):
    os: str
    total_reports: int
    yes_reports: int
    no_reports: int
    success_rate: float


class GpuStat(BaseModel):
    gpu: str
    total_reports: int
    yes_reports: int
    no_reports: int
    success_rate: float


class PaginationMeta(BaseModel):
    total: int
    limit: int
    offset: int
    next_offset: int | None = None


class PagedAppStats(BaseModel):
    items: list[AppStat]
    pagination: PaginationMeta


class PagedOsStats(BaseModel):
    items: list[OsStat]
    pagination: PaginationMeta


class PagedGpuStats(BaseModel):
    items: list[GpuStat]
    pagination: PaginationMeta


class PagedMonthlyStats(BaseModel):
    items: list[MonthlyStat]
    pagination: PaginationMeta


class OsCompareResponse(BaseModel):
    left_os: str
    right_os: str
    left: OsStat | None = None
    right: OsStat | None = None
    winner_by_success_rate: str | None = None


class InsightsResponse(BaseModel):
    min_reports: int
    most_used_os: OsStat | None = None
    best_os: OsStat | None = None
    most_used_gpu: GpuStat | None = None
    best_app: AppStat | None = None


class BenchmarkResponse(BaseModel):
    os: OsStat | None = None
    gpu: GpuStat | None = None
    estimated_success_rate: float | None = None
    confidence: str


class RecommendationResponse(BaseModel):
    profile: str
    min_reports: int
    recommended_os: OsStat | None = None
    recommended_gpu: GpuStat | None = None
    rationale: str
