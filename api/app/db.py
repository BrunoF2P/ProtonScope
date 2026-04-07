from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from .core.config import settings
from .services.stats_service import StatsService

engine: Engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)


def get_stats_service() -> StatsService:
	return StatsService(engine)
