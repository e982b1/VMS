-- MySQL 初始化脚本
-- 设置字符集
SET NAMES utf8mb4;

-- 确保数据库使用正确的字符集
ALTER DATABASE vms CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 设置用户权限
GRANT ALL PRIVILEGES ON vms.* TO 'vms_user'@'%' IDENTIFIED BY 'vms_pass';
GRANT ALL PRIVILEGES ON vms.* TO 'root'@'localhost' IDENTIFIED BY 'root123';
GRANT ALL PRIVILEGES ON vms.* TO 'root'@'%' IDENTIFIED BY 'root123';

FLUSH PRIVILEGES;
