-- PostgreSQL initialization script for Iraqi Physics OCR Pipeline
-- Creates all necessary tables and extensions

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- For fuzzy text matching
CREATE EXTENSION IF NOT EXISTS unaccent; -- For Arabic text normalization
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create schemas
CREATE SCHEMA IF NOT EXISTS ocr;
CREATE SCHEMA IF NOT EXISTS knowledge;
CREATE SCHEMA IF NOT EXISTS memory;

-- ============================================
-- Layer 0: ID System & Versioning Tables
-- ============================================

CREATE TABLE IF NOT EXISTS ocr.content_versions (
    id VARCHAR(255) PRIMARY KEY,
    prefix VARCHAR(50) NOT NULL,
    content_hash CHAR(64) NOT NULL,
    version INT NOT NULL,
    parent_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100) DEFAULT 'system',
    parent_version INT,
    changes JSONB DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'deprecated', 'draft'))
);

CREATE INDEX idx_content_hash ON ocr.content_versions(content_hash);
CREATE INDEX idx_parent_id ON ocr.content_versions(parent_id);
CREATE INDEX idx_created_at ON ocr.content_versions(created_at);
CREATE INDEX idx_status ON ocr.content_versions(status);

CREATE TABLE IF NOT EXISTS ocr.content_lineage (
    child_id VARCHAR(255) NOT NULL,
    parent_id VARCHAR(255) NOT NULL,
    relationship_type VARCHAR(50), -- 'page_of', 'element_of', 'chunk_of'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (child_id, parent_id),
    FOREIGN KEY (child_id) REFERENCES ocr.content_versions(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_id) REFERENCES ocr.content_versions(id) ON DELETE CASCADE
);

-- ============================================
-- Layer 1: OCR Results Storage
-- ============================================

CREATE TABLE IF NOT EXISTS ocr.pages (
    page_id VARCHAR(255) PRIMARY KEY,
    document_id VARCHAR(255) NOT NULL,
    page_num INT NOT NULL,
    width INT NOT NULL,
    height INT NOT NULL,
    dpi INT DEFAULT 300,
    has_text_layer BOOLEAN DEFAULT false,
    raw_text TEXT,
    processed_text TEXT,
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    FOREIGN KEY (page_id) REFERENCES ocr.content_versions(id),
    FOREIGN KEY (document_id) REFERENCES ocr.content_versions(id)
);

CREATE INDEX idx_pages_doc_id ON ocr.pages(document_id);
CREATE INDEX idx_pages_num ON ocr.pages(page_num);

CREATE TABLE IF NOT EXISTS ocr.text_regions (
    region_id VARCHAR(255) PRIMARY KEY,
    page_id VARCHAR(255) NOT NULL,
    text TEXT NOT NULL,
    bbox_x1 INT,
    bbox_y1 INT,
    bbox_x2 INT,
    bbox_y2 INT,
    confidence FLOAT,
    language VARCHAR(10), -- 'ar', 'en', 'mixed'
    engine VARCHAR(50), -- 'paddleocr', 'easyocr', 'claude', 'ensemble'
    reading_order INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    FOREIGN KEY (region_id) REFERENCES ocr.content_versions(id),
    FOREIGN KEY (page_id) REFERENCES ocr.pages(page_id)
);

CREATE INDEX idx_regions_page ON ocr.text_regions(page_id);
CREATE INDEX idx_regions_confidence ON ocr.text_regions(confidence);
CREATE INDEX idx_regions_lang ON ocr.text_regions(language);

-- ============================================
-- Layer 2: Layout Elements
-- ============================================

CREATE TABLE IF NOT EXISTS ocr.layout_elements (
    element_id VARCHAR(255) PRIMARY KEY,
    page_id VARCHAR(255) NOT NULL,
    element_type VARCHAR(50) NOT NULL, -- 'text', 'heading', 'figure', 'table', 'formula'
    content TEXT,
    bbox_x1 INT,
    bbox_y1 INT,
    bbox_x2 INT,
    bbox_y2 INT,
    confidence FLOAT,
    reading_order INT,
    parent_element_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    FOREIGN KEY (element_id) REFERENCES ocr.content_versions(id),
    FOREIGN KEY (page_id) REFERENCES ocr.pages(page_id),
    FOREIGN KEY (parent_element_id) REFERENCES ocr.layout_elements(element_id)
);

CREATE INDEX idx_elements_page ON ocr.layout_elements(page_id);
CREATE INDEX idx_elements_type ON ocr.layout_elements(element_type);
CREATE INDEX idx_elements_order ON ocr.layout_elements(reading_order);

