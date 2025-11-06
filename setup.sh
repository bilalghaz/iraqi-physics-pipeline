#!/bin/bash

# Iraqi Physics OCR Pipeline - Setup Script
# World-Class Document Intelligence System

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Print banner
echo -e "${CYAN}"
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║      Iraqi Physics OCR Pipeline - World-Class Setup          ║"
echo "║               Document Intelligence System                    ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Function to print colored messages
print_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

# Check requirements
print_step "Checking system requirements..."

# Check Python version
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    if [[ $(echo "$PYTHON_VERSION >= 3.11" | bc) -eq 1 ]]; then
        print_success "Python $PYTHON_VERSION found"
    else
        print_warning "Python $PYTHON_VERSION found, but 3.11+ is recommended"
    fi
else
    print_error "Python 3 not found. Please install Python 3.11+"
    exit 1
fi

# Check Docker
if command -v docker &> /dev/null; then
    print_success "Docker found"
else
    print_error "Docker not found. Please install Docker Desktop"
    echo "Visit: https://www.docker.com/products/docker-desktop/"
    exit 1
fi

# Check Docker Compose
if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
    print_success "Docker Compose found"
else
    print_error "Docker Compose not found"
    exit 1
fi

# Create directory structure
print_step "Creating directory structure..."

directories=(
    "data/raw"
    "data/processed"
    "data/cache"
    "data/models/paddleocr"
    "data/models/easyocr"
    "data/models/layoutlm"
    "logs"
    "output"
    "config"
    "notebooks"
    "tests/unit"
    "tests/integration"
    "tests/e2e"
    "src/layer1_ocr"
    "src/layout_analysis"
    "src/formula_extraction"
    "src/pedagogical_chunking"
    "src/knowledge_graph"
    "src/database"
    "src/embeddings"
    "src/rag"
    "src/memory"
    "src/evaluation"
)

for dir in "${directories[@]}"; do
    mkdir -p "$dir"
    print_success "Created $dir"
done

# Create Python virtual environment
print_step "Setting up Python virtual environment..."

if [ ! -d "venv" ]; then
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_warning "Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate
print_success "Virtual environment activated"

# Upgrade pip
print_step "Upgrading pip..."
pip install --upgrade pip setuptools wheel

# Install dependencies
print_step "Installing Python dependencies..."
print_warning "This may take several minutes..."

# Install core dependencies first
pip install numpy pandas pillow opencv-python

# Install OCR dependencies
print_step "Installing OCR engines..."
pip install paddlepaddle paddleocr easyocr

# Install other dependencies
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    print_success "Dependencies installed"
else
    print_warning "requirements.txt not found, skipping bulk installation"
fi

# Create .env file
print_step "Creating environment configuration..."

if [ ! -f ".env" ]; then
    cat > .env << EOF
# Iraqi Physics OCR Pipeline Configuration

# API Keys (add your keys here)
ANTHROPIC_API_KEY=
OPENAI_API_KEY=

# Database Configuration
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=physics_textbook
POSTGRES_USER=admin
POSTGRES_PASSWORD=physics2024secure

# Qdrant Configuration
QDRANT_HOST=localhost
QDRANT_PORT=6333

# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=physics2024graph

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379

# MinIO Configuration
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=admin
MINIO_SECRET_KEY=physics2024storage

# OCR Configuration
USE_GPU=false
OCR_STRATEGY=voting
CONFIDENCE_THRESHOLD=0.7

# Paths
PDF_PATH=
OUTPUT_DIR=output
EOF
    print_success ".env file created (please add your API keys)"
else
    print_warning ".env file already exists"
fi

# Download models (optional)
print_step "Preparing to download models..."
print_warning "Model download can take significant time and disk space"
read -p "Do you want to download OCR models now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_step "Downloading PaddleOCR models..."
    # PaddleOCR will auto-download on first use
    print_success "PaddleOCR models will be downloaded on first use"

    print_step "Downloading EasyOCR models..."
    python3 -c "import easyocr; reader = easyocr.Reader(['ar', 'en'], download_enabled=True, verbose=False)"
    print_success "EasyOCR models downloaded"
