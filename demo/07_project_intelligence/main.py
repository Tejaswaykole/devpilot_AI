from modules.authentication import AuthService
from modules.database import DatabaseClient
from modules.notifications import NotificationService
from modules.reporting import ReportGenerator
from shared.config import APP_NAME


def run() -> None:
    auth = AuthService()
    if not auth.verify_session("tok_demo"):
        return
    report = ReportGenerator(DatabaseClient()).build_daily_report()
    print(APP_NAME, NotificationService().send_summary("team@example.com", report))


if __name__ == "__main__":
    run()
