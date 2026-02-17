# chatbot/rag.py
"""
RAG (Retrieval-Augmented Generation) setup for the Bling Recruitment Chatbot.
Handles knowledge base loading and retriever creation.
"""

import os
from typing import Optional

from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain.tools.retriever import create_retriever_tool
from langchain.tools import BaseTool


def create_retriever_from_knowledge_base(
    kb_path: str,
    openai_api_key: str,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
    retriever_k: int = 5,
) -> Optional[BaseTool]:
    """
    Create a retriever tool from a text knowledge base file.
    
    Args:
        kb_path: Path to the knowledge base text file
        openai_api_key: OpenAI API key for embeddings
        chunk_size: Size of text chunks for splitting
        chunk_overlap: Overlap between chunks
        retriever_k: Number of documents to retrieve
        
    Returns:
        A LangChain retriever tool, or None if KB file not found
    """
    if not os.path.exists(kb_path):
        print(f"⚠️ Knowledge base not found: {kb_path}")
        return None
    
    print(f"📚 Loading knowledge base: {kb_path}")
    
    # Load and split documents
    loader = TextLoader(kb_path, encoding="utf-8")
    raw_docs = loader.load()
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, 
        chunk_overlap=chunk_overlap
    )
    docs = text_splitter.split_documents(raw_docs)
    print(f"📚 Loaded {len(docs)} document chunks")
    
    # Create vector store
    embeddings = OpenAIEmbeddings(openai_api_key=openai_api_key)
    vector_store = FAISS.from_documents(docs, embeddings)
    
    # Create retriever
    retriever = vector_store.as_retriever(search_kwargs={"k": retriever_k})
    
    # Create and return the retriever tool
    retriever_tool = create_retriever_tool(
        retriever,
        "search_company_info",
        """Search the Bling company knowledge base for information about:
        - Company overview and mission
        - Job roles and responsibilities  
        - Compensation and earnings
        - Benefits and perks
        - Work policies and requirements
        - Training and support
        Use this tool to answer ANY question about Bling."""
    )
    
    return retriever_tool

