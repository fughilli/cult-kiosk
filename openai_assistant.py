import logging
from openai import OpenAI, types

assistant_id = "asst_AGpWA6k9dw4AjJUmZ5r3V062" # Armin's test assistant
logger = logging.getLogger()

class OpenAIAssistant:
    def __init__(self) -> None:
        self.client = OpenAI()
        try:
            self.assistant = self.client.beta.assistants.retrieve(assistant_id)
            logger.info(f"got assistant: {self.assistant.name}")
        except Exception as exc:
            logger.error(f"failed to get assistant: {exc}")
            raise exc
    
    def create_thread(self) -> types.beta.Thread:
        return self.client.beta.threads.create()

    def retrieve_thread(self, thread_id: str) -> types.beta.Thread:
        return self.client.beta.threads.retrieve(thread_id)
    
    def retrieve_thread_messages(self, thread_id: str) -> [types.beta.threads.ThreadMessage]:
        messages = self.client.beta.threads.messages.list(thread_id).data
        logger.info(messages)
        return messages

    def send_message(self, thread_id: str, content: str) -> types.beta.threads.ThreadMessage:
        message = self.client.beta.threads.messages.create(
            thread_id=thread_id,
            content=content,
            role="user"
        )
        logger.info(f"sent message with id: {message.id}")
        return message
    
    def run_thread(self, thread_id: str) -> types.beta.threads.Run:
        run = self.client.beta.threads.runs.create(
            thread_id=thread_id,
            assistant_id=assistant_id,
        )
        logger.info(f"run started with id: {run.id}")
        return run

    def get_run(self, thread_id: str, run_id: str) -> types.beta.threads.Run:
        run = self.client.beta.threads.runs.retrieve(
            thread_id=thread_id,
            run_id=run_id
        )
        logger.info(f"run status: {run.status}")
        return run
    
