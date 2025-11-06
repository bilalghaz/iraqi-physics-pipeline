#!/usr/bin/env python3
"""
World-Class Testing Suite for Iraqi Physics Pipeline
Tests extraction quality, embeddings, retrieval, and Q&A capabilities
"""

import sys
import json
import time
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
from rich.console import Console
from rich.table import Table
from rich.progress import track
from dataclasses import dataclass

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from openrouter_client import OpenRouterClient

console = Console()


@dataclass
class TestResult:
    """Test result with metrics"""
    test_name: str
    status: str  # passed, failed, warning
    score: float
    details: Dict
    time_taken: float


class PhysicsQATest:
    """Test Q&A capabilities on extracted content"""

    def __init__(self):
        self.client = OpenRouterClient()
        self.test_questions = {
            'arabic_basic': [
                "ما هو قانون نيوتن الأول للحركة؟",
                "اشرح مفهوم القوة والتسارع",
                "ما هي وحدة قياس القوة؟",
                "عرف السرعة والتسارع"
            ],
            'english_basic': [
                "What is Newton's first law of motion?",
                "Explain the relationship between force and acceleration",
                "What is the unit of force?",
                "Define velocity and acceleration"
            ],
            'formulas': [
                "What is the formula for force?",
                "Derive the kinematic equation v = v₀ + at",
                "What is the formula for kinetic energy?",
                "Express Newton's second law mathematically"
            ],
            'complex': [
                "A 5kg object accelerates at 2 m/s². What is the net force?",
                "جسم كتلته 10 كجم يتحرك بتسارع 3 م/ث². احسب القوة المؤثرة",
                "Explain the difference between mass and weight",
                "شرح الفرق بين السرعة المتجهة والسرعة القياسية"
            ]
        }

    def test_retrieval_accuracy(self, chunks: List[Dict], embeddings: List) -> TestResult:
        """Test retrieval accuracy with sample queries"""
        start_time = time.time()

        test_results = []

        for category, questions in self.test_questions.items():
            for question in questions:
                # Simulate retrieval (would use actual vector search in production)
                relevant_chunks = self._retrieve_chunks(question, chunks, embeddings)

                # Test if retrieved content is relevant
                relevance_score = self._score_relevance(question, relevant_chunks)

                test_results.append({
                    'category': category,
                    'question': question,
                    'chunks_retrieved': len(relevant_chunks),
                    'relevance_score': relevance_score
                })

        # Calculate overall score
        avg_score = sum(r['relevance_score'] for r in test_results) / len(test_results)

        return TestResult(
            test_name="Retrieval Accuracy",
            status="passed" if avg_score > 0.8 else "warning" if avg_score > 0.6 else "failed",
            score=avg_score,
            details={'results': test_results},
            time_taken=time.time() - start_time
        )

    def test_answer_generation(self, chunks: List[Dict]) -> TestResult:
        """Test answer generation quality"""
        start_time = time.time()

        test_results = []

        # Select a few test questions
        test_questions = [
            self.test_questions['arabic_basic'][0],
            self.test_questions['english_basic'][0],
            self.test_questions['formulas'][0]
        ]

        for question in test_questions:
            # Generate answer using RAG
            answer = self._generate_answer(question, chunks)

            # Evaluate answer quality
            quality_score = self._evaluate_answer_quality(question, answer)

            test_results.append({
                'question': question,
                'answer': answer[:200] + "..." if len(answer) > 200 else answer,
                'quality_score': quality_score
            })

        avg_score = sum(r['quality_score'] for r in test_results) / len(test_results)

        return TestResult(
            test_name="Answer Generation",
            status="passed" if avg_score > 0.8 else "warning" if avg_score > 0.6 else "failed",
            score=avg_score,
            details={'results': test_results},
            time_taken=time.time() - start_time
        )

    def _retrieve_chunks(self, query: str, chunks: List[Dict], embeddings: List) -> List[Dict]:
        """Simulate chunk retrieval (placeholder for actual vector search)"""
        # In production, this would:
        # 1. Generate embedding for query
        # 2. Search in vector database
        # 3. Return top-k relevant chunks

        # For now, return first 3 chunks as placeholder
        return chunks[:3] if chunks else []

    def _score_relevance(self, question: str, chunks: List[Dict]) -> float:
        """Score relevance of retrieved chunks to question"""
        if not chunks:
            return 0.0

        # Simple heuristic: check if key terms from question appear in chunks
        question_terms = set(question.lower().split())

        chunk_text = " ".join(c.get('content', '') for c in chunks).lower()
        chunk_terms = set(chunk_text.split())

        overlap = len(question_terms & chunk_terms) / len(question_terms) if question_terms else 0

        return min(overlap * 2, 1.0)  # Scale up and cap at 1.0

    def _generate_answer(self, question: str, chunks: List[Dict]) -> str:
        """Generate answer using retrieved chunks"""
        if not chunks:
            return "No relevant information found."

        context = "\n\n".join(c.get('content', '')[:500] for c in chunks[:3])

        prompt = f"""Based on the following physics textbook content, answer the question.

Context:
{context}

Question: {question}

Answer:"""

        try:
            response = self.client.complete(prompt, max_tokens=500)
            return response.get('text', 'Unable to generate answer')
        except:
            return "Answer generation failed"

    def _evaluate_answer_quality(self, question: str, answer: str) -> float:
        """Evaluate answer quality (simplified)"""
        # Simple heuristics for now
        score = 0.0

        # Check answer length
        if len(answer) > 50:
            score += 0.3

        # Check if answer is not an error
        if "failed" not in answer.lower() and "error" not in answer.lower():
            score += 0.3

        # Check if answer contains relevant physics terms
        physics_terms = ['force', 'قوة', 'newton', 'نيوتن', 'motion', 'حركة',
                        'mass', 'كتلة', 'acceleration', 'تسارع']
        if any(term in answer.lower() for term in physics_terms):
            score += 0.4

        return min(score, 1.0)


