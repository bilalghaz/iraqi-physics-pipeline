# Installation Guide - Iraqi Physics OCR Pipeline

## 🎯 Quick Start (Recommended)

### Step 1: Install Core Dependencies

```bash
# Clone or navigate to project
cd iraqi-physics-pipeline

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip setuptools wheel

# Install core requirements (no compilation needed)
pip install -r requirements-core.txt
```

This will install all essential dependencies that work out-of-the-box on most systems.

---

## 🔧 System Requirements

### Minimum Requirements
- **Python**: 3.11+ (3.12 recommended)
- **RAM**: 8GB minimum, 16GB recommended
- **Disk**: 10GB for models and data
- **OS**: macOS, Linux, or Windows (WSL2 recommended)

### GPU Support (Optional but Recommended)
- **CUDA**: 11.8+ for GPU acceleration
- **GPU RAM**: 4GB minimum for OCR, 8GB+ for layout analysis

---

## 📦 Detailed Installation

### 1. PDF Processing Libraries

**macOS:**
```bash
# Install poppler for pdf2image
brew install poppler

# Install tesseract (optional, for fallback OCR)
brew install tesseract tesseract-lang
```

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y poppler-utils tesseract-ocr libtesseract-dev
```

**Windows:**
```powershell
# Using Chocolatey
choco install poppler tesseract

# Or download manually:
# Poppler: https://github.com/oschwartz10612/poppler-windows/releases
# Add to PATH after installation
```

### 2. PyTorch Installation

**CPU Only (Smaller, works everywhere):**
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

**GPU (CUDA 11.8):**
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

**GPU (CUDA 12.1):**
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

**Apple Silicon (M1/M2/M3):**
```bash
# PyTorch with MPS (Metal Performance Shaders) support
pip install torch torchvision
```

### 3. OCR Engines

#### PaddleOCR (Recommended - Fast & Accurate)
```bash
# CPU version
pip install paddlepaddle paddleocr

# GPU version (CUDA 11.8)
pip install paddlepaddle-gpu paddleocr
```

#### EasyOCR (Good for Arabic)
```bash
pip install easyocr
```

Models will auto-download on first use (~200MB per language).

---

## 🚀 Optional Advanced Features

### Option 1: Layout Analysis with Detectron2

**⚠️ Warning**: Detectron2 is complex to install and requires compilation.

**Prerequisites:**
```bash
# macOS
brew install cmake

# Ubuntu/Debian
sudo apt-get install -y build-essential cmake ninja-build

# Verify CUDA (if using GPU)
nvcc --version
```

**Installation:**

**Method A: From Source (Recommended)**
```bash
# Clone detectron2
git clone https://github.com/facebookresearch/detectron2.git
cd detectron2

# Install in development mode
pip install -e .

# Verify installation
python -c "import detectron2; print(detectron2.__version__)"
```

**Method B: Pre-built (if available for your PyTorch version)**
```bash
# Check available wheels at:
# https://github.com/facebookresearch/detectron2/releases

# Example for PyTorch 2.4 + CUDA 11.8
pip install detectron2 -f https://dl.fbaipublicfiles.com/detectron2/wheels/cu118/torch2.4/index.html
```

**Alternative: Skip Detectron2**
```python
# The pipeline will work without it, using LayoutLMv3 only
# Set USE_DETECTRON2=false in .env
```

### Option 2: Formula Extraction

#### Pix2tex (Image to LaTeX)
```bash
pip install pix2tex
```

#### Texify (Better for complex formulas)
```bash
# Install from GitHub
pip install git+https://github.com/VikParuchuri/texify.git
```

**Alternative: Use Claude Vision API**
```bash
# Claude Vision can handle formula extraction
# Set USE_CLAUDE_FORMULAS=true in .env
# Requires ANTHROPIC_API_KEY
```

### Option 3: Arabic NLP Tools

```bash
# CAMeL Tools (comprehensive Arabic NLP)
pip install camel-tools

# PyArabic (Arabic text utilities)
pip install pyarabic
```

---

## 🐳 Docker Installation (Easiest)

If you want to avoid all installation issues, use Docker:

```bash
# Start all services
docker-compose up -d

# Install Python dependencies in container
docker-compose exec api pip install -r requirements-core.txt

# Run pipeline in container
docker-compose exec api python run_ocr_pipeline.py --pdf /data/physics.pdf
```

---

## ✅ Verify Installation

### Basic Test
```bash
# Activate virtual environment
source venv/bin/activate

