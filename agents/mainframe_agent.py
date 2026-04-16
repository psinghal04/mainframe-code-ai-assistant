import os
from model.inference import query_code_llama, query_openai, query_claude, query_mock
from app.state import State
from model.trim_state import trim_state

def process_query(state: State) -> State:
    """
    Processes the user query using the configured LLM service.
    Trims the state, selects the LLM backend based on MODEL_SERVICE,
    and returns the updated state with the model's response or an error.
    """
    state = trim_state(state)
    MODEL_SERVICE = os.getenv("MODEL_SERVICE", "ollama")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", None)
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", None)

    try:
        if MODEL_SERVICE == "ollama":
            return query_code_llama(state)
        elif MODEL_SERVICE == "openai":
            if not OPENAI_API_KEY:
                state["error"] = "OPENAI_API_KEY is not set for OpenAI API invocations."
                return state
            return query_openai(state)
        elif MODEL_SERVICE == "anthropic":
            if not ANTHROPIC_API_KEY:
                state["error"] = "ANTHROPIC_API_KEY is not set for Anthropic API invocations."
                return state
            return query_claude(state)        
        elif MODEL_SERVICE == "mock":
            return query_mock(state)
        else:
            state["error"] = f"Unsupported MODEL_SERVICE: {MODEL_SERVICE}"
            return state
    except Exception as e:
        state["error"] = f"An error occurred while processing the query: {str(e)}"
        return state