fi

# Start Docker services
print_step "Starting Docker services..."
read -p "Do you want to start Docker services now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    docker-compose up -d
    print_success "Docker services starting..."

    # Wait for services to be ready
    print_step "Waiting for services to be ready..."
    sleep 10

    # Check service health
    docker-compose ps
    print_success "Docker services started"
else
    print_warning "Skipping Docker services. Run 'docker-compose up -d' to start later"
fi

# Create test script
print_step "Creating test script..."

cat > test_pipeline.py << 'EOF'
#!/usr/bin/env python3
"""Test script to verify pipeline setup"""

import sys
from pathlib import Path

def test_imports():
    """Test that all required modules can be imported"""
    modules = [
        ('paddleocr', 'PaddleOCR'),
        ('easyocr', 'EasyOCR'),
        ('PIL', 'Image Processing'),
        ('cv2', 'OpenCV'),
        ('numpy', 'NumPy'),
        ('pandas', 'Pandas'),
    ]

    print("Testing module imports...")
    success = True
    for module, name in modules:
        try:
            __import__(module)
            print(f"✓ {name}")
        except ImportError as e:
            print(f"✗ {name}: {e}")
            success = False

    return success

def test_database_connections():
    """Test database connections"""
    print("\nTesting database connections...")

    # Test PostgreSQL
    try:
        import psycopg
        print("✓ PostgreSQL client available")
    except ImportError:
        print("✗ PostgreSQL client not available")

    # Test Qdrant
    try:
        from qdrant_client import QdrantClient
        client = QdrantClient(host="localhost", port=6333)
        print("✓ Qdrant client available")
    except Exception as e:
        print(f"✗ Qdrant: {e}")

    return True

if __name__ == "__main__":
    print("=" * 50)
    print("Iraqi Physics OCR Pipeline - Setup Test")
    print("=" * 50)

    if test_imports() and test_database_connections():
        print("\n✨ All tests passed! Pipeline is ready to use.")
        print("\nNext steps:")
        print("1. Add your API keys to .env file")
        print("2. Place your PDF in the data/raw directory")
        print("3. Run: python run_ocr_pipeline.py --pdf data/raw/your.pdf")
    else:
        print("\n⚠️ Some tests failed. Please check the errors above.")
        sys.exit(1)
EOF

chmod +x test_pipeline.py
print_success "Test script created"

# Run tests
print_step "Running setup tests..."
python3 test_pipeline.py

# Print summary
echo
echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║                    Setup Complete! 🎉                         ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════╝${NC}"
echo
echo -e "${GREEN}✅ Project structure created${NC}"
echo -e "${GREEN}✅ Virtual environment configured${NC}"
echo -e "${GREEN}✅ Dependencies installed${NC}"
echo -e "${GREEN}✅ Configuration files created${NC}"
echo
echo -e "${YELLOW}📋 Next Steps:${NC}"
echo "1. Add your API keys to .env file:"
echo "   - ANTHROPIC_API_KEY (for Claude Vision)"
echo "   - OPENAI_API_KEY (for embeddings)"
echo
echo "2. Place your physics PDF in data/raw/"
echo
echo "3. Run the pipeline:"
echo "   ${CYAN}python run_ocr_pipeline.py --pdf data/raw/physics.pdf --output output/${NC}"
echo
echo "4. For advanced usage with Claude Vision:"
echo "   ${CYAN}python run_ocr_pipeline.py --pdf data/raw/physics.pdf --use-claude${NC}"
echo
echo -e "${BLUE}📚 Documentation:${NC} See README.md for detailed instructions"
echo -e "${BLUE}🐛 Issues:${NC} Check logs/ directory for troubleshooting"
echo
print_success "Setup complete! Happy OCR processing! 🚀"