class ExtractionQualityTest:
    """Test extraction quality metrics"""

    def test_text_extraction(self, ocr_results: Dict) -> TestResult:
        """Test text extraction quality"""
        start_time = time.time()

        metrics = {
            'total_pages': 0,
            'pages_with_text': 0,
            'total_characters': 0,
            'avg_confidence': 0.0,
            'arabic_detected': False,
            'english_detected': False
        }

        if 'pages' in ocr_results:
            metrics['total_pages'] = len(ocr_results['pages'])

            confidences = []
            for page in ocr_results['pages']:
                if 'ocr_results' in page:
                    for engine, result in page['ocr_results'].items():
                        text = result.get('text', '')
                        if text:
                            metrics['pages_with_text'] += 1
                            metrics['total_characters'] += len(text)

                            # Check for Arabic
                            if any('\u0600' <= c <= '\u06FF' for c in text):
                                metrics['arabic_detected'] = True

                            # Check for English
                            if any('a' <= c.lower() <= 'z' for c in text):
                                metrics['english_detected'] = True

                            # Collect confidence
                            if 'confidence' in result:
                                confidences.append(result['confidence'])
                            break  # Count page once

            if confidences:
                metrics['avg_confidence'] = sum(confidences) / len(confidences)

        # Calculate score
        score = 0.0
        if metrics['total_pages'] > 0:
            score += 0.2
        if metrics['pages_with_text'] / max(metrics['total_pages'], 1) > 0.9:
            score += 0.2
        if metrics['avg_confidence'] > 0.8:
            score += 0.2
        if metrics['arabic_detected']:
            score += 0.2
        if metrics['english_detected']:
            score += 0.2

        return TestResult(
            test_name="Text Extraction Quality",
            status="passed" if score > 0.8 else "warning" if score > 0.6 else "failed",
            score=score,
            details=metrics,
            time_taken=time.time() - start_time
        )

    def test_formula_extraction(self, formulas: List[Dict]) -> TestResult:
        """Test formula extraction quality"""
        start_time = time.time()

        metrics = {
            'total_formulas': len(formulas),
            'valid_latex': 0,
            'has_variables': 0,
            'has_context': 0,
            'unique_formulas': len(set(f.get('latex', '') for f in formulas))
        }

        for formula in formulas:
            latex = formula.get('latex', '')

            # Check if valid LaTeX
            if latex and ('=' in latex or '\\' in latex):
                metrics['valid_latex'] += 1

            # Check if has variables
            if formula.get('variables'):
                metrics['has_variables'] += 1

            # Check if has context
            if formula.get('context'):
                metrics['has_context'] += 1

        # Calculate score
        score = 0.0
        if metrics['total_formulas'] > 0:
            score += 0.25
            score += 0.25 * (metrics['valid_latex'] / metrics['total_formulas'])
            score += 0.25 * (metrics['has_variables'] / metrics['total_formulas'])
            score += 0.25 * (metrics['has_context'] / metrics['total_formulas'])

        return TestResult(
            test_name="Formula Extraction",
            status="passed" if score > 0.7 else "warning" if score > 0.5 else "failed",
            score=score,
            details=metrics,
            time_taken=time.time() - start_time
        )

    def test_embedding_quality(self, embeddings: List[Dict]) -> TestResult:
        """Test embedding quality"""
        start_time = time.time()

        metrics = {
            'total_embeddings': len(embeddings),
            'dimensions': 0,
            'model': '',
            'avg_chunk_size': 0,
            'non_zero_embeddings': 0
        }

        if embeddings:
            # Check first embedding
            first_emb = embeddings[0]
            metrics['dimensions'] = first_emb.get('dimensions', 0)
            metrics['model'] = first_emb.get('model', 'unknown')

            # Calculate average chunk size
            chunk_sizes = []
            for emb in embeddings:
                if 'chunk' in emb and 'content' in emb['chunk']:
                    chunk_sizes.append(len(emb['chunk']['content']))

                # Check if embedding is non-zero
                if 'embedding' in emb:
                    vec = emb['embedding']
                    if isinstance(vec, list) and any(v != 0 for v in vec[:10]):
                        metrics['non_zero_embeddings'] += 1

            if chunk_sizes:
                metrics['avg_chunk_size'] = sum(chunk_sizes) / len(chunk_sizes)

        # Calculate score
        score = 0.0
        if metrics['total_embeddings'] > 0:
            score += 0.2
        if metrics['dimensions'] == 3072:  # OpenAI large model
            score += 0.3
        if metrics['model'] == 'text-embedding-3-large':
            score += 0.2
        if metrics['avg_chunk_size'] > 100 and metrics['avg_chunk_size'] < 2000:
            score += 0.2
        if metrics['non_zero_embeddings'] / max(metrics['total_embeddings'], 1) > 0.9:
            score += 0.1

        return TestResult(
            test_name="Embedding Quality",
            status="passed" if score > 0.8 else "warning" if score > 0.6 else "failed",
            score=score,
            details=metrics,
            time_taken=time.time() - start_time
        )


