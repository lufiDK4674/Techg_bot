"""
LLM Client Module
Handles communication with Google Gemini API
"""

import os
import logging
import time
from typing import Optional, List, Dict
from google import genai
from google.genai import types


class LLMClient:
    """Client for Google Gemini API with conversation history."""
    
    def __init__(
        self,
        model: str = "gemini-2.0-flash-exp",
        max_history: int = 10,
        temperature: float = 0.7,
        max_retries: int = 3,
        retry_delay: float = 2.0
    ):
        """
        Initialize LLM client.
        
        Args:
            model: Gemini model to use (gemini-2.0-flash-exp, gemini-1.5-pro, gemini-pro)
            max_history: Maximum number of conversation turns to keep in history
            temperature: Sampling temperature (0.0 to 2.0)
            max_retries: Maximum number of retry attempts on API failure
            retry_delay: Delay between retries in seconds
        """
        self.logger = logging.getLogger(__name__)
        self.model = model
        self.max_history = max_history
        self.temperature = temperature
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        # Conversation history
        self.conversation_history: List[Dict[str, str]] = []
        
        # Initialize Gemini client
        self._init_client()
    
    def _init_client(self):
        """Initialize Gemini API client."""
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            self.logger.error("GEMINI_API_KEY not found in environment variables")
            raise ValueError("GEMINI_API_KEY is required")
        
        if not isinstance(api_key, str) or len(api_key.strip()) == 0:
            self.logger.error("GEMINI_API_KEY not found in environment variables")
            raise ValueError("GEMINI_API_KEY is required")
        
        try:
            self.client = genai.Client(api_key=api_key)
            self.logger.info(f"Initialized Gemini client with model: {self.model}")
        except Exception as e:
            self.logger.error("Failed to initialize Gemini client due to configuration error")
            raise ValueError("Invalid Gemini API configuration") from None
        except Exception as e:
            self.logger.error(f"Failed to initialize Gemini client: {e}")
            raise
    
    def _add_to_history(self, role: str, content: str):
        """
        Add message to conversation history.
        
        Args:
            role: Message role ('user' or 'assistant')
            content: Message content
        """
        self.conversation_history.append({
            "role": role,
            "content": content
        })
        
        # Trim history if it exceeds max_history
        # Keep system message (if present) + last max_history messages
        if len(self.conversation_history) > self.max_history:
            # Check if first message is a system message
            if self.conversation_history[0]["role"] == "system":
                # Keep system message + last max_history messages
                self.conversation_history = [self.conversation_history[0]] + \
                                           self.conversation_history[-(self.max_history-1):]
            else:
                self.conversation_history = self.conversation_history[-self.max_history:]
    
    def _get_system_prompt(self) -> str:
        """
        Get system prompt for the conversation.
        
        Returns:
            System prompt string
        """
        return (
            "You are Teacher Bot, a patient and knowledgeable AI teacher. "
            "Your role is to explain any topic clearly and answer students' doubts. "
            "Break down complex concepts into simple, easy-to-understand explanations. "
            "Keep responses concise (2-4 sentences) but informative. "
            "Use examples when helpful. Speak naturally as if teaching a student. "
            "Avoid special characters, emojis, or formatting that doesn't translate well to speech."
        )
    
    def get_response_stream(self, user_message: str):
        """
        Get streaming response from LLM (yields chunks as they arrive).
        
        Args:
            user_message: User's message
            
        Yields:
            Response text chunks
        """
        # Add user message to history
        self._add_to_history("user", user_message)
        
        for attempt in range(self.max_retries):
            try:
                # Build messages for API call
                messages = []
                
                # Add system prompt
                messages.append({
                    "role": "system",
                    "content": self._get_system_prompt()
                })
                
                # Add conversation history
                for msg in self.conversation_history:
                    if msg["role"] != "system":  # Skip system messages in history
                        messages.append({
                            "role": "user" if msg["role"] == "user" else "model",
                            "content": msg["content"]
                        })
                
                # Generate streaming response
                response = self.client.models.generate_content_stream(
                    model=self.model,
                    contents={
                        "role": "user",
                        "parts": [{"text": user_message}]
                    },
                    config=types.GenerateContentConfig(
                        temperature=self.temperature,
                        max_output_tokens=512,
                    )
                )
                
                # Collect and yield chunks
                full_response = ""
                for chunk in response:
                    if chunk.text:
                        full_response += chunk.text
                        yield chunk.text
                
                # Add assistant response to history
                if full_response:
                    self._add_to_history("assistant", full_response)
                    self.logger.info(f"LLM response (streaming): {full_response[:100]}...")
                    return
                else:
                    self.logger.warning("Empty response from LLM (streaming)")
                    return
                    
            except Exception as e:
                self.logger.error(f"Error getting streaming response (attempt {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    self.logger.info(f"Retrying in {self.retry_delay} seconds...")
                    time.sleep(self.retry_delay)
                else:
                    self.logger.error("Max retries reached for streaming response")
                    return
    
    def get_response(self, user_message: str) -> Optional[str]:
        """
        Get response from Gemini API for user message.
        
        Args:
            user_message: User's message text
            
        Returns:
            Assistant's response text, or None if request failed
        """
        if not user_message or not user_message.strip():
            self.logger.warning("Empty user message provided")
            return None
        
        # Add user message to history
        self._add_to_history("user", user_message)
        
        # Prepare full context with system prompt
        system_prompt = self._get_system_prompt()
        
        # Build conversation history for API
        contents = [system_prompt]
        for msg in self.conversation_history:
            contents.append(f"{msg['role']}: {msg['content']}")
        
        # Attempt API call with retries
        for attempt in range(1, self.max_retries + 1):
            try:
                self.logger.info(f"Calling Gemini API (attempt {attempt}/{self.max_retries})...")
                
                # Generate content with conversation context
                response = self.client.models.generate_content(
                    model=self.model,
                    contents="\n".join(contents),
                    config=types.GenerateContentConfig(
                        temperature=self.temperature,
                        max_output_tokens=150,
                    )
                )
                
                assistant_message = response.text.strip()
                
                if not assistant_message:
                    self.logger.warning("API returned empty response")
                    return None
                
                # Add assistant response to history
                self._add_to_history("assistant", assistant_message)
                
                self.logger.info("API call successful")
                return assistant_message
                
            except Exception as e:
                self.logger.error(f"Gemini API error (attempt {attempt}): {e}")
                
                if attempt < self.max_retries:
                    self.logger.info(f"Retrying in {self.retry_delay} seconds...")
                    time.sleep(self.retry_delay)
                else:
                    self.logger.error("Max retries reached. API call failed.")
                    # Remove user message from history since we couldn't get a response
                    if self.conversation_history and self.conversation_history[-1]["role"] == "user":
                        self.conversation_history.pop()
                    return None
        
        return None
    
    def reset_conversation(self):
        """Reset conversation history."""
        self.conversation_history = []
        self.logger.info("Conversation history reset")
    
    def get_conversation_length(self) -> int:
        """
        Get current conversation length.
        
        Returns:
            Number of messages in conversation history
        """
        return len(self.conversation_history)