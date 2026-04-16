from dotenv import load_dotenv
from fastapi import FastAPI, Query
from pydantic import BaseModel

from app.langgraph_orchestrator import build_graph

load_dotenv()

# Initialize FastAPI app
app = FastAPI()

# Build the workflow graph for handling queries
workflow = build_graph()

# Define the response model for the /query endpoint
class QueryResponse(BaseModel):
    response: str

@app.get("/query", response_model=QueryResponse)
def query(
    q: str = Query(..., description="The user query"),
    userFirstName: str = Query(..., description="User First Name"),
    userLastName: str = Query(..., description="User Last Name"),
    session: str = Query(..., description="Session ID")
) -> QueryResponse:
    """
    Handles user queries and returns the assistant's response.
    """
    # Prepare configuration for the workflow, including session/thread info
    config = {
        "configurable": {
            "thread_id": session
        }
    }
    # Build the initial state for the workflow, including user and query info
    state = {
        "user_first_name": userFirstName,
        "user_last_name": userLastName,    
        "session_id": session,
        "query": q,
        "messages": [q]
    }
    try:
        # Invoke the workflow with the current state and configuration
        result = workflow.invoke(state, config)
        print("Done invoking workflow")
  
        response_text = result["messages"][-1].content
    except Exception as e:
        # Handle errors gracefully and return an error message
        print(f"Error processing query: {str(e)}")
        response_text = f"Error: {str(e)}"
    # Return the response in the expected format
    return {"response": response_text}
