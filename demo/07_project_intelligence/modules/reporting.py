from modules.database import DatabaseClient


class ReportGenerator:
    def __init__(self, db: DatabaseClient) -> None:
        self.db = db

    def build_daily_report(self) -> str:
        metrics = self.db.fetch_metrics()
        return f"Users={metrics['active_users']}, Projects={metrics['projects']}"