-- ============================================
-- Layer 3: Formulas
-- ============================================

CREATE TABLE IF NOT EXISTS ocr.formulas (
    formula_id VARCHAR(255) PRIMARY KEY,
    page_id VARCHAR(255) NOT NULL,
    element_id VARCHAR(255),
    latex TEXT NOT NULL,
    normalized_latex TEXT,
    sympy_representation TEXT,
    formula_type VARCHAR(50), -- 'inline', 'display', 'equation', 'expression'
    confidence FLOAT,
    is_valid BOOLEAN DEFAULT true,
    bbox_x1 INT,
    bbox_y1 INT,
    bbox_x2 INT,
    bbox_y2 INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    FOREIGN KEY (formula_id) REFERENCES ocr.content_versions(id),
    FOREIGN KEY (page_id) REFERENCES ocr.pages(page_id),
    FOREIGN KEY (element_id) REFERENCES ocr.layout_elements(element_id)
);

CREATE INDEX idx_formulas_page ON ocr.formulas(page_id);
CREATE INDEX idx_formulas_type ON ocr.formulas(formula_type);
CREATE INDEX idx_formulas_valid ON ocr.formulas(is_valid);

-- ============================================
-- Layer 4: Pedagogical Chunks
-- ============================================

CREATE TABLE IF NOT EXISTS knowledge.chunks (
    chunk_id VARCHAR(255) PRIMARY KEY,
    document_id VARCHAR(255) NOT NULL,
    chunk_text TEXT NOT NULL,
    chunk_number INT,
    learning_objective TEXT,
    bloom_level VARCHAR(20), -- 'remember', 'understand', 'apply', 'analyze', 'evaluate', 'create'
    topics TEXT[],
    prerequisites TEXT[],
    token_count INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    FOREIGN KEY (chunk_id) REFERENCES ocr.content_versions(id),
    FOREIGN KEY (document_id) REFERENCES ocr.content_versions(id)
);

CREATE INDEX idx_chunks_doc ON knowledge.chunks(document_id);
CREATE INDEX idx_chunks_bloom ON knowledge.chunks(bloom_level);
CREATE INDEX idx_chunks_topics ON knowledge.chunks USING GIN(topics);

-- Chunk to element mapping (many-to-many)
CREATE TABLE IF NOT EXISTS knowledge.chunk_elements (
    chunk_id VARCHAR(255) NOT NULL,
    element_id VARCHAR(255) NOT NULL,
    PRIMARY KEY (chunk_id, element_id),
    FOREIGN KEY (chunk_id) REFERENCES knowledge.chunks(chunk_id),
    FOREIGN KEY (element_id) REFERENCES ocr.layout_elements(element_id)
);

-- ============================================
-- Layer 5: Vector Embeddings
-- ============================================

CREATE TABLE IF NOT EXISTS knowledge.embeddings (
    embedding_id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    content_id VARCHAR(255) NOT NULL,
    content_type VARCHAR(50), -- 'chunk', 'element', 'formula'
    embedding vector(768), -- Dimension for sentence-transformers
    embedding_model VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    FOREIGN KEY (content_id) REFERENCES ocr.content_versions(id)
);

CREATE INDEX idx_embeddings_content ON knowledge.embeddings(content_id);
CREATE INDEX idx_embeddings_vector ON knowledge.embeddings USING ivfflat (embedding vector_cosine_ops);

-- ============================================
-- Layer 6: Knowledge Graph Nodes
-- ============================================

CREATE TABLE IF NOT EXISTS knowledge.concepts (
    concept_id VARCHAR(255) PRIMARY KEY,
    concept_name VARCHAR(500) NOT NULL,
    concept_type VARCHAR(50), -- 'principle', 'law', 'formula', 'definition', 'example'
    description TEXT,
    source_ids TEXT[],
    importance_score FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    FOREIGN KEY (concept_id) REFERENCES ocr.content_versions(id)
);

CREATE INDEX idx_concepts_name ON knowledge.concepts(concept_name);
CREATE INDEX idx_concepts_type ON knowledge.concepts(concept_type);
CREATE INDEX idx_concepts_importance ON knowledge.concepts(importance_score DESC);

-- Concept relationships
CREATE TABLE IF NOT EXISTS knowledge.concept_relations (
    relation_id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    source_concept_id VARCHAR(255) NOT NULL,
    target_concept_id VARCHAR(255) NOT NULL,
    relation_type VARCHAR(50), -- 'prerequisite', 'related_to', 'example_of', 'derives_from'
    strength FLOAT DEFAULT 1.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    FOREIGN KEY (source_concept_id) REFERENCES knowledge.concepts(concept_id),
    FOREIGN KEY (target_concept_id) REFERENCES knowledge.concepts(concept_id)
);

