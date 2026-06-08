-- 软件合规申请表增加字段
-- 执行日期: 2026-05-22

-- 添加新字段到申请表
ALTER TABLE software_compliance_applications
  ADD COLUMN IF NOT EXISTS publisher VARCHAR(200),
  ADD COLUMN IF NOT EXISTS is_open_source BOOLEAN DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS country VARCHAR(50),
  ADD COLUMN IF NOT EXISTS usage_type VARCHAR(50),
  ADD COLUMN IF NOT EXISTS category VARCHAR(50),
  ADD COLUMN IF NOT EXISTS alternatives TEXT,
  ADD COLUMN IF NOT EXISTS remarks TEXT;
