"""
LangChain agent orchestration + SSE streaming.

SSE event types emitted:
  {"type": "message_id", "message_id": "uuid"}
  {"type": "text_chunk", "content": "..."}
  {"type": "tool_start", "tool": "...", "input": "..."}
  {"type": "tool_result", "tool": "...", "status": "ok|error"}
  {"type": "content_block", "block": {...}}
  {"type": "done"}
  {"type": "error", "content": "..."}
"""
import json
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.prompts import SYSTEM_PROMPT
from app.agent.tools import make_tools
from app.config import settings
from app.services.chat_service import chat_service
from app.services.file_service import file_service


class AgentService:
    def _build_llm(self) -> ChatOpenAI:
        # Re-read settings each time to pick up runtime updates
        from app.config import settings as s
        return ChatOpenAI(
            base_url=s.llm_base_url,
            api_key=s.llm_api_key,
            model=s.llm_model,
            temperature=s.llm_temperature,
            max_tokens=s.llm_max_tokens,
            streaming=True,
        )

    async def stream_response(
        self,
        chat_id: uuid.UUID,
        user_message: str,
        attached_file_ids: list[uuid.UUID],
        db: AsyncSession,
    ) -> AsyncIterator[str]:
        """Yields SSE-formatted data strings."""

        # --- Save user message ---
        user_block = {"type": "text", "content": user_message}
        await chat_service.save_message(
            db=db,
            chat_id=chat_id,
            role="user",
            text_content=user_message,
            content_blocks=[user_block],
            attached_file_ids=attached_file_ids,
        )

        # --- Announce assistant message ID ---
        assistant_msg_id = uuid.uuid4()
        yield f"data: {json.dumps({'type': 'message_id', 'message_id': str(assistant_msg_id)})}\n\n"

        # --- Build LangChain messages from history ---
        history = await chat_service.get_messages(db, chat_id, limit=50)
        lc_messages = [SystemMessage(content=SYSTEM_PROMPT)]

        # Add context about uploaded files
        if attached_file_ids:
            file_records = []
            for fid in attached_file_ids:
                rec = await file_service.get_file(db, fid)
                if rec:
                    file_records.append(rec)
            if file_records:
                file_context = "Files attached to this message:\n" + "\n".join(
                    f"  - {r.original_name} (id={r.id}, stored as {r.stored_name})"
                    for r in file_records
                )
                lc_messages.append(SystemMessage(content=file_context))

        for msg in history[:-1]:  # exclude the user message we just saved
            if msg.role == "user":
                lc_messages.append(HumanMessage(content=msg.text_content or ""))
            elif msg.role == "assistant":
                lc_messages.append(AIMessage(content=msg.text_content or ""))

        lc_messages.append(HumanMessage(content=user_message))

        # --- Build agent ---
        chat_id_str = str(chat_id)
        workspace_dir = str(Path(settings.workspace_dir) / chat_id_str)
        Path(workspace_dir).mkdir(parents=True, exist_ok=True)

        tools = make_tools(
            chat_id=chat_id_str,
            upload_dir=settings.upload_dir,
            workspace_dir=settings.workspace_dir,
        )
        llm = self._build_llm()
        llm_with_tools = llm.bind_tools(tools)

        # --- Stream ---
        assistant_text_parts = []
        content_blocks = []
        all_file_paths = []
        tool_map = {t.name: t for t in tools}

        try:
            # Use astream_events for fine-grained event handling
            async for event in llm_with_tools.astream_events(
                lc_messages, version="v2"
            ):
                kind = event.get("event")

                if kind == "on_chat_model_stream":
                    chunk = event["data"].get("chunk")
                    if chunk and chunk.content:
                        text = chunk.content
                        assistant_text_parts.append(text)
                        yield f"data: {json.dumps({'type': 'text_chunk', 'content': text})}\n\n"

                elif kind == "on_chat_model_end":
                    output = event["data"].get("output")
                    if output and hasattr(output, "tool_calls") and output.tool_calls:
                        # Process tool calls
                        for tool_call in output.tool_calls:
                            tool_name = tool_call.get("name", "")
                            tool_args = tool_call.get("args", {})
                            tool_input_str = json.dumps(tool_args, ensure_ascii=False)

                            yield f"data: {json.dumps({'type': 'tool_start', 'tool': tool_name, 'input': tool_input_str})}\n\n"

                            # Execute tool
                            tool_fn = tool_map.get(tool_name)
                            if tool_fn:
                                try:
                                    from langchain_core.tools import BaseTool
                                    if hasattr(tool_fn, "ainvoke"):
                                        tool_result = await tool_fn.ainvoke(tool_args)
                                    else:
                                        tool_result = tool_fn.invoke(tool_args)

                                    yield f"data: {json.dumps({'type': 'tool_result', 'tool': tool_name, 'status': 'ok'})}\n\n"

                                    # Extract content blocks from REPL result
                                    if tool_name == "execute_python":
                                        from app.services.repl_service import repl_service
                                        # Blocks were attached to the result dict in tools.py
                                        # We need to re-parse from the tool output string for now
                                        # The actual blocks come through as sentinel-parsed in tool.py
                                        # We emit a text block with the tool output
                                        if isinstance(tool_result, str) and tool_result:
                                            content_blocks.append({"type": "text", "content": tool_result})
                                    elif tool_name == "query_clickhouse":
                                        # Try to parse as table
                                        try:
                                            data = json.loads(tool_result.split("\n[Note:")[0])
                                            block = {
                                                "type": "table",
                                                "columns": data.get("columns", []),
                                                "rows": data.get("rows", []),
                                                "row_count": data.get("row_count", 0),
                                            }
                                            content_blocks.append(block)
                                            yield f"data: {json.dumps({'type': 'content_block', 'block': block})}\n\n"
                                        except Exception:
                                            pass

                                    # Follow up with the LLM to get final answer
                                    tool_message_content = str(tool_result)
                                    from langchain_core.messages import ToolMessage
                                    follow_up_messages = lc_messages + [
                                        output,
                                        ToolMessage(
                                            content=tool_message_content,
                                            tool_call_id=tool_call.get("id", ""),
                                        ),
                                    ]
                                    async for follow_event in llm_with_tools.astream_events(
                                        follow_up_messages, version="v2"
                                    ):
                                        if follow_event.get("event") == "on_chat_model_stream":
                                            chunk = follow_event["data"].get("chunk")
                                            if chunk and chunk.content:
                                                text = chunk.content
                                                assistant_text_parts.append(text)
                                                yield f"data: {json.dumps({'type': 'text_chunk', 'content': text})}\n\n"

                                except Exception as tool_error:
                                    error_msg = str(tool_error)
                                    yield f"data: {json.dumps({'type': 'tool_result', 'tool': tool_name, 'status': 'error', 'error': error_msg})}\n\n"
                                    content_blocks.append({"type": "error", "content": f"Tool {tool_name} failed: {error_msg}"})

        except Exception as e:
            error_msg = str(e)
            yield f"data: {json.dumps({'type': 'error', 'content': error_msg})}\n\n"
            content_blocks.append({"type": "error", "content": error_msg})

        # --- Register REPL-generated files ---
        for file_path in all_file_paths:
            rec = await file_service.register_workspace_file(
                db=db, workspace_path=file_path, chat_id=chat_id
            )
            if rec:
                block = {
                    "type": "file",
                    "file_id": str(rec.id),
                    "filename": rec.original_name,
                    "size_bytes": rec.size_bytes,
                }
                content_blocks.append(block)
                yield f"data: {json.dumps({'type': 'content_block', 'block': block})}\n\n"

        # --- Save assistant message ---
        full_text = "".join(assistant_text_parts)
        if full_text and not any(b["type"] == "text" for b in content_blocks):
            content_blocks.insert(0, {"type": "text", "content": full_text})

        await chat_service.save_message(
            db=db,
            chat_id=chat_id,
            role="assistant",
            text_content=full_text or None,
            content_blocks=content_blocks,
        )

        yield f"data: {json.dumps({'type': 'done', 'message_id': str(assistant_msg_id)})}\n\n"


agent_service = AgentService()