def run_comprehensive_tests(output_dir: str = "output/claude_ocr"):
    """Run all tests on the extraction results"""

    console.print("\n[bold cyan]🧪 WORLD-CLASS TESTING SUITE[/bold cyan]\n")

    output_path = Path(output_dir)

    # Load results
    console.print("[cyan]Loading extraction results...[/cyan]")

    # Find the OCR results file
    ocr_files = list(output_path.glob("ocr_results_*.json"))
    if not ocr_files:
        console.print("[red]No OCR results found. Run extraction first.[/red]")
        return

    ocr_file = ocr_files[0]  # Use most recent
    console.print(f"[green]✓ Loading {ocr_file.name}[/green]")

    with open(ocr_file, 'r', encoding='utf-8') as f:
        ocr_results = json.load(f)

    # Initialize test suites
    qa_test = PhysicsQATest()
    quality_test = ExtractionQualityTest()

    all_results = []

    # Test 1: Text Extraction Quality
    console.print("\n[yellow]Test 1: Text Extraction Quality[/yellow]")
    result = quality_test.test_text_extraction(ocr_results)
    all_results.append(result)
    _print_test_result(result)

    # Test 2: Formula Extraction (placeholder data for now)
    console.print("\n[yellow]Test 2: Formula Extraction[/yellow]")
    formulas = []  # Would load from actual extraction
    result = quality_test.test_formula_extraction(formulas)
    all_results.append(result)
    _print_test_result(result)

    # Test 3: Embedding Quality (placeholder)
    console.print("\n[yellow]Test 3: Embedding Quality[/yellow]")
    embeddings = []  # Would load from actual generation
    result = quality_test.test_embedding_quality(embeddings)
    all_results.append(result)
    _print_test_result(result)

    # Test 4: Retrieval Accuracy (placeholder)
    console.print("\n[yellow]Test 4: Retrieval Accuracy[/yellow]")
    chunks = []  # Would load from actual chunking
    result = qa_test.test_retrieval_accuracy(chunks, embeddings)
    all_results.append(result)
    _print_test_result(result)

    # Print summary
    _print_test_summary(all_results, ocr_results)


