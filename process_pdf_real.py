#!/usr/bin/env python3
"""
REAL OCR Pipeline - Actually Extract Arabic Text from PDF
This version does real processing, not mock data
"""

import sys
import json
from pathlib import Path
from typing import Dict, List
import fitz  # PyMuPDF
from PIL import Image
import io
import numpy as np
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from datetime import datetime

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from layer0_id_system import IDGenerator, VersionManager
from openrouter_client import OpenRouterClient

console = Console()


def extract_pdf_pages(pdf_path: str) -> List[Dict]:
    """Extract all pages from PDF with images"""
    console.print(f"[cyan]📄 Opening PDF: {pdf_path}[/cyan]")

    doc = fitz.open(pdf_path)
    pages = []

    for page_num in range(len(doc)):
        page = doc[page_num]

        # Get page as image
        pix = page.get_pixmap(dpi=300)
        img_data = pix.tobytes("png")

        # Convert to PIL Image
        img = Image.open(io.BytesIO(img_data))

        # Get text layer if exists
        text_layer = page.get_text()

        # Generate page ID
        page_id = IDGenerator.create_page_id(
            img_data,
            page_num + 1,
            "doc_placeholder"
        )

        pages.append({
            'page_num': page_num + 1,
            'page_id': str(page_id),
            'image': img,
            'text_layer': text_layer.strip() if text_layer else "",
            'width': pix.width,
            'height': pix.height,
            'has_text': bool(text_layer.strip())
        })

    doc.close()
    console.print(f"[green]✓ Extracted {len(pages)} pages[/green]")
    return pages


def ocr_with_claude_vision(image: Image.Image, page_num: int) -> Dict:
    """Use Claude Vision (VLM) for high-quality OCR - BEST for Arabic physics!"""
    try:
        import base64

        # Convert image to base64
        buffered = io.BytesIO()
        image.save(buffered, format="PNG", quality=95)
        img_base64 = base64.b64encode(buffered.getvalue()).decode()
        data_url = f"data:image/png;base64,{img_base64}"

        # Use OpenRouter Claude Vision
        client = OpenRouterClient()

        prompt = """
Extract ALL text from this Iraqi physics textbook page.

Requirements:
1. Extract ALL Arabic text (preserve RTL direction)
2. Extract ALL English text
3. Extract ALL mathematical formulas (in LaTeX format)
4. Preserve the reading order
5. Include figure captions, table content, everything

Return ONLY the extracted text, preserving the original layout and structure.
Use proper Arabic characters. Include formulas in LaTeX notation.

Start your response with the actual text content immediately.
"""

        result = client.vision_complete(
            prompt,
            data_url,
            max_tokens=4096,
            model="anthropic/claude-3.5-sonnet"
        )

        text = result['text']

        return {
            'text': text,
            'confidence': 0.95,
            'regions': [],
            'engine': 'claude_vision',
            'model': result.get('model', 'claude-3.5-sonnet')
        }

    except Exception as e:
        console.print(f"[red]✗ Claude Vision error: {e}[/red]")
        return {'text': '', 'confidence': 0, 'regions': [], 'error': str(e)}


def ocr_with_easyocr(image: Image.Image) -> Dict:
    """Run EasyOCR on image"""
    try:
        import easyocr

        # Initialize EasyOCR
        reader = easyocr.Reader(['ar', 'en'], gpu=False, verbose=False)

        # Convert PIL to numpy
        img_array = np.array(image)

        # Run OCR
        result = reader.readtext(img_array)

        if not result:
            return {'text': '', 'confidence': 0, 'regions': []}

        # Extract text and confidence
        full_text = []
        total_conf = 0
        regions = []

        for detection in result:
            bbox = detection[0]
            text = detection[1]
            confidence = detection[2]

            full_text.append(text)
            total_conf += confidence

            regions.append({
                'text': text,
                'confidence': float(confidence),
                'bbox': bbox
            })

        avg_confidence = total_conf / len(result) if result else 0

        return {
            'text': ' '.join(full_text),
            'confidence': float(avg_confidence),
            'regions': regions,
            'engine': 'easyocr'
        }

    except Exception as e:
        console.print(f"[yellow]⚠ EasyOCR error: {e}[/yellow]")
        return {'text': '', 'confidence': 0, 'regions': [], 'error': str(e)}