CREATE INDEX idx_relations_source ON knowledge.concept_relations(source_concept_id);
CREATE INDEX idx_relations_target ON knowledge.concept_relations(target_concept_id);
CREATE INDEX idx_relations_type ON knowledge.concept_relations(relation_type);

-- ============================================
-- Layer 7: Memory Systems
-- ============================================

-- Student profiles (long-term memory)
CREATE TABLE IF NOT EXISTS memory.student_profiles (
    student_id VARCHAR(255) PRIMARY KEY,
    mastery JSONB DEFAULT '{}',
    error_patterns JSONB DEFAULT '[]',
    learning_preferences JSONB DEFAULT '{}',
    weak_areas JSONB DEFAULT '[]',
    strong_areas JSONB DEFAULT '[]',
    study_history JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_profiles_updated ON memory.student_profiles(updated_at);

-- Chat sessions (short-term memory)
CREATE TABLE IF NOT EXISTS memory.chat_sessions (
    session_id VARCHAR(255) PRIMARY KEY,
    student_id VARCHAR(255),
    started_at TIMESTAMP NOT NULL,
    ended_at TIMESTAMP,
    message_count INT DEFAULT 0,
    concepts_discussed JSONB,
    summary TEXT,
    FOREIGN KEY (student_id) REFERENCES memory.student_profiles(student_id)
);

CREATE INDEX idx_sessions_student ON memory.chat_sessions(student_id);
CREATE INDEX idx_sessions_started ON memory.chat_sessions(started_at);

-- Individual messages
CREATE TABLE IF NOT EXISTS memory.chat_messages (
    message_id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL, -- 'user', 'assistant'
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}',
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES memory.chat_sessions(session_id)
);

CREATE INDEX idx_messages_session ON memory.chat_messages(session_id);
CREATE INDEX idx_messages_timestamp ON memory.chat_messages(timestamp);

-- ============================================
-- Quality Metrics Tables
-- ============================================

CREATE TABLE IF NOT EXISTS ocr.quality_metrics (
    metric_id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    content_id VARCHAR(255) NOT NULL,
    metric_type VARCHAR(50), -- 'cer', 'wer', 'layout_f1', 'formula_accuracy'
    value FLOAT NOT NULL,
    threshold FLOAT,
    passed BOOLEAN,
    measured_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_metrics_content ON ocr.quality_metrics(content_id);
CREATE INDEX idx_metrics_type ON ocr.quality_metrics(metric_type);
CREATE INDEX idx_metrics_passed ON ocr.quality_metrics(passed);

-- ============================================
-- Audit Log
-- ============================================

CREATE TABLE IF NOT EXISTS ocr.audit_log (
    log_id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    event_type VARCHAR(100) NOT NULL,
    content_id VARCHAR(255),
    user_id VARCHAR(255),
    details JSONB DEFAULT '{}',
    ip_address VARCHAR(45),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_timestamp ON ocr.audit_log(timestamp DESC);
CREATE INDEX idx_audit_event ON ocr.audit_log(event_type);
CREATE INDEX idx_audit_content ON ocr.audit_log(content_id);

-- ============================================
-- Functions and Triggers
-- ============================================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Trigger for student_profiles
CREATE TRIGGER update_student_profiles_updated_at
    BEFORE UPDATE ON memory.student_profiles
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Function to calculate cosine similarity
CREATE OR REPLACE FUNCTION cosine_similarity(a vector, b vector)
RETURNS float AS $$
BEGIN
    RETURN 1 - (a <=> b);
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- ============================================
-- Initial Data
-- ============================================

-- Insert default configuration
INSERT INTO ocr.content_versions (id, prefix, content_hash, version, metadata)
VALUES ('system:config:v1', 'system', 'config_hash_placeholder', 1,
        '{"type": "configuration", "description": "System configuration"}')
ON CONFLICT DO NOTHING;

-- Grant permissions
GRANT ALL PRIVILEGES ON SCHEMA ocr TO admin;
GRANT ALL PRIVILEGES ON SCHEMA knowledge TO admin;
GRANT ALL PRIVILEGES ON SCHEMA memory TO admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA ocr TO admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA knowledge TO admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA memory TO admin;

-- Success message
DO $$
BEGIN
    RAISE NOTICE 'Database initialization completed successfully!';
    RAISE NOTICE 'Schemas created: ocr, knowledge, memory';
    RAISE NOTICE 'Extensions enabled: vector, pg_trgm, unaccent, uuid-ossp';
END $$;