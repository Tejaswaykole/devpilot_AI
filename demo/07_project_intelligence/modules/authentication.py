class AuthService:
    def verify_session(self, token: str) -> bool:
        return bool(token and token.startswith("tok_"))
