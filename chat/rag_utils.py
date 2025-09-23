import os
import re
import json
import hashlib
from typing import List, Dict, Any, Tuple
from django.conf import settings
from .models import Document, DocumentChunk
import openai
from openai import OpenAI
try:
    import numpy as np
except ImportError:
    # Fallback for environments without numpy
    class NumpyFallback:
        def array(self, x):
            return x
        def dot(self, a, b):
            return sum(x*y for x, y in zip(a, b))
        def linalg(self):
            return self
        class LinalgFallback:
            def norm(self, x):
                return sum(i*i for i in x) ** 0.5
        linalg = LinalgFallback()
    np = NumpyFallback()


class RAGProcessor:
    """RAG (Retrieval-Augmented Generation) processor for document handling"""

    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.chunk_size = getattr(settings, 'RAG_CHUNK_SIZE', 1000)
        self.chunk_overlap = getattr(settings, 'RAG_CHUNK_OVERLAP', 200)

    def process_document(self, document: Document) -> bool:
        """Process a document by chunking it and creating embeddings"""
        try:
            # Split document into chunks
            chunks = self._chunk_text(document.content)

            # Create embeddings for chunks
            embeddings = self._create_embeddings([chunk['content'] for chunk in chunks])

            # Save chunks to database
            for i, (chunk_data, embedding) in enumerate(zip(chunks, embeddings)):
                DocumentChunk.objects.create(
                    document=document,
                    content=chunk_data['content'],
                    chunk_index=i,
                    embedding=embedding
                )

            # Update document status
            document.is_processed = True
            document.chunk_count = len(chunks)
            document.save()

            return True

        except Exception as e:
            print(f"Error processing document {document.id}: {str(e)}")
            return False

    def _chunk_text(self, text: str) -> List[Dict[str, Any]]:
        """Split text into overlapping chunks"""
        # Clean and normalize text
        text = re.sub(r'\s+', ' ', text.strip())

        chunks = []
        start = 0
        chunk_index = 0

        while start < len(text):
            end = start + self.chunk_size

            if end >= len(text):
                # Last chunk
                chunk_text = text[start:]
            else:
                # Find a good breaking point
                chunk_text = text[start:end]
                last_period = chunk_text.rfind('.')
                last_newline = chunk_text.rfind('\n')

                if last_period > self.chunk_size * 0.7:
                    end = start + last_period + 1
                    chunk_text = text[start:end]
                elif last_newline > self.chunk_size * 0.7:
                    end = start + last_newline
                    chunk_text = text[start:end]

            chunks.append({
                'content': chunk_text.strip(),
                'start_pos': start,
                'end_pos': min(end, len(text)),
                'chunk_index': chunk_index
            })

            # Move start position with overlap
            start = max(start + 1, end - self.chunk_overlap)
            chunk_index += 1

        return chunks

    def _create_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Create embeddings for a list of texts using OpenAI"""
        try:
            # Batch requests to avoid rate limits
            batch_size = 10
            all_embeddings = []

            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]

                response = self.client.embeddings.create(
                    input=batch,
                    model="text-embedding-ada-002"
                )

                batch_embeddings = [data.embedding for data in response.data]
                all_embeddings.extend(batch_embeddings)

            return all_embeddings

        except Exception as e:
            print(f"Error creating embeddings: {str(e)}")
            # Return zero embeddings as fallback
            return [[0.0] * 1536 for _ in texts]

    def search_similar(self, query: str, document_id: str = None, limit: int = 5) -> List[Dict[str, Any]]:
        """Search for similar chunks using vector similarity"""
        try:
            # Create embedding for query
            query_embedding = self._create_embeddings([query])[0]

            # Get chunks to search
            if document_id:
                chunks = DocumentChunk.objects.filter(document_id=document_id)
            else:
                chunks = DocumentChunk.objects.filter(document__is_processed=True)

            # Calculate similarities
            results = []
            for chunk in chunks:
                if chunk.embedding:
                    similarity = self._cosine_similarity(query_embedding, chunk.embedding)
                    results.append({
                        'chunk': chunk,
                        'similarity': similarity,
                        'document': chunk.document
                    })

            # Sort by similarity and return top results
            results.sort(key=lambda x: x['similarity'], reverse=True)
            return results[:limit]

        except Exception as e:
            print(f"Error searching similar chunks: {str(e)}")
            return []

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
            v1 = np.array(vec1)
            v2 = np.array(vec2)
            return float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))
        except:
            return 0.0

    def get_relevant_context(self, query: str, max_tokens: int = 2000) -> str:
        """Get relevant context for a query"""
        similar_chunks = self.search_similar(query, limit=10)

        context_parts = []
        total_tokens = 0

        for result in similar_chunks:
            chunk_content = result['chunk'].content
            # Estimate tokens (rough approximation: 1 token ≈ 4 characters)
            estimated_tokens = len(chunk_content) // 4

            if total_tokens + estimated_tokens <= max_tokens:
                context_parts.append(f"From {result['document'].title}:\n{chunk_content}")
                total_tokens += estimated_tokens
            else:
                break

        return "\n\n".join(context_parts)


class ChatbotEngine:
    """Main chatbot engine with RAG capabilities"""

    def __init__(self):
        self.rag_processor = RAGProcessor()
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def generate_response(self, user_message: str, context: str = None) -> Dict[str, Any]:
        """Generate a response using OpenAI with optional RAG context"""
        try:
            # Get relevant context if not provided
            if not context:
                context = self.rag_processor.get_relevant_context(user_message)

            # Prepare messages for OpenAI
            messages = [
                {
                    "role": "system",
                    "content": """You are a helpful customer service chatbot with access to company documentation.
                    Use the provided context to answer questions accurately. If the context doesn't contain
                    relevant information, say so and offer to help with general inquiries."""
                }
            ]

            # Add context if available
            if context:
                messages.append({
                    "role": "system",
                    "content": f"Relevant context from company documents:\n{context}"
                })

            # Add user message
            messages.append({
                "role": "user",
                "content": user_message
            })

            # Generate response
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=500,
                temperature=0.7
            )

            assistant_message = response.choices[0].message.content

            return {
                'response': assistant_message,
                'context_used': context is not None,
                'context_length': len(context) if context else 0,
                'tokens_used': response.usage.total_tokens if response.usage else 0
            }

        except Exception as e:
            return {
                'response': f"I apologize, but I'm experiencing technical difficulties. Please try again later. Error: {str(e)}",
                'context_used': False,
                'context_length': 0,
                'tokens_used': 0
            }

    def process_chat_message(self, user_message: str, session_id: str = None) -> Dict[str, Any]:
        """Process a chat message and return response with metadata"""
        # Get relevant context
        context = self.rag_processor.get_relevant_context(user_message)

        # Generate response
        result = self.generate_response(user_message, context)

        # Add metadata
        result.update({
            'session_id': session_id,
            'user_message': user_message,
            'context_snippets': context[:500] + "..." if len(context) > 500 else context
        })

        return result
