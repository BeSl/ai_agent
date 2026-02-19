import httpx

from app.config import settings


class REPLService:
    def __init__(self):
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=settings.repl_service_url,
                headers={"X-REPL-Secret": settings.repl_secret},
                timeout=120.0,
            )
        return self._client

    async def get_or_create_kernel(self, chat_id: str) -> str:
        resp = await self.client.post("/kernels", json={"chat_id": chat_id})
        resp.raise_for_status()
        return resp.json()["kernel_id"]

    async def execute(self, code: str, chat_id: str) -> dict:
        kernel_id = await self.get_or_create_kernel(chat_id)
        resp = await self.client.post(
            "/execute",
            json={"kernel_id": kernel_id, "code": code, "timeout": 120},
        )
        resp.raise_for_status()
        return resp.json()

    async def restart_kernel(self, chat_id: str) -> None:
        kernel_id = await self.get_or_create_kernel(chat_id)
        resp = await self.client.post(f"/kernels/{kernel_id}/restart")
        resp.raise_for_status()

    async def delete_kernel(self, chat_id: str) -> None:
        try:
            kernel_id = await self.get_or_create_kernel(chat_id)
            resp = await self.client.delete(f"/kernels/{kernel_id}")
            resp.raise_for_status()
        except Exception:
            pass

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()


repl_service = REPLService()
