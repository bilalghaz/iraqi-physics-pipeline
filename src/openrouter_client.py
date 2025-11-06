"""
OpenRouter Client for Universal LLM Access
Supports Claude, GPT-4, and other models through OpenRouter
"""

import os
from typing import Dict, List, Optional, Any
import httpx
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class OpenRouterClient:
    """
    Universal LLM client using OpenRouter
    Works with Claude, GPT-4, Gemini, and 100+ other models
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize OpenRouter client

        Args:
            api_key: OpenRouter API key (or set OPENROUTER_API_KEY env var)
        """
        self.api_key = api_key or os.getenv('OPENROUTER_API_KEY')
        self.base_url = os.getenv('OPENROUTER_BASE_URL', 'https://openrouter.ai/api/v1')

        if not self.api_key:
            raise ValueError(
                "OpenRouter API key not found. "
                "Set OPENROUTER_API_KEY environment variable or pass api_key parameter."
            )

        self.client = httpx.Client(
            base_url=self.base_url,
            headers={
                'Authorization': f'Bearer {self.api_key}',
                'HTTP-Referer': 'https://github.com/iraqi-physics-pipeline',
                'X-Title': 'Iraqi Physics OCR Pipeline'
            },
            timeout=120.0
        )

    def complete(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        system: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate completion using OpenRouter

        Args:
            prompt: User prompt
            model: Model to use (default: from env OPENROUTER_MODEL_GENERAL)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0-2)
            system: System prompt

        Returns:
            Dictionary with 'text' and 'usage' fields
        """
        model = model or os.getenv('OPENROUTER_MODEL_GENERAL', 'anthropic/claude-3.5-sonnet')

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        response = self.client.post('/chat/completions', json=payload)
        response.raise_for_status()

        data = response.json()

        return {
            'text': data['choices'][0]['message']['content'],
            'usage': data.get('usage', {}),
            'model': data.get('model', model)
        }

    def vision_complete(
        self,
        prompt: str,
        image_url: str,
        model: Optional[str] = None,
        max_tokens: int = 4096
    ) -> Dict[str, Any]:
        """
        Generate completion with vision (image analysis)

        Args:
            prompt: User prompt
            image_url: URL or base64 data URI of image
            model: Vision model to use
            max_tokens: Maximum tokens to generate

        Returns:
            Dictionary with 'text' and 'usage' fields
        """
        model = model or os.getenv('OPENROUTER_MODEL_OCR', 'anthropic/claude-3.5-sonnet')

        messages = [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": image_url
                    }
                }
            ]
        }]

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens
        }

        response = self.client.post('/chat/completions', json=payload)
        response.raise_for_status()

        data = response.json()

        return {
            'text': data['choices'][0]['message']['content'],
            'usage': data.get('usage', {}),
            'model': data.get('model', model)
        }

    def get_embedding(
        self,
        text: str,
        model: Optional[str] = None
    ) -> List[float]:
        """
        Get embedding vector for text

        Args:
            text: Text to embed
            model: Embedding model to use

        Returns:
            List of floats (embedding vector)
        """
        model = model or os.getenv(
            'OPENROUTER_MODEL_EMBEDDING',
            'openai/text-embedding-3-large'
        )

        payload = {
            "model": model,
            "input": text
        }

        response = self.client.post('/embeddings', json=payload)
        response.raise_for_status()

        data = response.json()
        return data['data'][0]['embedding']

    def list_models(self) -> List[Dict]:
        """
        List all available models on OpenRouter

        Returns:
            List of model dictionaries
        """
        response = self.client.get('/models')
        response.raise_for_status()
        return response.json()['data']

    def close(self):
        """Close HTTP client"""
        self.client.close()

    def __enter__(self):
        """Context manager support"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager cleanup"""
        self.close()


# Convenience functions for quick access
def openrouter_complete(prompt: str, **kwargs) -> str:
    """
    Quick completion function

    Example:
        response = openrouter_complete("Explain Newton's laws in Arabic")
    """
    with OpenRouterClient() as client:
        result = client.complete(prompt, **kwargs)
        return result['text']


def openrouter_vision(prompt: str, image_url: str, **kwargs) -> str:
    """
    Quick vision completion function

    Example:
        response = openrouter_vision(
            "Extract text from this physics page",
            "data:image/png;base64,..."
        )
    """
    with OpenRouterClient() as client:
        result = client.vision_complete(prompt, image_url, **kwargs)
        return result['text']


def openrouter_embed(text: str, **kwargs) -> List[float]:
    """
    Quick embedding function

    Example:
        embedding = openrouter_embed("قانون نيوتن الأول")
    """
    with OpenRouterClient() as client:
        return client.get_embedding(text, **kwargs)


# Example usage and testing
if __name__ == "__main__":
    import base64
    from PIL import Image
    import io

    print("Testing OpenRouter Client...")

    # Test 1: Simple completion
    try:
        with OpenRouterClient() as client:
            result = client.complete(
                "Explain Ohm's Law in one sentence in Arabic.",
                max_tokens=100
            )
            print(f"\n✓ Text completion works:")
            print(f"  {result['text']}")
            print(f"  Model: {result['model']}")
    except Exception as e:
        print(f"\n✗ Text completion failed: {e}")

    # Test 2: List available models
    try:
        with OpenRouterClient() as client:
            models = client.list_models()
            print(f"\n✓ Found {len(models)} available models")
            print("  Sample models:")
            for model in models[:3]:
                print(f"    - {model.get('id', 'unknown')}")
    except Exception as e:
        print(f"\n✗ Model listing failed: {e}")

    # Test 3: Embeddings
    try:
        embedding = openrouter_embed("قانون نيوتن الأول")
        print(f"\n✓ Embedding works:")
        print(f"  Dimension: {len(embedding)}")
        print(f"  First 5 values: {embedding[:5]}")
    except Exception as e:
        print(f"\n✗ Embedding failed: {e}")

    print("\n" + "="*50)
    print("OpenRouter client is ready for OCR pipeline!")
    print("="*50)