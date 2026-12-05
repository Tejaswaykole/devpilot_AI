class NotificationService:
    def send_summary(self, recipient: str, summary: str) -> str:
        return f"Sent to {recipient}: {summary}"
