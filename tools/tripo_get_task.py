from collections.abc import Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.tripo_client import TripoClient


class GetTaskTool(Tool):
    def _invoke(self, tool_parameters: dict) -> Generator[ToolInvokeMessage, None, None]:
        client = TripoClient(self.runtime.credentials.get("acedata_bearer_token"))
        result = client.get_task(
            tool_parameters.get("lookup", "id"),
            tool_parameters.get("reference"),
            tool_parameters.get("wait_seconds", "0"),
        )
        yield self.create_text_message(
            result["model_url"] or f"Tripo task status: {result['status']}."
        )
        for name, value in result.items():
            yield self.create_variable_message(name, value)
