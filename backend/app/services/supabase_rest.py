from typing import Any
import httpx
from fastapi import HTTPException, status

from app.core.config import settings


class SupabaseRestClient:
    """Lightweight Supabase PostgREST client that forwards the user's JWT so RLS is enforced."""

    def _headers(self, access_token: str, extra: dict[str, str] | None = None) -> dict[str, str]:
        if not settings.supabase_url or not settings.supabase_anon_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase persistence is not configured (SUPABASE_URL / SUPABASE_ANON_KEY missing).",
            )
        headers = {
            "apikey": settings.supabase_anon_key,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        if extra:
            headers.update(extra)
        return headers

    def _base_url(self, table: str) -> str:
        return f"{settings.supabase_url.rstrip('/')}/rest/v1/{table}"

    def select(
        self, table: str, access_token: str, params: dict[str, str] | None = None
    ) -> list[dict[str, Any]]:
        with httpx.Client(timeout=15.0) as client:
            res = client.get(
                self._base_url(table),
                headers=self._headers(access_token),
                params=params,
            )
        if res.status_code >= 400:
            raise HTTPException(status_code=res.status_code, detail="Database query failed.")
        return res.json()

    def insert(
        self, table: str, access_token: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        with httpx.Client(timeout=15.0) as client:
            res = client.post(
                self._base_url(table),
                headers=self._headers(access_token, {"Prefer": "return=representation"}),
                json=payload,
            )
        if res.status_code == 409:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Resource already exists.")
        if res.status_code >= 400:
            raise HTTPException(status_code=res.status_code, detail="Database insert failed.")
        rows = res.json()
        return rows[0] if isinstance(rows, list) else rows

    def update(
        self,
        table: str,
        access_token: str,
        params: dict[str, str],
        payload: dict[str, Any],
    ) -> list[dict[str, Any]]:
        with httpx.Client(timeout=15.0) as client:
            res = client.patch(
                self._base_url(table),
                headers=self._headers(access_token, {"Prefer": "return=representation"}),
                params=params,
                json=payload,
            )
        if res.status_code == 409:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Conflict updating resource.")
        if res.status_code >= 400:
            raise HTTPException(status_code=res.status_code, detail="Database update failed.")
        return res.json()

    def delete(
        self, table: str, access_token: str, params: dict[str, str]
    ) -> None:
        with httpx.Client(timeout=15.0) as client:
            res = client.delete(
                self._base_url(table),
                headers=self._headers(access_token),
                params=params,
            )
        if res.status_code >= 400:
            raise HTTPException(status_code=res.status_code, detail="Database delete failed.")


supabase_rest = SupabaseRestClient()
