# main.py
"""
FastAPI entry point for the Bling Recruitment Chatbot.
"""

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from config import settings
from schemas import ChatRequest, ChatResponse, UserSession
from chatbot import ChatbotWithValidation

app = FastAPI(
    title="Bling Recruitment Chatbot",
    version="2.0.0",
    description="AI-powered recruitment assistant for Bling"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global chatbot instance
chatbot: ChatbotWithValidation | None = None


@app.on_event("startup")
async def startup_event():
    """Initialize the chatbot on application startup."""
    global chatbot
    
    # Validate configuration
    errors = settings.validate()
    if errors:
        for error in errors:
            print(f"⚠️ WARNING: {error}")
    
    try:
        chatbot = ChatbotWithValidation(
            openai_api_key=settings.OPENAI_API_KEY,
            kb_path=settings.KNOWLEDGE_BASE_PATH,
            database_url=settings.DATABASE_URL
        )
        print("✅ Bling Chatbot Initialized!")
    except Exception as e:
        print(f"❌ Error initializing chatbot: {e}")
        raise


@app.get("/")
async def root():
    """Serve the chat interface."""
    return FileResponse("index.html")


@app.post("/start-session")
async def start_session():
    """Create a new chat session and return greeting."""
    if not chatbot:
        raise HTTPException(503, "Chatbot initializing...")
    
    try:
        session = chatbot.get_or_create_session()
        greeting = chatbot.get_greeting()
        
        # Save greeting to conversation history
        chatbot.db_manager.add_message(session['user_id'], 'assistant', greeting)
        
        return {
            "user_id": session['user_id'],
            "greeting": greeting,
            "phase": session['phase']
        }
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """Handle chat messages."""
    if not chatbot:
        raise HTTPException(503, "Chatbot initializing...")
    
    try:
        # Get or create session
        if not request.user_id:
            session = chatbot.get_or_create_session()
            user_id = session['user_id']
        else:
            user_id = request.user_id
            # Verify user exists
            existing = chatbot.db_manager.get_user(user_id)
            if not existing:
                session = chatbot.get_or_create_session()
                user_id = session['user_id']
        
        # Process message
        result = chatbot.chat(user_id, request.message)
        
        return ChatResponse(
            user_id=user_id,
            response=result['response'],
            phase=result['phase'],
            data_collection_complete=result['data_collection_complete'],
            collected_fields=result['collected_fields']
        )
    except Exception as e:
        print(f"❌ Chat error: {e}")
        raise HTTPException(500, str(e))


@app.get("/session/{user_id}", response_model=UserSession)
async def get_session(user_id: str):
    """Get session details."""
    if not chatbot:
        raise HTTPException(503, "Chatbot initializing...")
    
    session = chatbot.db_manager.get_user(user_id)
    if not session:
        raise HTTPException(404, "Session not found")
    
    return UserSession(**session)


@app.get("/sessions")
async def list_sessions():
    """List all sessions (for admin/debug)."""
    if not chatbot:
        raise HTTPException(503, "Chatbot initializing...")
    
    return {"sessions": chatbot.db_manager.get_all_users()}


@app.get("/history/{user_id}")
async def get_history(user_id: str):
    """Get conversation history for a user."""
    if not chatbot:
        raise HTTPException(503, "Chatbot initializing...")
    
    history = chatbot.db_manager.get_conversation_history(user_id, limit=50)
    return {"history": history}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
