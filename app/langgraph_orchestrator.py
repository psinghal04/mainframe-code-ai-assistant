# main_graph.py

from typing import Optional

from langchain_core.runnables import Runnable, RunnableConfig
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, END
from langgraph.graph.message import AnyMessage, add_messages

from agents.memory_agent import get_memory, store_memory
from agents.mainframe_agent import process_query
from rag.retriever import retrieve_docs, build_rag_query
from app.state import State

# ---------------------------
# Node Definitions for Graph
# ---------------------------

# Node: Retrieve permanent memory from vector DB
class RetrievePermanentMemory(Runnable):
    """Node to retrieve relevant permanent memory for the current query.
    This step fetches long-term memory (e.g., previous user interactions or facts)
    from the vector database and attaches it to the workflow state.
    """
    def invoke(self, state: State, config: Optional[RunnableConfig] = None) -> State:
        try:
            print("Retrieving permanent memory...")
            state["permanent_memory"] = get_memory(query=state["query"])
            return state
        except Exception as e:
            state["error"] = f"Error in {self.__class__.__name__}: {str(e)}"
            return state

# Node: Retrieve RAG documents
class RetrieveDocs(Runnable):
    """Node to retrieve relevant documents for RAG context.
    This step fetches external documentation or knowledge base snippets
    that may help answer the user's query.
    """
    def invoke(self, state: State, config: Optional[RunnableConfig] = None) -> State:
        try:
            print("Retrieving RAG documents...")
            state["rag_context"] = retrieve_docs(build_rag_query(state))
            return state
        except Exception as e:
            state["error"] = f"Error in {self.__class__.__name__}: {str(e)}"
            return state

# Node: Generate LLM-based response
class GenerateResponse(Runnable):
    """Node to generate a response using the selected LLM.
    This step combines the user query, permanent memory, and RAG context,
    then sends them to the LLM to generate a response.
    """
    def invoke(self, state: dict, config: Optional[RunnableConfig] = None) -> State:
        try:
            print("Generating response using LLM...")
            response = process_query(state)
            return response
        except Exception as e:
            state["error"] = f"Error in {self.__class__.__name__}: {str(e)}"
            return state

# Node: Store long-term memory
class StorePermanentMemory(Runnable):
    """Node to store the current interaction in long-term memory.
    This step saves the latest user query and LLM response to the vector database
    for future retrieval and context enrichment.
    """
    def invoke(self, state: State, config: Optional[RunnableConfig] = None) -> State:
        try:
            print("Storing permanent memory...")
            store_memory(
                user=f"{state['user_first_name']} {state['user_last_name']}",
                query=state["query"],
                response=state["messages"][-1].content,
                session_id=state["session_id"]
            )
            return state
        except Exception as e:
            state["error"] = f"Error in {self.__class__.__name__}: {str(e)}"
            return state

# ---------------------------
# Workflow Graph Construction
# ---------------------------

def build_graph() -> StateGraph:
    """
    Build and compile the workflow graph for handling user queries.

    The workflow consists of the following steps:
        1. RetrievePermanentMemory: Fetch relevant long-term memory for the query.
        2. RetrieveDocs: Retrieve relevant external documents (RAG).
        3. GenerateResponse: Generate a response using the LLM, combining all context.
        4. StorePermanentMemory: Store the new interaction for future use.

    Returns:
        StateGraph: The compiled workflow graph, ready to process user queries.
    """
    graph = StateGraph(State)

    # Register each node in the workflow
    graph.add_node("RetrievePermanentMemory", RetrievePermanentMemory())
    graph.add_node("RetrieveDocs", RetrieveDocs())
    graph.add_node("GenerateResponse", GenerateResponse())
    graph.add_node("StorePermanentMemory", StorePermanentMemory())

    # Define the execution order of the workflow
    graph.set_entry_point("RetrievePermanentMemory")
    graph.add_edge("RetrievePermanentMemory", "RetrieveDocs")
    graph.add_edge("RetrieveDocs", "GenerateResponse")
    graph.add_edge("GenerateResponse", "StorePermanentMemory")
    graph.add_edge("StorePermanentMemory", END)  # Mark the end of the workflow

    # Attach a memory checkpointer to persist workflow state if needed
    memory = MemorySaver()
    return graph.compile(checkpointer=memory)
