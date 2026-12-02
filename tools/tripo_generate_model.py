from collections.abc import Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.tripo_client import TripoClient


class GenerateModelTool(Tool):
    def _invoke(self, tool_parameters: dict) -> Generator[ToolInvokeMessage, None, None]:
        client = TripoClient(self.runtime.credentials.get("acedata_bearer_token"))
        task_id = client.generate(
            tool_parameters.get("input_mode", "prompt"),
            tool_parameters.get("input"),
            tool_parameters.get("model", "v3.1-20260211"),
            tool_parameters.get("texture", "standard"),
        )
        yield self.create_text_message(
            f"Tripo task ID: {task_id}. Use Get Original Task to check its status."
        )
        yield self.create_variable_message("task_id", task_id)
