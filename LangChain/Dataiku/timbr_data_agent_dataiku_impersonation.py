import json

import dataiku
import logging
import requests
from dataiku.llm.python import BaseLLM


project = dataiku.api_client().get_default_project()
logger = logging.getLogger(__name__)


class TimbrLLM(BaseLLM):

    async def aprocess_stream(self, query, settings, trace):
        timbr_url = settings.get("timbr_url", "https://<timbr_hostname>").rstrip("/")
        agent_name = settings.get("timbr_agent", "<timbr_agent>")
        api_key = settings.get("timbr_api_key", "<timbr_token>")
        auth_info = dataiku.api_client().get_auth_info()
        user_login = auth_info.get("authIdentifier")
        
        context = query.get("context", {})
        conversation_id = context.get("conversationId")
        
        #logger.info("settings keys: %s", list(settings.keys()))
        #logger.info("user: %s", user_login)
        
        if not api_key:
            yield {
                "chunk": {
                    "text": "Error: Timbr API key not configured in connection settings."
                }
            }
            return

        prompt = query["messages"][-1]["content"]

        try:
            response = requests.post(
                f"{timbr_url}/timbr/openapi/execute/answer",
                headers={
                    "accept": "*/*",
                    "agent": agent_name,
                    "Authorization": "Bearer " + api_key,
                    "x-api-impersonate-user": user_login
                },
                json={"prompt": prompt, "conversation_id": conversation_id},
                timeout=600,
            )
            response.raise_for_status()
            data = response.json().get("data", {})
            answer_text = (
                data.get("error")
                or f"{data.get('answer')}"
            )
        except requests.RequestException as e:
            answer_text = f"Error calling Timbr: {e}"

        yield {"chunk": {"text": answer_text}}
