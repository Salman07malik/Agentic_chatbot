# chatbot/agent.py
"""
LangChain agent setup for the Bling Recruitment Chatbot.
Creates and configures the agent executor.
"""

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain.tools import BaseTool

from chatbot.prompt import SYSTEM_PROMPT


def create_agent_executor(
    llm: ChatOpenAI,
    tools: list[BaseTool],
    max_iterations: int = 5,
    verbose: bool = True,
) -> AgentExecutor:
    """
    Create the LangChain agent executor with the given LLM and tools.
    
    Args:
        llm: The ChatOpenAI LLM instance
        tools: List of tools available to the agent
        max_iterations: Maximum number of agent iterations
        verbose: Whether to print verbose output
        
    Returns:
        Configured AgentExecutor
    """
    # Create prompt template with chat history support
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])
    
    # Create the agent
    agent = create_openai_tools_agent(llm, tools, prompt)
    
    # Create and return the executor
    return AgentExecutor(
        agent=agent, 
        tools=tools, 
        verbose=verbose,
        max_iterations=max_iterations
    )


def create_llm(
    openai_api_key: str,
    model: str = "gpt-4o-mini",
    temperature: float = 0.3,
) -> ChatOpenAI:
    """
    Create the ChatOpenAI LLM instance.
    
    Args:
        openai_api_key: OpenAI API key
        model: Model name to use
        temperature: Temperature for response generation
        
    Returns:
        Configured ChatOpenAI instance
    """
    return ChatOpenAI(
        model=model,
        temperature=temperature,
        openai_api_key=openai_api_key
    )

