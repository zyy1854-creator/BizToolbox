-- BizToolbox 数据库迁移脚本
-- 执行日期: 2026-05-22
-- 功能: 用户停用功能 + 软件合规查询功能

-- ============================================
-- Phase 2: 用户停用功能
-- ============================================

-- 1. 为 users 表添加字段
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMP WITH TIME ZONE;

-- 2. 更新现有用户数据
UPDATE users SET is_active = TRUE WHERE is_active IS NULL;
UPDATE users SET last_login_at = created_at WHERE last_login_at IS NULL;

-- ============================================
-- Phase 3: 软件合规查询功能
-- ============================================

-- 3. 创建软件合规清单表
CREATE TABLE IF NOT EXISTS software_compliance (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    version VARCHAR(100),
    publisher VARCHAR(200),
    is_open_source BOOLEAN DEFAULT FALSE,
    country VARCHAR(50),
    usage TEXT,
    usage_type VARCHAR(50),
    category VARCHAR(50),
    alternatives TEXT,
    remarks TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 4. 创建软件合规申请表
CREATE TABLE IF NOT EXISTS software_compliance_applications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    software_name VARCHAR(200) NOT NULL,
    version VARCHAR(100),
    usage TEXT,
    reason TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    reviewer_id INTEGER REFERENCES users(id),
    review_comment TEXT,
    reviewed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 5. 创建索引
CREATE INDEX IF NOT EXISTS idx_software_compliance_name ON software_compliance(name);
CREATE INDEX IF NOT EXISTS idx_applications_user ON software_compliance_applications(user_id);
CREATE INDEX IF NOT EXISTS idx_applications_status ON software_compliance_applications(status);

-- ============================================
-- 验证
-- ============================================

-- 验证 users 表字段
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'users' AND column_name IN ('is_active', 'last_login_at');

-- 验证新表
SELECT table_name FROM information_schema.tables
WHERE table_name LIKE 'software_compliance%';
