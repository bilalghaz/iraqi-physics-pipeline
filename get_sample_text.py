#!/usr/bin/env python3
"""Get sample text from OCR while it's running"""

import sys
import json
from pathlib import Path
import base64
from PIL import Image
import io
import fitz

sys.path.append(str(Path(__file__).parent / "src"))
from openrouter_client import OpenRouterClient

def get_sample_from_page(pdf_path: str, page_num: int = 3):
    """Extract sample text from a specific page"""

    doc = fitz.open(pdf_path)
    page = doc[page_num - 1]  # 0-indexed

    # Get page as image
    pix = page.get_pixmap(dpi=300)
    img_data = pix.tobytes("png")

    # Convert to base64
    img_base64 = base64.b64encode(img_data).decode()
    data_url = f"data:image/png;base64,{img_base64}"

    doc.close()

    # Use OpenRouter to extract text
    client = OpenRouterClient()

    prompt = """Extract the Arabic text from this Iraqi physics textbook page.
Return ONLY the Arabic text content, preserving the RTL direction.
Include any formulas you see."""

    result = client.vision_complete(
        prompt,
        data_url,
        max_tokens=2048,
        model="anthropic/claude-3.5-sonnet"
    )

    return result.get('text', 'No text extracted')

if __name__ == "__main__":
    print("\n📄 Extracting sample Arabic text from page 3...")
    print("=" * 60)

    sample = get_sample_from_page("data/raw/physics.pdf", 3)
    print(sample)
    print("=" * 60)
    print(f"\nTotal characters: {len(sample)}")