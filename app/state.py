from typing import List, Annotated
from typing_extensions import TypedDict
from langgraph.graph.message import AnyMessage, add_messages

# Define the structure of the application state using TypedDict.
# This state is passed between workflow steps and holds all relevant information for a session.
class State(TypedDict):
    # List of messages in the conversation, annotated for message handling utilities
    messages: Annotated[List[AnyMessage], add_messages]
    # Persistent memory across sessions (e.g., facts, user history)
    permanent_memory: list
    # Retrieved relevant documentation or context for the current query
    rag_context: list
    # The current user query
    query: str
    # The assistant's response to the current query
    response: str
    # User's first name
    user_first_name: str   
    # User's last name
    user_last_name: str
    # Unique session identifier
    session_id: str