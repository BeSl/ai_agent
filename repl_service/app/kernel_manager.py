"""
Manages a pool of Jupyter kernels, one per chat session.
Kernels are created lazily and reused across requests.
Idle kernels are reaped after KERNEL_IDLE_TIMEOUT seconds.
"""
import asyncio
import json
import time
from typing import Optional

import jupyter_client
from jupyter_client import AsyncKernelManager

KERNEL_IDLE_TIMEOUT = 3600  # 1 hour

# Startup code injected into each kernel to set up environment
KERNEL_STARTUP = """\
import os, sys, warnings
warnings.filterwarnings('ignore')

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# These will be overridden per-execution by setting WORKSPACE/UPLOADS in the code preamble
WORKSPACE = "/app/workspace"
UPLOADS = "/app/workspace/uploads"
"""


class KernelEntry:
    def __init__(self, kernel_manager: AsyncKernelManager, chat_id: str):
        self.km = kernel_manager
        self.chat_id = chat_id
        self.last_used = time.time()
        self.lock = asyncio.Lock()


class KernelPool:
    def __init__(self):
        self._kernels: dict[str, KernelEntry] = {}
        # Map chat_id -> kernel_id for lookup
        self._chat_to_kernel: dict[str, str] = {}
        self._reaper_task: Optional[asyncio.Task] = None

    async def start(self):
        self._reaper_task = asyncio.create_task(self._reaper())

    async def stop(self):
        if self._reaper_task:
            self._reaper_task.cancel()
        for entry in list(self._kernels.values()):
            try:
                await entry.km.shutdown_kernel(now=True)
            except Exception:
                pass
        self._kernels.clear()
        self._chat_to_kernel.clear()

    async def get_or_create(self, chat_id: str) -> tuple[str, KernelEntry]:
        if chat_id in self._chat_to_kernel:
            kernel_id = self._chat_to_kernel[chat_id]
            entry = self._kernels.get(kernel_id)
            if entry and entry.km.is_alive():
                entry.last_used = time.time()
                return kernel_id, entry

        # Create new kernel
        km = AsyncKernelManager(kernel_name="python3")
        await km.start_kernel()
        kernel_id = km.kernel_id or f"kernel-{chat_id}"

        entry = KernelEntry(km=km, chat_id=chat_id)
        self._kernels[kernel_id] = entry
        self._chat_to_kernel[chat_id] = kernel_id

        # Run startup code
        await self._run_code(entry, KERNEL_STARTUP, timeout=30)
        return kernel_id, entry

    async def get_by_kernel_id(self, kernel_id: str) -> Optional[KernelEntry]:
        return self._kernels.get(kernel_id)

    async def restart(self, kernel_id: str) -> None:
        entry = self._kernels.get(kernel_id)
        if entry:
            async with entry.lock:
                await entry.km.restart_kernel()
                await self._run_code(entry, KERNEL_STARTUP, timeout=30)
                entry.last_used = time.time()

    async def shutdown(self, kernel_id: str) -> None:
        entry = self._kernels.pop(kernel_id, None)
        if entry:
            # Remove from chat mapping
            for chat_id, kid in list(self._chat_to_kernel.items()):
                if kid == kernel_id:
                    del self._chat_to_kernel[chat_id]
            try:
                await entry.km.shutdown_kernel(now=True)
            except Exception:
                pass

    async def execute(self, entry: KernelEntry, code: str, timeout: int = 120) -> dict:
        async with entry.lock:
            entry.last_used = time.time()
            return await self._run_code(entry, code, timeout=timeout)

    async def _run_code(self, entry: KernelEntry, code: str, timeout: int) -> dict:
        start = time.time()
        kc = entry.km.client()
        kc.start_channels()

        try:
            await asyncio.wait_for(kc.wait_for_ready(), timeout=30)

            msg_id = kc.execute(code)
            stdout_parts = []
            stderr_parts = []
            outputs = []
            status = "ok"
            execution_count = 0

            deadline = time.time() + timeout
            while True:
                remaining = deadline - time.time()
                if remaining <= 0:
                    status = "error"
                    stderr_parts.append("Execution timed out")
                    break
                try:
                    msg = await asyncio.wait_for(
                        kc.get_iopub_msg(timeout=remaining),
                        timeout=min(remaining, 5),
                    )
                except asyncio.TimeoutError:
                    continue
                except Exception:
                    break

                msg_type = msg["msg_type"]
                content = msg["content"]

                if msg_type == "stream":
                    if content.get("name") == "stdout":
                        stdout_parts.append(content.get("text", ""))
                    elif content.get("name") == "stderr":
                        stderr_parts.append(content.get("text", ""))

                elif msg_type == "execute_result":
                    execution_count = content.get("execution_count", 0)
                    data = content.get("data", {})
                    for mime, value in data.items():
                        outputs.append({"type": mime, "data": value})

                elif msg_type == "display_data":
                    data = content.get("data", {})
                    for mime, value in data.items():
                        outputs.append({"type": mime, "data": value})

                elif msg_type == "error":
                    status = "error"
                    tb = "\n".join(content.get("traceback", []))
                    # Strip ANSI escape codes
                    import re
                    tb = re.sub(r'\x1b\[[0-9;]*m', '', tb)
                    stderr_parts.append(tb)

                elif msg_type == "status" and content.get("execution_state") == "idle":
                    # Check if this idle is for our execution
                    parent_msg_id = msg.get("parent_header", {}).get("msg_id")
                    if parent_msg_id == msg_id:
                        break

            return {
                "status": status,
                "stdout": "".join(stdout_parts),
                "stderr": "".join(stderr_parts),
                "outputs": outputs,
                "execution_count": execution_count,
                "duration_ms": int((time.time() - start) * 1000),
            }
        finally:
            kc.stop_channels()

    async def _reaper(self):
        """Periodically shut down idle kernels."""
        while True:
            await asyncio.sleep(300)  # Check every 5 minutes
            now = time.time()
            to_remove = [
                kid
                for kid, entry in list(self._kernels.items())
                if now - entry.last_used > KERNEL_IDLE_TIMEOUT
            ]
            for kid in to_remove:
                await self.shutdown(kid)


kernel_pool = KernelPool()
