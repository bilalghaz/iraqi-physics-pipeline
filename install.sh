#!/bin/bash

# Quick Installation Script for Iraqi Physics OCR Pipeline
# Installs only working dependencies without compilation issues

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}╔═══════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   Iraqi Physics OCR Pipeline - Quick Install         ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════╝${NC}"
echo

# Check Python version
echo -e "${BLUE}[1/5]${NC} Checking Python version..."
PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo -e "${GREEN}✓${NC} Python $PYTHON_VERSION found"

# Create virtual environment
echo
echo -e "${BLUE}[2/5]${NC} Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo -e "${GREEN}✓${NC} Virtual environment created"
else
    echo -e "${YELLOW}!${NC} Virtual environment already exists (skipping)"
fi

# Activate virtual environment
echo
echo -e "${BLUE}[3/5]${NC} Activating virtual environment..."
source venv/bin/activate
echo -e "${GREEN}✓${NC} Virtual environment activated"

# Upgrade pip
echo
echo -e "${BLUE}[4/5]${NC} Upgrading pip..."
pip install --upgrade pip setuptools wheel --quiet
echo -e "${GREEN}✓${NC} Pip upgraded"

# Install core requirements
echo
echo -e "${BLUE}[5/5]${NC} Installing core dependencies..."
echo -e "${YELLOW}This may take 5-10 minutes...${NC}"
echo

# Install in stages to show progress
echo -e "${BLUE}Installing PDF & image processing...${NC}"
pip install PyMuPDF pdfplumber pdf2image Pillow opencv-python numpy --quiet

echo -e "${BLUE}Installing OCR engines...${NC}"
pip install paddlepaddle paddleocr easyocr --quiet

echo -e "${BLUE}Installing AI/ML libraries...${NC}"
pip install torch torchvision transformers sentence-transformers --quiet

echo -e "${BLUE}Installing database clients...${NC}"
pip install psycopg[binary] pgvector qdrant-client neo4j redis --quiet

echo -e "${BLUE}Installing LangChain & LLMs...${NC}"
pip install langchain langchain-anthropic anthropic openai --quiet

echo -e "${BLUE}Installing utilities...${NC}"
pip install fastapi uvicorn pydantic python-dotenv rich loguru tqdm --quiet

echo -e "${GREEN}✓${NC} All core dependencies installed successfully!"

# Create .env file if it doesn't exist
echo
if [ ! -f ".env" ]; then
    echo -e "${BLUE}Creating .env configuration file...${NC}"
    cat > .env << 'EOF'
# Iraqi Physics OCR Pipeline Configuration

# ============================================
# API Keys (⚠️ ADD YOUR KEYS HERE)
# ============================================
ANTHROPIC_API_KEY=
OPENAI_API_KEY=

# ============================================
# Database Configuration
# ============================================
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=physics_textbook
POSTGRES_USER=admin
POSTGRES_PASSWORD=physics2024secure

QDRANT_HOST=localhost
QDRANT_PORT=6333

NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=physics2024graph

REDIS_HOST=localhost
REDIS_PORT=6379

# ============================================
# OCR Configuration
# ============================================
USE_GPU=false
OCR_STRATEGY=voting
CONFIDENCE_THRESHOLD=0.7
USE_DETECTRON2=false
USE_CLAUDE_FORMULAS=false

# ============================================
# Paths
# ============================================
PDF_PATH=
OUTPUT_DIR=output
MODELS_DIR=data/models
EOF
    echo -e "${GREEN}✓${NC} .env file created"
    echo -e "${YELLOW}⚠️  Please add your API keys to .env file${NC}"
else
    echo -e "${YELLOW}!${NC} .env file already exists (skipping)"
fi

# Create directories
echo
echo -e "${BLUE}Creating project directories...${NC}"
mkdir -p data/{raw,processed,cache,models} logs output
echo -e "${GREEN}✓${NC} Directories created"

# Test installation
echo
echo -e "${BLUE}Testing installation...${NC}"
python3 << 'EOF'
import sys

def test_module(module_name, display_name):
    try:
        __import__(module_name)
        print(f"✓ {display_name}")
        return True
    except ImportError as e:
        print(f"✗ {display_name}: {e}")
        return False

print("\nCore Modules:")
all_ok = True
# Test PaddleOCR separately to avoid import issues
try:
    from paddleocr import PaddleOCR
    print(f"✓ PaddleOCR")
except Exception as e:
    print(f"✗ PaddleOCR: {str(e)[:50]}")
    all_ok = False
all_ok &= test_module('easyocr', 'EasyOCR')
all_ok &= test_module('PIL', 'Pillow')
all_ok &= test_module('cv2', 'OpenCV')
all_ok &= test_module('numpy', 'NumPy')
all_ok &= test_module('torch', 'PyTorch')
all_ok &= test_module('transformers', 'Transformers')

print("\nDatabase Clients:")
all_ok &= test_module('psycopg', 'PostgreSQL')
all_ok &= test_module('qdrant_client', 'Qdrant')
all_ok &= test_module('neo4j', 'Neo4j')
all_ok &= test_module('redis', 'Redis')

print("\nLLM Tools:")
all_ok &= test_module('anthropic', 'Anthropic')
all_ok &= test_module('openai', 'OpenAI')
all_ok &= test_module('langchain', 'LangChain')

sys.exit(0 if all_ok else 1)
EOF

if [ $? -eq 0 ]; then
    echo
    echo -e "${GREEN}╔═══════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║          Installation Complete! 🎉                    ║${NC}"
    echo -e "${GREEN}╚═══════════════════════════════════════════════════════╝${NC}"
    echo
    echo -e "${YELLOW}📋 Next Steps:${NC}"
    echo
    echo "1. Add your API keys to .env file:"
    echo -e "   ${BLUE}nano .env${NC}"
    echo
    echo "2. Start Docker services:"
    echo -e "   ${BLUE}docker-compose up -d${NC}"
    echo
    echo "3. Place your physics PDF in data/raw/"
    echo
    echo "4. Run the pipeline:"
    echo -e "   ${BLUE}source venv/bin/activate${NC}"
    echo -e "   ${BLUE}python run_ocr_pipeline.py --pdf data/raw/physics.pdf${NC}"
    echo
    echo -e "${GREEN}For detailed instructions, see INSTALL.md${NC}"
    echo
else
    echo
    echo -e "${RED}Some modules failed to load. Please check errors above.${NC}"
    echo -e "${YELLOW}See INSTALL.md for troubleshooting.${NC}"
    exit 1
fi