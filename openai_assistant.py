import json
import logging
from typing import Optional, Literal
from openai import OpenAI, types

# Yosehouse org id
organization_id = "org-gc5t9Wk6DSuI8n1fCcPxm2Zw"
# Yosehouse's "Secret Project Leader" assistant id
assistant_id = "asst_KMkqzjzeZ1L8IuYMWsMel1Yl"
logger = logging.getLogger()

class Thread:
    id: str
    created_at: int

class Message:
    id: str
    content: str
    created_at: int
    role: Literal['user', 'assistant']
    assistant_id: Optional[str]
    run_id: Optional[str]
    thread_id: str

class Run:
    id: str
    assistant_id: str
    thread_id: str
    created_at: int
    expires_at: int
    failed_at: Optional[int]
    status: Literal[
        "queued", "in_progress", "requires_action", "cancelling", "cancelled", "failed", "completed", "expired"
    ]

class OpenAIAssistant:
    def __init__(self) -> None:
        self.client = OpenAI(
            organization=organization_id
        )
        try:
            self.assistant = self.client.beta.assistants.retrieve(assistant_id)
            logger.info(f"got assistant: {self.assistant.name}")
        except Exception as exc:
            logger.error(f"failed to get assistant: {exc}")
            raise exc
    
    def create_thread(self) -> str:
        thread = self.client.beta.threads.create()
        return thread.id

    def retrieve_thread(self, thread_id: str) -> Thread:
        thread = self.client.beta.threads.retrieve(thread_id)
        return self._encode_thread(thread)
    
    def retrieve_thread_messages(self, thread_id: str) -> [Message]:
        messages = self.client.beta.threads.messages.list(thread_id).data
        encodedMessages = list(map(lambda m: self._encode_thread_message(m), messages))
        return encodedMessages

    def send_message(self, thread_id: str, content: str) -> Message:
        message = self.client.beta.threads.messages.create(
            thread_id=thread_id,
            content=content,
            role="user"
        )
        return self._encode_thread_message(message)
    
    def run_thread(self, thread_id: str) -> Run:
        run = self.client.beta.threads.runs.create(
            thread_id=thread_id,
            assistant_id=assistant_id,
        )
        return self.encode_run(run)

    def get_run(self, thread_id: str, run_id: str) -> Run:
        run = self.client.beta.threads.runs.retrieve(
            thread_id=thread_id,
            run_id=run_id
        )
        return run

    def cancel_run(self, thread_id: str, run_id: str) -> Run:
        run = self.client.beta.threads.runs.cancel(
            thread_id=thread_id,
            run_id=run_id
        )
        return self.encode_run(run)

    def respond_to_action(self, thread_id: str, run_id: str, tool_call_id: str, success: bool = False) -> Run:
        tool_outputs = []
        tool_outputs.append(  { "tool_call_id": tool_call_id, "output": json.dumps({"success": success}) })

        run = self.client.beta.threads.runs.submit_tool_outputs(
            thread_id=thread_id,
            run_id=run_id,
            tool_outputs=tool_outputs,
        )
        return self.encode_run(run)
    
    def _encode_thread(self, thread: types.beta.Thread) -> Thread:
        return {
            "id": thread.id,
            "created_at": thread.created_at,
        }

    def _encode_thread_message(self, message: types.beta.threads.ThreadMessage) -> Message:
        return {
            "id": message.id,
            "content": '. '.join(map(lambda c: c.text.value if c.type == 'text' else '', message.content)),
            "created_at": message.created_at,
            "role": message.role,
            "assistant_id": message.assistant_id,
            "run_id": message.run_id,
            "thread_id": message.thread_id,
        }
    
    def encode_run(self, run: types.beta.threads.Run) -> Run:
        return {
            "id": run.id,
            "assistant_id": run.assistant_id,
            "thread_id": run.thread_id,
            "created_at": run.created_at,
            "expires_at": run.expires_at,
            "failed_at": run.failed_at,
            "status": run.status,
        }