# Run test script
python test_pipeline.py
```

### Manual Tests
```python
# Test OCR engines
python -c "from paddleocr import PaddleOCR; print('✓ PaddleOCR')"
python -c "import easyocr; print('✓ EasyOCR')"

# Test image processing
python -c "import cv2, PIL; print('✓ Image processing')"

# Test PDF processing
python -c "import fitz, pdfplumber; print('✓ PDF processing')"

# Test databases
python -c "import psycopg, qdrant_client, neo4j; print('✓ Databases')"

# Test LLM tools
python -c "import anthropic, openai, langchain; print('✓ LLM tools')"
```

---

## 🔥 Troubleshooting

### Issue: "No module named 'cv2'"
```bash
pip uninstall opencv-python opencv-python-headless opencv-contrib-python
pip install opencv-python
```

### Issue: "paddlepaddle not found"
```bash
# Try with specific version
pip install paddlepaddle==2.6.0
```

### Issue: "CUDA not available" (but you have GPU)
```bash
# Reinstall PyTorch with correct CUDA version
pip uninstall torch torchvision
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# Verify
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
```

### Issue: "Detectron2 compilation fails"
```bash
# Skip detectron2 - not essential for basic pipeline
# The system will use LayoutLMv3 only
echo "USE_DETECTRON2=false" >> .env
```

### Issue: "Memory error during OCR"
```bash
# Reduce batch size in config
# Edit .env:
echo "OCR_BATCH_SIZE=1" >> .env
echo "MAX_IMAGE_SIZE=2000" >> .env
```

### Issue: "PDF2Image fails"
```bash
# On macOS
brew install poppler

# On Ubuntu
sudo apt-get install poppler-utils

# On Windows
# Download from: https://github.com/oschwartz10612/poppler-windows/releases
# Add bin folder to PATH
```

---

## 📊 Installation Size

| Component | Size | Required |
|-----------|------|----------|
| Core Python packages | ~2GB | Yes |
| PaddleOCR models | ~200MB | Yes |
| EasyOCR models (ar+en) | ~150MB | Yes |
| PyTorch (CPU) | ~200MB | Yes |
| PyTorch (GPU) | ~2GB | No |
| Detectron2 | ~500MB | No |
| LayoutLMv3 models | ~1GB | No |
| Total (minimal) | **~3GB** | - |
| Total (full) | **~6GB** | - |

---

## 🚀 Post-Installation Steps

1. **Configure Environment:**
```bash
# Copy example env file
cp .env.example .env

# Edit with your values
nano .env
```

2. **Add API Keys:**
```bash
# Required for Claude Vision
ANTHROPIC_API_KEY=sk-ant-xxxxx

# Required for embeddings
OPENAI_API_KEY=sk-xxxxx
```

3. **Download OCR Models:**
```bash
# Models will auto-download on first use
# Or pre-download:
python -c "from paddleocr import PaddleOCR; PaddleOCR(use_angle_cls=True, lang='en')"
python -c "import easyocr; easyocr.Reader(['ar', 'en'])"
```

4. **Test Pipeline:**
```bash
# Place a test PDF in data/raw/
# Run pipeline
python run_ocr_pipeline.py --pdf data/raw/test.pdf --output output/test/
```

---

## 💡 Recommended Installation Order

**For beginners:**
1. Install requirements-core.txt
2. Test with a small PDF
3. Add optional features as needed

**For production:**
1. Use Docker for all services
2. Install core requirements in container
3. Configure GPU support if available
4. Set up monitoring and logging

**For development:**
1. Install full requirements
2. Set up pre-commit hooks
3. Configure IDE (VSCode recommended)
4. Enable all logging and debugging

---

## 📚 Additional Resources

- **PaddleOCR**: https://github.com/PaddlePaddle/PaddleOCR
- **EasyOCR**: https://github.com/JaidedAI/EasyOCR
- **Detectron2**: https://github.com/facebookresearch/detectron2
- **PyTorch**: https://pytorch.org/get-started/locally/
- **Docker Desktop**: https://www.docker.com/products/docker-desktop/

---

## ✅ Success Checklist

- [ ] Python 3.11+ installed
- [ ] Virtual environment created
- [ ] Core requirements installed
- [ ] PDF tools (poppler) installed
- [ ] OCR engines working
- [ ] Database services running (Docker)
- [ ] API keys configured
- [ ] Test PDF processed successfully

**Ready to process Iraqi physics textbooks with world-class accuracy!** 🚀