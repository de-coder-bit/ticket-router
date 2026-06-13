"""
ChromaDB client for vector storage and similarity search
Stores ticket embeddings for finding similar past tickets
"""
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime

# Try to import chromadb, fall back to in-memory if not available
try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False
    print("Warning: chromadb not installed. Using in-memory fallback.")

# In-memory fallback storage
IN_MEMORY_TICKETS = []

class ChromaTicketStore:
    """ChromaDB client for ticket storage and retrieval"""
    
    def __init__(self, persist_directory: str = "./chroma_db"):
        """
        Initialize ChromaDB client
        
        Args:
            persist_directory: Directory to persist ChromaDB data
        """
        self.persist_directory = persist_directory
        self.collection_name = "tickets"
        self.client = None
        self.collection = None
        
        if CHROMA_AVAILABLE:
            self._initialize_chromadb()
        else:
            print("Running in fallback mode without ChromaDB")
    
    def _initialize_chromadb(self):
        """Initialize ChromaDB client and collection"""
        try:
            self.client = chromadb.Client(Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory=self.persist_directory,
                anonymized_telemetry=False
            ))
            
            # Create or get collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            print(f"✅ ChromaDB initialized: {self.persist_directory}")
        except Exception as e:
            print(f"⚠️ ChromaDB initialization failed: {e}")
            self.client = None
            self.collection = None
    
    def store_ticket(
        self,
        ticket_id: str,
        title: str,
        description: str,
        classification: str,
        priority: str,
        sentiment: str,
        resolution: Optional[str] = None,
        embedding: Optional[List[float]] = None
    ) -> str:
        """
        Store a ticket in the vector database
        
        Args:
            ticket_id: Unique ticket identifier
            title: Ticket title
            description: Ticket description
            classification: Ticket classification
            priority: Ticket priority
            sentiment: Ticket sentiment
            resolution: Resolution (if solved)
            embedding: Optional pre-computed embedding
        
        Returns:
            Ticket ID
        """
        # Prepare text for search
        search_text = f"{title} {description} {classification} {priority}"
        
        # Create metadata
        metadata = {
            "ticket_id": ticket_id,
            "title": title[:100],
            "classification": classification,
            "priority": priority,
            "sentiment": sentiment,
            "timestamp": datetime.now().isoformat(),
            "resolved": bool(resolution)
        }
        
        if resolution:
            metadata["resolution"] = resolution[:200]
        
        # Store in ChromaDB if available
        if self.collection:
            try:
                self.collection.add(
                    documents=[search_text],
                    metadatas=[metadata],
                    ids=[ticket_id]
                )
                print(f"✅ Ticket {ticket_id} stored in ChromaDB")
            except Exception as e:
                print(f"⚠️ Failed to store in ChromaDB: {e}")
                self._store_in_memory(ticket_id, search_text, metadata)
        else:
            self._store_in_memory(ticket_id, search_text, metadata)
        
        return ticket_id
    
    def _store_in_memory(self, ticket_id: str, text: str, metadata: Dict):
        """Fallback in-memory storage"""
        IN_MEMORY_TICKETS.append({
            "id": ticket_id,
            "text": text,
            "metadata": metadata
        })
        print(f"📝 Ticket {ticket_id} stored in memory (fallback)")
    
    def find_similar_tickets(
        self,
        query_text: str,
        n_results: int = 5,
        classification_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Find similar tickets using vector search
        
        Args:
            query_text: Text to search for
            n_results: Number of results to return
            classification_filter: Optional filter by classification
        
        Returns:
            List of similar tickets
        """
        results = []
        
        # Use ChromaDB if available
        if self.collection:
            try:
                # Prepare filter
                where_filter = None
                if classification_filter:
                    where_filter = {"classification": classification_filter}
                
                # Query
                query_results = self.collection.query(
                    query_texts=[query_text],
                    n_results=n_results,
                    where=where_filter
                )
                
                # Format results
                if query_results and query_results['ids']:
                    for i, ticket_id in enumerate(query_results['ids'][0]):
                        results.append({
                            "ticket_id": ticket_id,
                            "similarity_score": 1 - query_results['distances'][0][i] if query_results.get('distances') else 0.5,
                            "title": query_results['metadatas'][0][i].get('title', ''),
                            "classification": query_results['metadatas'][0][i].get('classification', ''),
                            "priority": query_results['metadatas'][0][i].get('priority', ''),
                            "resolution": query_results['metadatas'][0][i].get('resolution', ''),
                            "timestamp": query_results['metadatas'][0][i].get('timestamp', '')
                        })
            except Exception as e:
                print(f"⚠️ ChromaDB query failed: {e}")
                results = self._search_in_memory(query_text, n_results)
        else:
            results = self._search_in_memory(query_text, n_results)
        
        return results
    
    def _search_in_memory(self, query_text: str, n_results: int) -> List[Dict]:
        """Simple keyword search fallback"""
        query_words = set(query_text.lower().split())
        scored_results = []
        
        for ticket in IN_MEMORY_TICKETS:
            text_words = set(ticket['text'].lower().split())
            common_words = query_words.intersection(text_words)
            score = len(common_words) / max(len(query_words), 1)
            
            scored_results.append({
                "ticket_id": ticket['id'],
                "similarity_score": score,
                **ticket['metadata']
            })
        
        # Sort by score and return top N
        scored_results.sort(key=lambda x: x['similarity_score'], reverse=True)
        return scored_results[:n_results]
    
    def get_ticket_by_id(self, ticket_id: str) -> Optional[Dict]:
        """Retrieve a specific ticket by ID"""
        if self.collection:
            try:
                result = self.collection.get(ids=[ticket_id])
                if result and result['metadatas']:
                    return {
                        "ticket_id": ticket_id,
                        **result['metadatas'][0]
                    }
            except Exception:
                pass
        
        # Search in memory
        for ticket in IN_MEMORY_TICKETS:
            if ticket['id'] == ticket_id:
                return {"ticket_id": ticket_id, **ticket['metadata']}
        
        return None
    
    def update_ticket_resolution(self, ticket_id: str, resolution: str):
        """Update ticket with resolution"""
        if self.collection:
            try:
                # Get existing metadata
                result = self.collection.get(ids=[ticket_id])
                if result and result['metadatas']:
                    metadata = result['metadatas'][0]
                    metadata['resolution'] = resolution
                    metadata['resolved'] = True
                    
                    # Update
                    self.collection.update(
                        ids=[ticket_id],
                        metadatas=[metadata]
                    )
                    return True
            except Exception:
                pass
        
        # Update in memory
        for ticket in IN_MEMORY_TICKETS:
            if ticket['id'] == ticket_id:
                ticket['metadata']['resolution'] = resolution
                ticket['metadata']['resolved'] = True
                return True
        
        return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        stats = {
            "chromadb_available": CHROMA_AVAILABLE and self.collection is not None,
            "total_tickets": len(IN_MEMORY_TICKETS)
        }
        
        if self.collection:
            try:
                count = self.collection.count()
                stats["chromadb_ticket_count"] = count
            except Exception:
                stats["chromadb_ticket_count"] = 0
        
        return stats
    
    def clear_all_tickets(self):
        """Clear all tickets (for testing)"""
        IN_MEMORY_TICKETS.clear()
        
        if self.collection:
            try:
                # Get all IDs and delete
                all_ids = self.collection.get()['ids']
                if all_ids:
                    self.collection.delete(ids=all_ids)
            except Exception:
                pass

# Global instance
_ticket_store = None

def get_ticket_store() -> ChromaTicketStore:
    """Get or create global ticket store instance"""
    global _ticket_store
    if _ticket_store is None:
        _ticket_store = ChromaTicketStore()
    return _ticket_store

# Convenience functions
def store_ticket(ticket_id: str, title: str, description: str, classification: str, priority: str, sentiment: str):
    """Convenience function to store a ticket"""
    store = get_ticket_store()
    return store.store_ticket(ticket_id, title, description, classification, priority, sentiment)

def find_similar(query_text: str, n_results: int = 5):
    """Convenience function to find similar tickets"""
    store = get_ticket_store()
    return store.find_similar_tickets(query_text, n_results)

def get_stats():
    """Get database statistics"""
    store = get_ticket_store()
    return store.get_statistics()