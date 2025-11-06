"""
Content-Addressed ID System for Document Intelligence
Production-ready implementation for Iraqi Physics Textbook
"""

import hashlib
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from datetime import datetime
import json
import re


@dataclass
class ContentID:
    """Content-addressed identifier for any content piece"""
    prefix: str          # doc, page, elem, chunk, kg_node
    hash: str           # SHA-256 hash of content
    version: int        # Version number
    parent_id: Optional[str] = None  # Parent content ID

    def __str__(self) -> str:
        """Generate full ID: prefix:hash:version"""
        return f"{self.prefix}:{self.hash[:16]}:v{self.version}"

    @property
    def short_id(self) -> str:
        """8-character short ID for display"""
        return f"{self.prefix}:{self.hash[:8]}"

    def to_dict(self) -> Dict:
        """Convert to dictionary for storage"""
        return {
            'id': str(self),
            'prefix': self.prefix,
            'hash': self.hash,
            'version': self.version,
            'parent_id': self.parent_id,
            'created_at': datetime.utcnow().isoformat()
        }


class IDGenerator:
    """
    Generates stable, content-based identifiers
    Inspired by IPFS content addressing
    """

    @staticmethod
    def generate_hash(content: Any, normalize: bool = True) -> str:
        """
        Generate SHA-256 hash from content.

        Args:
            content: Content to hash (str, dict, bytes)
            normalize: Whether to normalize before hashing

        Returns:
            64-character hex hash
        """
        if isinstance(content, dict):
            # Sort keys for consistent hashing
            content_str = json.dumps(content, sort_keys=True, ensure_ascii=False)
        elif isinstance(content, str):
            content_str = content
        elif isinstance(content, bytes):
            return hashlib.sha256(content).hexdigest()
        else:
            content_str = str(content)

        if normalize:
            # Remove whitespace variations
            content_str = ' '.join(content_str.split())
            # Normalize Arabic text
            content_str = IDGenerator._normalize_arabic(content_str)

        return hashlib.sha256(content_str.encode('utf-8')).hexdigest()

    @staticmethod
    def _normalize_arabic(text: str) -> str:
        """
        Normalize Arabic text for consistent hashing
        - Remove diacritics (tashkeel)
        - Normalize alef variants
        - Normalize yaa and taa marbouta
        """
        # Remove Arabic diacritics
        arabic_diacritics = re.compile(r'[\u064B-\u065F\u0670]')
        text = arabic_diacritics.sub('', text)

        # Normalize alef variants to plain alef
        text = re.sub(r'[إأآٱ]', 'ا', text)

        # Normalize yaa
        text = re.sub(r'[يی]', 'ي', text)

        # Normalize taa marbouta
        text = text.replace('ة', 'ه')

        return text

    @classmethod
    def create_document_id(cls, pdf_content: bytes, metadata: Dict) -> ContentID:
        """
        Create ID for entire PDF document

        Args:
            pdf_content: Raw PDF bytes
            metadata: Document metadata (title, year, etc.)

        Returns:
            ContentID for document
        """
        content_hash = cls.generate_hash(pdf_content)
        return ContentID(
            prefix="doc",
            hash=content_hash,
            version=metadata.get('version', 1)
        )

    @classmethod
    def create_page_id(cls, page_image: bytes, page_num: int,
                       document_id: str) -> ContentID:
        """
        Create ID for a page

        Args:
            page_image: Page image bytes
            page_num: Page number (1-indexed)
            document_id: Parent document ID

        Returns:
            ContentID for page
        """
        # Include page number in hash for uniqueness
        content = {
            'image_hash': cls.generate_hash(page_image),
            'page_num': page_num
        }
        page_hash = cls.generate_hash(content)

        return ContentID(
            prefix=f"page_{page_num:03d}",
            hash=page_hash,
            version=1,
            parent_id=document_id
        )

    @classmethod
    def create_element_id(cls, element_content: str, element_type: str,
                          bbox: Tuple[int, int, int, int],
                          page_id: str) -> ContentID:
        """
        Create ID for document element (text, figure, table, formula)

        Args:
            element_content: Text or description of element
            element_type: 'text', 'figure', 'table', 'formula', 'heading'
            bbox: Bounding box (x1, y1, x2, y2)
            page_id: Parent page ID

        Returns:
            ContentID for element
        """
        # Include bbox for spatial uniqueness
        content_dict = {
            'content': element_content,
            'type': element_type,
            'bbox': bbox
        }
        elem_hash = cls.generate_hash(content_dict)

        return ContentID(
            prefix=f"elem_{element_type}",
            hash=elem_hash,
            version=1,
            parent_id=page_id
        )

    @classmethod
    def create_chunk_id(cls, chunk_text: str, learning_objective: str,
                        element_ids: List[str]) -> ContentID:
        """
        Create ID for pedagogical chunk

        Args:
            chunk_text: Text content of chunk
            learning_objective: Associated learning objective
            element_ids: Source element IDs

        Returns:
            ContentID for chunk
        """
        content_dict = {
            'text': chunk_text,
            'learning_objective': learning_objective,
            'source_elements': sorted(element_ids)  # Sorted for consistency
        }
        chunk_hash = cls.generate_hash(content_dict)

        return ContentID(
            prefix="chunk",
            hash=chunk_hash,
            version=1,
            parent_id=None  # Multiple parents (element_ids)
        )

    @classmethod
    def create_formula_id(cls, latex: str, bbox: Tuple[int, int, int, int],
                          page_id: str) -> ContentID:
        """
        Create ID specifically for LaTeX formulas

        Args:
            latex: LaTeX string
            bbox: Bounding box
            page_id: Parent page ID

        Returns:
            ContentID for formula
        """
        # Normalize LaTeX for consistent hashing
        normalized_latex = cls._normalize_latex(latex)

        content_dict = {
            'latex': normalized_latex,
            'bbox': bbox,
            'type': 'formula'
        }
        formula_hash = cls.generate_hash(content_dict)

        return ContentID(
            prefix="formula",
            hash=formula_hash,
            version=1,
            parent_id=page_id
        )

    @staticmethod
    def _normalize_latex(latex: str) -> str:
        """Normalize LaTeX for consistent hashing"""
        # Remove extra whitespace
        latex = re.sub(r'\s+', ' ', latex).strip()
        # Standardize commands
        latex = latex.replace('\\cdot', '\\times')
        return latex

    @classmethod
    def create_knowledge_node_id(cls, concept: str, node_type: str,
                                  source_ids: List[str]) -> ContentID:
        """
        Create ID for knowledge graph node

        Args:
            concept: Concept or entity name
            node_type: 'concept', 'formula', 'definition', 'example'
            source_ids: Source content IDs

        Returns:
            ContentID for knowledge node
        """
        content_dict = {
            'concept': concept,
            'type': node_type,
            'sources': sorted(source_ids)
        }
        node_hash = cls.generate_hash(content_dict)

        return ContentID(
            prefix=f"kg_{node_type}",
            hash=node_hash,
            version=1,
            parent_id=None
        )

    @classmethod
    def parse_id(cls, id_string: str) -> Dict:
        """
        Parse ID string into components

        Args:
            id_string: ID string like 'doc:a1b2c3d4:v1'

        Returns:
            Dictionary with parsed components
        """
        pattern = r'^([a-z_]+):([a-f0-9]+):v(\d+)$'
        match = re.match(pattern, id_string)

        if not match:
            raise ValueError(f"Invalid ID format: {id_string}")

        prefix, hash_str, version = match.groups()

        return {
            'prefix': prefix,
            'hash': hash_str,
            'version': int(version),
            'full_id': id_string
        }

    @classmethod
    def validate_id(cls, id_string: str) -> bool:
        """
        Validate ID format

        Args:
            id_string: ID to validate

        Returns:
            True if valid, False otherwise
        """
        try:
            cls.parse_id(id_string)
            return True
        except ValueError:
            return False


# Example usage and testing
if __name__ == "__main__":
    # Test document ID
    doc_id = IDGenerator.create_document_id(
        b"PDF content here",
        {'title': 'Physics Grade 10', 'version': 1}
    )
    print(f"Document ID: {doc_id}")

    # Test page ID
    page_id = IDGenerator.create_page_id(
        b"Page image bytes",
        page_num=1,
        document_id=str(doc_id)
    )
    print(f"Page ID: {page_id}")

    # Test element ID
    elem_id = IDGenerator.create_element_id(
        "قانون نيوتن الأول",  # Newton's First Law in Arabic
        element_type="heading",
        bbox=(100, 100, 400, 150),
        page_id=str(page_id)
    )
    print(f"Element ID: {elem_id}")

    # Test formula ID
    formula_id = IDGenerator.create_formula_id(
        latex=r"F = ma",
        bbox=(100, 200, 300, 250),
        page_id=str(page_id)
    )
    print(f"Formula ID: {formula_id}")

    # Test parsing
    parsed = IDGenerator.parse_id(str(formula_id))
    print(f"Parsed ID: {parsed}")