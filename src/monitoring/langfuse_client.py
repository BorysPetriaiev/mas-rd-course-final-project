import os
from typing import Optional, Any


def _stringify_metadata(metadata: dict | None) -> dict | None:
    if not metadata:
        return metadata
    return {k: str(v) if not isinstance(v, str) else v for k, v in metadata.items()}


def get_langfuse_callback(
    agent_name: str,
    session_id: str,
    metadata: Optional[dict] = None,
) -> list:
    """Return a list with one LangfuseCallbackHandler if credentials are set, else []."""
    public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY", "")

    if not public_key or not secret_key:
        return []

    try:
        from langfuse.langchain import CallbackHandler

        class _SafeCallbackHandler(CallbackHandler):
            def on_chain_start(self, serialized: dict, inputs: dict, **kwargs: Any) -> Any:
                if "metadata" in kwargs:
                    kwargs["metadata"] = _stringify_metadata(kwargs["metadata"])
                return super().on_chain_start(serialized, inputs, **kwargs)

            def on_llm_start(self, serialized: dict, prompts: list, **kwargs: Any) -> Any:
                if "metadata" in kwargs:
                    kwargs["metadata"] = _stringify_metadata(kwargs["metadata"])
                return super().on_llm_start(serialized, prompts, **kwargs)

            def on_chat_model_start(self, serialized: dict, messages: list, **kwargs: Any) -> Any:
                if "metadata" in kwargs:
                    kwargs["metadata"] = _stringify_metadata(kwargs["metadata"])
                return super().on_chat_model_start(serialized, messages, **kwargs)

        trace_id = session_id.replace("-", "")
        handler = _SafeCallbackHandler(
            trace_context={"trace_id": trace_id},
        )
        return [handler]
    except ImportError:
        print("Warning: langfuse not installed — monitoring disabled.")
        return []
    except Exception as exc:
        print(f"Warning: Langfuse init failed ({exc}) — monitoring disabled.")
        return []
