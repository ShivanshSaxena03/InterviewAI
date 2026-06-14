import os
import asyncio
import random
from typing import Dict, Any, List, Tuple
from app.config import settings

class TranscriptionService:
    def __init__(self):
        self.openai_key = settings.OPENAI_API_KEY
        self.hf_token = settings.HUGGINGFACE_TOKEN
        
        # Realistic conversation templates for simulation/fallback
        self.tech_templates = {
            "Frontend Developer": [
                ("INTERVIEWER", "Hi {name}, welcome! Let's start. Can you tell me about React Hooks and why we use them?"),
                ("CANDIDATE", "Thank you! React Hooks, introduced in React 16.8, let us use state and other React features in functional components without writing a class. Some common hooks are useState, useEffect, and useContext. They make the code cleaner and easier to reuse logic."),
                ("INTERVIEWER", "Great. How does the virtual DOM work in React?"),
                ("CANDIDATE", "React creates an in-memory data structure cache, computes the differences, and then updates the browser's displayed DOM efficiently. This process is called reconciliation, and it prevents updating the entire DOM tree, which is slow."),
                ("INTERVIEWER", "Good explanation. What are the differences between server components and client components in Next.js 13+?"),
                ("CANDIDATE", "Server Components are rendered on the server, which reduces the Javascript bundle sent to the client, improving page load speed. Client Components are rendered in the browser and allow interactivity, like state and event listeners. By default in Next.js 13+ App Router, components are Server Components unless marked with 'use client'."),
                ("INTERVIEWER", "Perfect. Let's talk about styling. Do you prefer TailwindCSS or CSS Modules?"),
                ("CANDIDATE", "I really like TailwindCSS because it allows for rapid prototyping directly in the JSX using utility classes, and it optimizes production builds by purging unused classes. However, CSS Modules are also great for isolating styles and avoiding class clashes in large projects.")
            ],
            "Backend Developer": [
                ("INTERVIEWER", "Welcome {name}! Let's dive straight in. What is the difference between SQL and NoSQL databases, and when would you use which?"),
                ("CANDIDATE", "SQL databases are relational, table-based, and use structured query language. They are best for complex queries and transaction-heavy applications where ACID compliance is critical, like banking. NoSQL databases are non-relational, document-based, key-value, or graph. They scale horizontally and are excellent for unstructured data, high write throughput, and rapid development, like real-time analytics."),
                ("INTERVIEWER", "Excellent. Can you explain what horizontal scaling means compared to vertical scaling?"),
                ("CANDIDATE", "Vertical scaling means adding more power (CPU, RAM) to an existing server. Horizontal scaling means adding more servers to your pool of resources, distributing the load across them. Horizontal scaling is generally more redundant and scalable long-term, using load balancers like Nginx."),
                ("INTERVIEWER", "Perfect. How do you secure REST APIs?"),
                ("CANDIDATE", "To secure REST APIs, I use HTTPS for data in transit, implement OAuth2 or JWT for stateless authentication, validate all incoming inputs to prevent SQL injection or XSS, use rate-limiting to prevent DDoS, and maintain audit logs to track sensitive operations.")
            ],
            "AI Engineer": [
                ("INTERVIEWER", "Hi {name}, nice to meet you. Can you explain the difference between supervised and unsupervised learning?"),
                ("CANDIDATE", "Supervised learning uses labeled training data, meaning each training example is paired with its correct output label. Examples include classification and regression. Unsupervised learning deals with unlabeled data and tries to find hidden patterns or groupings, such as clustering or dimensionality reduction."),
                ("INTERVIEWER", "Great. What is overfitting and how do you prevent it in neural networks?"),
                ("CANDIDATE", "Overfitting occurs when a model learns the training data too well, including its noise, making it perform poorly on unseen data. To prevent it, we can use techniques like L1/L2 regularization, dropout, early stopping during training, or increasing the amount of training data through augmentation."),
                ("INTERVIEWER", "Excellent. How do transformers work in NLP?"),
                ("CANDIDATE", "Transformers rely on a self-attention mechanism to process sequence inputs in parallel rather than sequentially like RNNs. This attention mechanism allows the model to capture dependencies and relationships between words regardless of their distance in the sentence, making it highly effective for large language models.")
            ]
        }
        self.default_template = [
            ("INTERVIEWER", "Good morning. Can you introduce yourself and walk me through your background?"),
            ("CANDIDATE", "Yes, good morning. I am a software engineer with several years of experience building scalable applications. I specialize in full-stack web development and love working with teams to solve hard problems."),
            ("INTERVIEWER", "Excellent. Tell me about a challenging project you worked on recently."),
            ("CANDIDATE", "Recently I worked on a real-time analytics dashboard that was receiving thousands of events per second. We built a streaming pipeline using Redis and Node.js to aggregate the data before inserting it into PostgreSQL, which reduced our database write overhead by eighty percent.")
        ]

    async def transcribe_audio_chunk(self, audio_data: bytes, interview_id: str) -> Dict[str, Any]:
        """
        Transcribes a chunk of audio. In production, this saves the chunk and sends it to Whisper.
        Here we mock the real-time stream transcription by returning transcription details.
        """
        # If API key is available and real, we would call Whisper.
        # Otherwise, we simulate real-time incremental dialogue.
        await asyncio.sleep(0.5) # Simulate processing lag
        return {
            "text": "Simulated live transcript text segment...",
            "duration": 2.0
        }

    def get_simulated_segment(self, role: str, candidate_name: str, index: int) -> Tuple[str, str]:
        """
        Generates a segment of the simulated interview based on index and candidate's name.
        """
        template = self.tech_templates.get(role, self.default_template)
        if not template:
            template = self.default_template
            
        segment_index = index % len(template)
        speaker, text = template[segment_index]
        
        # Personalize text with candidate name if recruiter introduction
        text = text.format(name=candidate_name)
        
        return speaker, text

transcription_service = TranscriptionService()