def _print_test_result(result: TestResult):
    """Print individual test result"""
    status_color = {
        'passed': 'green',
        'warning': 'yellow',
        'failed': 'red'
    }[result.status]

    status_icon = {
        'passed': '✅',
        'warning': '⚠️',
        'failed': '❌'
    }[result.status]

    console.print(f"{status_icon} {result.test_name}: [{status_color}]{result.status.upper()}[/{status_color}]")
    console.print(f"   Score: {result.score:.2%}")
    console.print(f"   Time: {result.time_taken:.2f}s")

    # Print key metrics
    if result.details:
        for key, value in list(result.details.items())[:3]:
            if key != 'results':
                console.print(f"   {key}: {value}")


def _print_test_summary(results: List[TestResult], ocr_results: Dict):
    """Print comprehensive test summary"""

    console.print("\n[bold cyan]=" * 60 + "[/bold cyan]")
    console.print("[bold cyan]📊 TEST SUMMARY[/bold cyan]")
    console.print("[bold cyan]=" * 60 + "[/bold cyan]\n")

    # Create summary table
    table = Table(title="Quality Metrics", show_header=True)
    table.add_column("Test", style="cyan", width=25)
    table.add_column("Status", width=10)
    table.add_column("Score", style="yellow", width=10)
    table.add_column("Time", style="dim", width=10)

    for result in results:
        status_display = {
            'passed': '[green]PASSED[/green]',
            'warning': '[yellow]WARNING[/yellow]',
            'failed': '[red]FAILED[/red]'
        }[result.status]

        table.add_row(
            result.test_name,
            status_display,
            f"{result.score:.1%}",
            f"{result.time_taken:.2f}s"
        )

    console.print(table)

    # Overall assessment
    avg_score = sum(r.score for r in results) / len(results) if results else 0

    console.print(f"\n[bold]Overall Score: {avg_score:.1%}[/bold]")

    if avg_score > 0.8:
        console.print("[green]🏆 WORLD-CLASS: Ready for production![/green]")
    elif avg_score > 0.6:
        console.print("[yellow]📈 GOOD: Some improvements needed[/yellow]")
    else:
        console.print("[red]⚠️  NEEDS WORK: Review extraction pipeline[/red]")

    # Specific insights
    console.print("\n[bold]Key Insights:[/bold]")

    # Check Arabic support
    pages = ocr_results.get('pages', [])
    has_arabic = any(
        any('\u0600' <= c <= '\u06FF' for c in str(p))
        for p in pages[:5]  # Check first 5 pages
    )

    if has_arabic:
        console.print("  ✅ Arabic text extraction working")
    else:
        console.print("  ⚠️  Arabic text not detected - check OCR settings")

    # Check page coverage
    total_pages = ocr_results.get('total_pages', 0)
    if total_pages > 0:
        console.print(f"  ✅ Processed {total_pages} pages")

    console.print("\n[dim]Run 'python process_world_class.py' for complete extraction[/dim]")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test extraction quality")
    parser.add_argument("--output", default="output/claude_ocr",
                      help="OCR output directory")

    args = parser.parse_args()

    run_comprehensive_tests(args.output)