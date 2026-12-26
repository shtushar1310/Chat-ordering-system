import os

os.environ["BACKEND_URL"] = "http://backend.test"

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel


class FakeModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self

