import os
import random
import string

from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from app.state import State
from model.system_content import SYSTEM_CONTENT


def query_openai(state: State) -> State:
    """
    Calls the OpenAI API-based model using parameters from environment variables.
    Updates the state with the model's response or an error message.
    """
    print("Invoking OpenAI model...")
    MODEL_NAME = os.getenv("MODEL_NAME")
    if not MODEL_NAME:
        state["error"] = "MODEL_NAME environment variable is not set."
        return state

    try:
        llm = ChatOpenAI(
            model=MODEL_NAME,
            temperature=0,
            max_tokens=None,
            timeout=None,
            max_retries=2,
            verbose=True,
        )
        prompt = generate_prompt(state)
        print_prompt_to_file(prompt)
        result = llm.invoke(prompt)
        state["messages"] = result if isinstance(result, list) else [result]
    except Exception as e:
        print(f"OpenAI invocation failed: {e}")
        state["error"] = f"OpenAI invocation failed: {str(e)}"
    return state

def query_claude(state: State) -> State:
    """
    Calls the Anthropic Claude API-based model using parameters from environment variables.
    Updates the state with the model's response or an error message.
    """
    print("Invoking Anthropic Claude model...")
    MODEL_NAME = os.getenv("MODEL_NAME", "claude-3-opus-20240229")
    API_KEY = os.getenv("ANTHROPIC_API_KEY")
    if not API_KEY:
        state["error"] = "ANTHROPIC_API_KEY environment variable is not set."
        return state

    try:
        llm = ChatAnthropic(
            model=MODEL_NAME,
            anthropic_api_key=API_KEY,
        )
        prompt = generate_prompt(state)
        print_prompt_to_file(prompt)
        result = llm.invoke(prompt)
        state["messages"] = result if isinstance(result, list) else [result]
    except Exception as e:
        print(f"Anthropic Claude invocation failed: {e}")
        state["error"] = f"Anthropic Claude invocation failed: {str(e)}"
    return state


def query_code_llama(state: State) -> State:
    """
    Calls a locally running Ollama model using parameters from environment variables.
    """
    model_name = os.getenv("OLLAMA_MODEL", "codellama")
    base_url = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")

    llm = ChatOllama(
        model=model_name,
        base_url=base_url,
    )

    prompt = generate_prompt(state)
    try:
        state["messages"] = llm.invoke(prompt)
    except Exception as e:
        state["error"] = f"Ollama invocation failed: {str(e)}"
    return state


def generate_prompt(state: State) -> list:
    """
    Generates a prompt for the LLM based on the user's query and context.
    Args:
        state (State): The current state containing user query and context.
    Returns:
        list: The generated prompt as a list of message objects (SystemMessage, HumanMessage, AIMessage).
    """
    messages = []
    try:
        # Add system message
        messages.append(SystemMessage(content=f"System instructions: {SYSTEM_CONTENT}"))

        # Add permanent memory context if available
        if state.get("permanent_memory"):
            messages.append(SystemMessage(content=f"Permanent memory: {state['permanent_memory']}"))

        # Add RAG context if available
        if state.get("rag_context"):
            messages.append(SystemMessage(content=f"RAG context: {state['rag_context']}"))

        # Add previous conversation history if available
        if state.get("messages"):
            for msg in state["messages"]:
                try:
                    if isinstance(msg, HumanMessage):
                        messages.append(HumanMessage(content=msg.content))
                    elif isinstance(msg, AIMessage):
                        messages.append(AIMessage(content=msg.content))
                except Exception as e:
                    print(f"Error processing message in history: {e}")

        # Add the current user query  
        messages.append(HumanMessage(content=state.get("query", "")))

    except Exception as e:
        print(f"Error generating prompt: {e}")
        # Optionally, you could raise or handle this error as needed
    return messages 
   
def print_prompt_to_file(prompt:list, filename="prompt.txt", output_dir="/app/output"):
    # Ensure output directory exists
    output_path = os.path.join(os.path.dirname(__file__), "..", output_dir)
    os.makedirs(output_path, exist_ok=True)

    # Convert state to string (using repr for a generic approach)
    prompt_str = repr(prompt)

    # Write to file
    file_path = os.path.join(output_path, filename)
    with open(file_path, "w") as f:
        f.write(prompt_str)

def query_mock(state: State) -> State:
    """
    Mock LLM query function for testing.
    Returns a mock assistant message with a unique random string.
    """
    unique_id = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    mock_message = f"This is a test. Mock response ID: {unique_id}"
    # Simulate the same structure as other query functions
    
    state["messages"] = [AIMessage(content=mock_message)]
    return state