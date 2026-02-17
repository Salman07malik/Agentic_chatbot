# chatbot/tools.py
"""
LangChain tools for the Bling Recruitment Chatbot.
These are the "hands" of the bot - actions it can take.
"""

from langchain.tools import tool
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from database.manager import DatabaseManager

# Global references for tools to access (set by core.py)
_db_manager: "DatabaseManager | None" = None
_current_user_id: str | None = None


def set_tool_context(db_manager: "DatabaseManager", user_id: str) -> None:
    """Set the global context for tools to use."""
    global _db_manager, _current_user_id
    _db_manager = db_manager
    _current_user_id = user_id


def get_db_manager() -> "DatabaseManager":
    """Get the database manager, raising if not set."""
    if _db_manager is None:
        raise RuntimeError("Database manager not initialized")
    return _db_manager


def get_current_user_id() -> str:
    """Get current user ID, raising if not set."""
    if _current_user_id is None:
        raise RuntimeError("No active user session")
    return _current_user_id


@tool
def search_company_info(query: str) -> str:
    """
    Search the company knowledge base (Bling) for information about company policies,
    benefits, roles, compensation, work culture, etc.
    Use this tool when user asks ANY question about the company.
    Returns relevant information from the knowledge base.
    """
    # This is a placeholder - the actual retriever tool replaces this
    return "Tool not configured"


@tool
def save_user_detail(field: str, value: str) -> str:
    """
    Saves a user detail after validation. Call this when user provides their information.
    
    Args:
        field: One of 'full_name', 'age', 'phone_number', 'postal_code'
        value: The value provided by the user
    
    Returns:
        Success message or validation error
    """
    from schemas.validators import validate_field
    
    try:
        user_id = get_current_user_id()
        db_manager = get_db_manager()
    except RuntimeError as e:
        return f"Error: {str(e)}"
    
    # ===== PYDANTIC VALIDATION =====
    is_valid, result, error_type = validate_field(field, value)
    
    if not is_valid:
        if error_type == "unknown_field":
            return f"❌ ERROR: {result}"
        # Validation error - provide helpful message for the LLM
        field_hints = {
            'full_name': "Please ask user to provide their complete name.",
            'age': "Please ask user to provide a valid age.",
            'phone_number': "Please ask user to provide a valid 10-digit phone number.",
            'postal_code': "Please ask user to provide a valid 6-digit postal code.",
        }
        hint = field_hints.get(field, "Please ask user to provide valid information.")
        return f"❌ VALIDATION_ERROR: {result}. {hint}"
    
    # Validation passed - use the normalized value
    validated_value = result
    
    # ===== SAVE TO DATABASE =====
    try:
        db_manager.update_user(user_id, **{field: validated_value})
        
        # Check what's next
        user = db_manager.get_user(user_id)
        fields_order = ['full_name', 'age', 'phone_number', 'postal_code']
        
        # Find next empty field
        next_field = None
        for f in fields_order:
            if not user.get(f):
                next_field = f
                break
        
        if next_field:
            db_manager.update_user(user_id, current_field=next_field)
            return f"✅ SAVED: {field} = {validated_value}. NEXT_FIELD: {next_field}"
        else:
            # All fields collected!
            db_manager.update_user(
                user_id, 
                phase='complete',
                current_field=None,
                data_collection_complete=True
            )
            return f"✅ SAVED: {field} = {validated_value}. ALL_COMPLETE: All information collected successfully!"
            
    except Exception as e:
        return f"Database Error: {str(e)}"


@tool  
def start_data_collection() -> str:
    """
    Call this tool when user indicates they are ready to proceed with the application/registration.
    This transitions from Q&A phase to data collection phase.
    Signs that user is ready: "no more questions", "let's proceed", "start application", "I'm ready", etc.
    """
    try:
        user_id = get_current_user_id()
        db_manager = get_db_manager()
    except RuntimeError as e:
        return f"Error: {str(e)}"
    
    try:
        db_manager.update_user(
            user_id,
            phase='data_collection',
            current_field='full_name'
        )
        return "PHASE_CHANGED: Now in data_collection phase. START_WITH: full_name"
    except Exception as e:
        return f"Error: {str(e)}"


# List of tools to be used by the agent (retriever tool added dynamically)
def get_base_tools() -> list:
    """Get the base tools (without RAG retriever)."""
    return [save_user_detail, start_data_collection]

