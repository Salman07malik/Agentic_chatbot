# chatbot/core.py
"""
Core chatbot class for the Bling Recruitment Chatbot.
This is the main entry point that orchestrates all components.
"""

import uuid
from langchain_core.messages import HumanMessage, AIMessage

from config import settings
from database.manager import DatabaseManager
from chatbot.agent import create_agent_executor, create_llm
from chatbot.tools import get_base_tools, set_tool_context
from chatbot.rag import create_retriever_from_knowledge_base
from chatbot.prompt import GREETING_MESSAGE


class ChatbotWithValidation:
    """
    Main chatbot class that handles conversation flow, tool execution,
    and session management.
    """
    
    def __init__(
        self, 
        openai_api_key: str, 
        kb_path: str, 
        database_url: str
    ):
        """
        Initialize the chatbot with all required components.
        
        Args:
            openai_api_key: OpenAI API key for LLM and embeddings
            kb_path: Path to the knowledge base text file
            database_url: SQLAlchemy database connection string
        """
        # 1. Setup Database
        self.db_manager = DatabaseManager(database_url)
        
        # 2. Setup LLM
        self.llm = create_llm(
            openai_api_key=openai_api_key,
            model=settings.OPENAI_MODEL,
            temperature=settings.OPENAI_TEMPERATURE
        )
        
        # 3. Setup Tools
        tools = get_base_tools()
        
        # 4. Setup RAG Tool (if knowledge base exists)
        retriever_tool = create_retriever_from_knowledge_base(
            kb_path=kb_path,
            openai_api_key=openai_api_key,
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            retriever_k=settings.RETRIEVER_K,
        )
        if retriever_tool:
            tools.append(retriever_tool)
        
        # 5. Create Agent Executor
        self.agent_executor = create_agent_executor(
            llm=self.llm,
            tools=tools,
            max_iterations=settings.AGENT_MAX_ITERATIONS,
            verbose=settings.AGENT_VERBOSE,
        )

    def get_or_create_session(self, user_id: str = None) -> dict:
        """
        Get existing session or create a new one.
        
        Args:
            user_id: Optional existing user ID
            
        Returns:
            User session dictionary
        """
        if user_id:
            existing = self.db_manager.get_user(user_id)
            if existing:
                return existing
        
        new_id = str(uuid.uuid4())
        return self.db_manager.create_user(new_id)

    def _build_chat_history(self, user_id: str) -> list:
        """
        Convert database history to LangChain message format.
        
        Args:
            user_id: User ID to fetch history for
            
        Returns:
            List of HumanMessage and AIMessage objects
        """
        history = self.db_manager.get_conversation_history(
            user_id, 
            limit=settings.HISTORY_LIMIT
        )
        messages = []
        for msg in history:
            if msg['role'] == 'user':
                messages.append(HumanMessage(content=msg['content']))
            else:
                messages.append(AIMessage(content=msg['content']))
        return messages

    def chat(self, user_id: str, user_message: str) -> dict:
        """
        Process a user message and return the bot's response.
        
        Args:
            user_id: User's session ID
            user_message: The user's input message
            
        Returns:
            Dictionary with response, phase, and collected fields
        """
        # Set tool context for this request
        set_tool_context(self.db_manager, user_id)
        
        # Get user state
        user = self.db_manager.get_user(user_id)
        if not user:
            user = self.db_manager.create_user(user_id)
        
        # Build chat history
        chat_history = self._build_chat_history(user_id)
        
        # Save user message to history
        self.db_manager.add_message(user_id, 'user', user_message)
        
        # Run the Agent with context
        response = self.agent_executor.invoke({
            "input": user_message,
            "chat_history": chat_history,
            "user_id": user_id,
            "phase": user.get('phase', 'qa'),
            "current_field": user.get('current_field') or 'Not started',
            "full_name": user.get('full_name') or 'Not provided',
            "age": user.get('age') or 'Not provided',
            "phone_number": user.get('phone_number') or 'Not provided',
            "postal_code": user.get('postal_code') or 'Not provided',
        })
        
        bot_response = response['output']
        
        # Save bot response to history
        self.db_manager.add_message(user_id, 'assistant', bot_response)
        
        # Get updated user state
        updated_user = self.db_manager.get_user(user_id)
        
        return {
            'response': bot_response,
            'phase': updated_user.get('phase', 'qa'),
            'data_collection_complete': updated_user.get('data_collection_complete', False),
            'collected_fields': {
                'full_name': updated_user.get('full_name'),
                'age': updated_user.get('age'),
                'phone_number': updated_user.get('phone_number'),
                'postal_code': updated_user.get('postal_code'),
            }
        }
    
    def get_greeting(self) -> str:
        """Get the initial greeting message."""
        return GREETING_MESSAGE

