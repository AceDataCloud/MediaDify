from collections.abc import Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.tripo_client import TripoClient


class GetTasksTool(Tool):
    def _invoke(self, tool_parameters: dict) -> Generator[ToolInvokeMessage, None, None]:
        client = TripoClient(self.runtime.credentials.get("acedata_bearer_token"))
        results = client.get_tasks(
            tool_parameters.get("lookup", "id"), tool_parameters.get("references")
        )
        yield self.create_text_message(f"Tripo returned {len(results)} original task results.")
        yield self.create_variable_message("results", results)
