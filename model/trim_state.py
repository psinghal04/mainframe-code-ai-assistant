from app.state import State
from model.system_content import SYSTEM_CONTENT
import os
import tiktoken

MAX_TOKENS_ALLOWED = int(os.getenv("MAXIMUM_TOKENS_ALLOWED_BY_MODEL", "30000"))
PERCENT_TOKENS_PROMPT = float(os.getenv("PERCENTAGE_OF_TOKENS_RESERVED_FOR_PROMPT", "0.4"))
PERCENT_TOKENS_RESPONSE = float(os.getenv("PERCENTAGE_OF_TOKENS_RESERVED_FOR_RESPONSE", "0.6"))
PERCENT_TOKENS_HISTORY = float(os.getenv("PERCENTAGE_OF_TOKENS_FOR_CONVERSATION_HISTORY", "0.3"))
PERCENT_TOKENS_MEMORY = float(os.getenv("PERCENTAGE_OF_TOKENS_FOR_PERMANENT_MEMORY", "0.1"))
PERCENT_TOKENS_CONTEXT = float(os.getenv("PERCENTAGE_OF_TOKENS_FOR_CONTEXT", "0.6"))
ENCODING_MODEL = "gpt-4o"

def trim_state(state: State) -> State:
    """
    Trims the contents of the given `state` dictionary to ensure the total token usage stays within model limits.

    The function performs the following high-level steps:
    1. Determines the encoding for the target model and calculates the total tokens allowed for the prompt.
    2. Deducts the token usage of system content and the user's query from the available token budget.
    3. Allocates a portion of the remaining tokens to conversation history (`messages`), trimming or skipping messages as needed to fit within the limit.
    4. Allocates a portion of the remaining tokens to permanent memory (`permanent_memory`), trimming or skipping memory entries as needed.
    5. Allocates a portion of the remaining tokens to RAG context (`rag_context`), formatting and trimming context blocks as necessary.
    6. Updates the `state` dictionary in-place with the trimmed messages, memory, and context.
    7. Prints a summary of token usage for debugging and monitoring purposes.

    Args:
        state (State): A dictionary containing the current state, including keys such as "query", "messages", "permanent_memory", and "rag_context".

    Returns:
        State: The updated state dictionary with trimmed content to fit within the allowed token budget.

    Raises:
        RuntimeError: If encoding fails or token calculations encounter unexpected errors.
        KeyError: If required keys are missing from the state.
    """


    try:
        encoding = tiktoken.encoding_for_model(ENCODING_MODEL)
    except Exception as e:
        raise RuntimeError(f"Failed to get encoding for model '{ENCODING_MODEL}': {e}")

    try:
        remaining_tokens = int(MAX_TOKENS_ALLOWED * PERCENT_TOKENS_PROMPT)
        remaining_tokens -= len(encoding.encode(SYSTEM_CONTENT))
        remaining_tokens -= len(encoding.encode(state["query"]))
    except KeyError as e:
        raise KeyError(f"Missing required key in state: {e}")
    except Exception as e:
        raise RuntimeError(f"Error calculating initial tokens: {e}")

    try:
        remaining_tokens_for_conversation_history = int(remaining_tokens * PERCENT_TOKENS_HISTORY)
        temp_messages = []
        total_tokens_history = 0
        for msg in state.get("messages", []):
            try:
                msg_token_count = len(encoding.encode(msg.content))
            except Exception as e:
                continue  # Skip problematic message
            if msg_token_count <= remaining_tokens_for_conversation_history:
                temp_messages.append(msg)
                remaining_tokens_for_conversation_history -= msg_token_count
                total_tokens_history += msg_token_count
            else:
                msg.content = trim_string_to_max_tokens(
                    msg.content, remaining_tokens_for_conversation_history, ENCODING_MODEL
                )
                temp_messages.append(msg)
                total_tokens_history += len(encoding.encode(msg.content))
                break
        state["messages"] = temp_messages
        remaining_tokens -= total_tokens_history
    except Exception as e:
        raise RuntimeError(f"Error trimming conversation history: {e}")

    try:
        remaining_tokens_for_memory = int(remaining_tokens * PERCENT_TOKENS_MEMORY)
        temp_memory = []
        total_tokens_memory = 0 
        for memory in state.get("permanent_memory", []):
            try:
                memory_token_count = len(encoding.encode(memory))
            except Exception as e:
                continue  # Skip problematic memory
            if memory_token_count <= remaining_tokens_for_memory:
                temp_memory.append(memory)
                remaining_tokens_for_memory -= memory_token_count
                total_tokens_memory += memory_token_count
            else:
                memory = trim_string_to_max_tokens(
                    memory, remaining_tokens_for_memory, ENCODING_MODEL
                )
                temp_memory.append(memory)
                total_tokens_memory += len(encoding.encode(memory))
                break
        state["permanent_memory"] = temp_memory
        remaining_tokens -= total_tokens_memory
    except Exception as e:
        raise RuntimeError(f"Error trimming permanent memory: {e}")

    try:
        remaining_tokens_for_context = int(remaining_tokens * PERCENT_TOKENS_CONTEXT)
        temp_context = []
        total_tokens_context = 0
        for chunk in state.get("rag_context", []):
            snippet = chunk["content"].strip()
            metadata = f"[{chunk.get('file_type', '')}] {chunk.get('file_path', '')} | Header: {chunk.get('header', '')}"
            block = f"\n---\n{metadata}\n{snippet}\n" 

            try:
                context_token_count = len(encoding.encode(block))
            except Exception as e:
                print(f"Skipping context due to encoding error: {e}")
                continue  # Skip problematic context
            if context_token_count <= remaining_tokens_for_context:
                temp_context.append(block)
                remaining_tokens_for_context -= context_token_count
                total_tokens_context += context_token_count
            else:
                block = trim_string_to_max_tokens(
                    block, remaining_tokens_for_context, ENCODING_MODEL
                )
                temp_context.append(block)
                total_tokens_context += len(encoding.encode(block))
                break
        state["rag_context"] = temp_context
        remaining_tokens -= total_tokens_context
    except Exception as e:
        raise RuntimeError(f"Error trimming rag context: {e}")

    print("\n--- Token Usage Summary ---")
    print(f"Total tokens allowed: {MAX_TOKENS_ALLOWED}")
    print(f"Tokens reserved for prompt: {int(MAX_TOKENS_ALLOWED * PERCENT_TOKENS_PROMPT)}")
    print(f"Tokens used by system content: {len(encoding.encode(SYSTEM_CONTENT))}")
    print(f"Tokens used by query: {len(encoding.encode(state['query']))}")
    print(f"Tokens used by conversation history: {total_tokens_history}")
    print(f"Tokens used by permanent memory: {total_tokens_memory}")
    print(f"Tokens used by rag context: {total_tokens_context}")
    print(f"Tokens remaining after trimming: {remaining_tokens}")
    print("--- End of Summary ---\n")

    return state

def trim_string_to_max_tokens(input_string: str, max_tokens: int, model_name: str) -> str:
    """
    Trims the input string to ensure it does not exceed the specified number of tokens
    for the given encoding model using the tiktoken package.

    Args:
        input_string (str): The string to be trimmed.
        max_tokens (int): Maximum allowed number of tokens.
        model_name (str): The name of the encoding model (e.g., 'gpt-3.5-turbo').

    Returns:
        str: The trimmed string that contains at most max_tokens tokens.
    """
    encoding = tiktoken.encoding_for_model(model_name)
    token_ids = encoding.encode(input_string)

    if len(token_ids) <= max_tokens:
        return input_string

    trimmed_token_ids = token_ids[:max_tokens]
    trimmed_string = encoding.decode(trimmed_token_ids)
    
    return trimmed_string    