def process_pdf_real(pdf_path: str, output_dir: str, use_claude: bool = True, use_easyocr: bool = False):
    """
    Real OCR processing using Claude Vision (VLM) - Best for Arabic physics!

    Args:
        pdf_path: Path to PDF file
        output_dir: Output directory
        use_claude: Use Claude Vision VLM (recommended, ~$0.01/page)
        use_easyocr: Also run EasyOCR as backup (slower, lower quality)
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not pdf_path.exists():
        console.print(f"[red]✗ PDF not found: {pdf_path}[/red]")
        return

    console.print("\n[bold cyan]🎯 Real OCR Processing Starting...[/bold cyan]\n")

    # Extract pages
    pages = extract_pdf_pages(str(pdf_path))

    # Process each page
    results = {
        'pdf_path': str(pdf_path),
        'timestamp': datetime.utcnow().isoformat(),
        'total_pages': len(pages),
        'pages': []
    }

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:

        task = progress.add_task(
            f"[cyan]Processing {len(pages)} pages...",
            total=len(pages)
        )

        for page in pages:
            page_num = page['page_num']
            progress.update(task, description=f"[cyan]OCR Page {page_num}/{len(pages)}")

            page_result = {
                'page_num': page_num,
                'page_id': page['page_id'],
                'dimensions': {'width': page['width'], 'height': page['height']},
                'has_text_layer': page['has_text'],
                'text_layer': page['text_layer'][:200] + '...' if len(page['text_layer']) > 200 else page['text_layer'],
                'ocr_results': {}
            }

            # Try text layer first
            if page['has_text'] and len(page['text_layer']) > 50:
                console.print(f"[green]✓ Page {page_num}: Using embedded text layer[/green]")
                page_result['ocr_results']['text_layer'] = {
                    'text': page['text_layer'],
                    'confidence': 1.0,
                    'source': 'embedded'
                }
            else:
                # Run OCR engines
                console.print(f"[cyan]🔍 Page {page_num}: Running VLM OCR...[/cyan]")

                # Claude Vision (PRIMARY - Best for Arabic physics!)
                if use_claude:
                    console.print(f"[cyan]  🤖 Using Claude Vision VLM...[/cyan]")
                    claude_result = ocr_with_claude_vision(page['image'], page_num)
                    if claude_result['text']:
                        page_result['ocr_results']['claude_vision'] = claude_result
                        console.print(f"[green]  ✓ Claude Vision: {len(claude_result['text'])} chars (high quality)[/green]")
                    else:
                        console.print(f"[red]  ✗ Claude Vision failed, trying EasyOCR...[/red]")
                        use_easyocr = True  # Fallback

                # EasyOCR (Backup only)
                if use_easyocr:
                    console.print(f"[cyan]  📝 Using EasyOCR (backup)...[/cyan]")
                    easy_result = ocr_with_easyocr(page['image'])
                    if easy_result['text']:
                        page_result['ocr_results']['easyocr'] = easy_result
                        console.print(f"[yellow]  ✓ EasyOCR: {len(easy_result['text'])} chars, conf={easy_result['confidence']:.2f}[/yellow]")

            results['pages'].append(page_result)
            progress.advance(task)

    # Save results
    output_file = output_dir / f"ocr_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    console.print(f"\n[bold green]✨ Processing complete![/bold green]")
    console.print(f"[cyan]Results saved to: {output_file}[/cyan]\n")

    # Print summary
    console.print("[bold]📊 Summary:[/bold]")
    console.print(f"  Total pages: {len(pages)}")

    total_text = 0
    for page in results['pages']:
        for engine, data in page['ocr_results'].items():
            total_text += len(data.get('text', ''))

    console.print(f"  Total characters extracted: {total_text:,}")
    console.print(f"  Output: {output_file}")

    # Show sample text
    console.print("\n[bold]📝 Sample extracted text (first page):[/bold]")
    if results['pages']:
        first_page = results['pages'][0]
        for engine, data in first_page['ocr_results'].items():
            text = data.get('text', '')
            sample = text[:500] if text else "(no text)"
            console.print(f"\n[cyan]{engine}:[/cyan]")
            console.print(f"{sample}")
            if len(text) > 500:
                console.print(f"... (+ {len(text) - 500} more characters)")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Real OCR Processing for Iraqi Physics using Claude Vision VLM"
    )
    parser.add_argument("--pdf", required=True, help="Path to PDF file")
    parser.add_argument("--output", default="output/real_ocr", help="Output directory")
    parser.add_argument(
        "--no-claude",
        action="store_true",
        help="Don't use Claude Vision (not recommended, will use EasyOCR only)"
    )
    parser.add_argument(
        "--easyocr",
        action="store_true",
        help="Also run EasyOCR as backup (slower)"
    )

    args = parser.parse_args()

    try:
        process_pdf_real(
            args.pdf,
            args.output,
            use_claude=not args.no_claude,
            use_easyocr=args.easyocr
        )
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        import traceback
        traceback.print_exc()
        sys.exit(1)
