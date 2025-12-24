"""RAG (Retrieval Augmented Generation) service for general knowledge retrieval."""
import os
import json
from typing import List, Dict, Optional
from pathlib import Path

# Make chromadb optional - catch import errors gracefully
try:
    import chromadb  # type: ignore
    from chromadb.config import Settings  # type: ignore
    CHROMADB_AVAILABLE = True
except (ImportError, Exception) as e:
    CHROMADB_AVAILABLE = False
    chromadb = None  # type: ignore
    Settings = None  # type: ignore
    # Don't print here - will be handled in initialization

# Make sentence_transformers optional - ChromaDB handles embeddings internally
# Catch all exceptions since there can be various import errors (encoding, path issues, etc.)
try:
    from sentence_transformers import SentenceTransformer  # type: ignore
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except (ImportError, Exception) as e:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None  # type: ignore
    # Don't print here - will be handled in initialization


class RAGService:
    """RAG service using ChromaDB for vector storage and retrieval."""
    
    def __init__(self, persist_directory: str = "rag_db"):
        """Initialize RAG service.
        
        Args:
            persist_directory: Directory to persist the vector database
        """
        self.persist_directory = persist_directory
        self.embedding_model = None
        self.client = None
        self.collection = None
        
        # Check if chromadb is available
        if not CHROMADB_AVAILABLE:
            print("Warning: chromadb is not available. RAG functionality will be disabled.")
            print("The chatbot will still work but without RAG retrieval.")
            return
        
        try:
            Path(persist_directory).mkdir(exist_ok=True)
            
            # Initialize ChromaDB client
            self.client = chromadb.PersistentClient(
                path=persist_directory,
                settings=Settings(anonymized_telemetry=False)
            )
            
            # Initialize embedding model (optional - ChromaDB can handle embeddings)
            if SENTENCE_TRANSFORMERS_AVAILABLE:
                try:
                    self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                except Exception as e:
                    print(f"Warning: Could not load embedding model: {e}")
                    print("Note: ChromaDB will use its default embeddings")
                    self.embedding_model = None
            else:
                self.embedding_model = None
                print("Note: sentence-transformers not available. ChromaDB will use its default embeddings.")
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name="knowledge_base",
                metadata={"hnsw:space": "cosine"}
            )
            
            # Initialize with default knowledge if collection is empty
            if self.collection.count() == 0:
                self._initialize_default_knowledge()
        except Exception as e:
            print(f"Warning: Could not initialize RAG service: {e}")
            print("RAG functionality will be disabled. The chatbot will still work but without RAG retrieval.")
    
    def _initialize_default_knowledge(self):
        """Initialize the knowledge base with default general knowledge."""
        if not self.collection:
            return
            
        default_knowledge = [
            {
                "text": "XYZ is a company that sells computer products including monitors, printers, and computer accessories. We provide high-quality products and excellent customer service.",
                "metadata": {"source": "company_info", "category": "general"}
            },
            {
                "text": "Our products include computer monitors in various sizes, printers for home and office use, and various computer accessories like keyboards, mice, and cables.",
                "metadata": {"source": "products", "category": "products"}
            },
            {
                "text": "For order inquiries, you can check your order status, track shipments, and view order history. We support various payment methods and shipping options.",
                "metadata": {"source": "orders", "category": "orders"}
            },
            {
                "text": "Our technical support team can help with product setup, troubleshooting, warranty information, and repairs. Contact us for any technical issues.",
                "metadata": {"source": "support", "category": "support"}
            },
            {
                "text": "Customer authentication is required to access personalized information. You need to provide your email and PIN to access your account details.",
                "metadata": {"source": "authentication", "category": "general"}
            }
        ]
        
        # Add default knowledge to collection
        texts = [item["text"] for item in default_knowledge]
        metadatas = [item["metadata"] for item in default_knowledge]
        ids = [f"default_{i}" for i in range(len(default_knowledge))]
        
        try:
            self.collection.add(
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
        except Exception as e:
            print(f"Error initializing default knowledge: {e}")
    
    def add_knowledge(self, text: str, metadata: Optional[Dict] = None):
        """Add a piece of knowledge to the database.
        
        Args:
            text: Text content to add
            metadata: Optional metadata dictionary
        """
        if not text or not text.strip() or not self.collection:
            return
        
        try:
            metadata = metadata or {}
            # Generate a unique ID
            count = self.collection.count()
            doc_id = f"doc_{count}"
            
            self.collection.add(
                documents=[text],
                metadatas=[metadata],
                ids=[doc_id]
            )
        except Exception as e:
            print(f"Error adding knowledge to RAG database: {e}")
    
    def search(self, query: str, n_results: int = 3) -> List[Dict]:
        """Search the knowledge base for relevant information.
        
        Args:
            query: Search query
            n_results: Number of results to return
            
        Returns:
            List of dictionaries with 'text', 'metadata', and 'distance' keys
        """
        if not query or not query.strip():
            return []
        
        if not self.collection:
            return []
        
        try:
            collection_count = self.collection.count()
            if collection_count == 0:
                return []
            
            results = self.collection.query(
                query_texts=[query],
                n_results=min(n_results, collection_count)
            )
            
            # Format results
            formatted_results = []
            if results.get('documents') and len(results['documents'][0]) > 0:
                for i in range(len(results['documents'][0])):
                    formatted_results.append({
                        'text': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i] if results.get('metadatas') and results['metadatas'][0] else {},
                        'distance': results['distances'][0][i] if results.get('distances') and results['distances'][0] else 0.0
                    })
            
            return formatted_results
        except Exception as e:
            print(f"Error searching RAG database: {e}")
            return []
    
    def get_relevant_context(self, query: str, max_results: int = 3) -> str:
        """Get relevant context from RAG database as a formatted string.
        
        Args:
            query: Search query
            max_results: Maximum number of results to include
            
        Returns:
            Formatted context string
        """
        results = self.search(query, n_results=max_results)
        
        if not results:
            return ""
        
        # Filter results by relevance (distance threshold)
        relevant_results = [r for r in results if r.get('distance', 1.0) < 0.8]
        
        if not relevant_results:
            return ""
        
        context_parts = []
        for i, result in enumerate(relevant_results, 1):
            context_parts.append(f"[Knowledge {i}]: {result['text']}")
        
        return "\n\n".join(context_parts)
    
    def clear_database(self):
        """Clear all knowledge from the database."""
        if not self.client or not self.collection:
            return
        
        try:
            self.client.delete_collection(name="knowledge_base")
            self.collection = self.client.get_or_create_collection(
                name="knowledge_base",
                metadata={"hnsw:space": "cosine"}
            )
            self._initialize_default_knowledge()
        except Exception as e:
            print(f"Error clearing RAG database: {e}")

