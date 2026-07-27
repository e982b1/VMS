import sys
sys.path.insert(0, '.')

from app.database import engine, Base, SessionLocal
from app.models import User, UserRole
from app.models.dictionary import DataDictionary
from app.utils.security import get_password_hash


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # 初始化用户
        existing_admin = db.query(User).filter(User.username == 'admin').first()
        if not existing_admin:
            admin = User(
                username='admin',
                email='admin@example.com',
                password=get_password_hash('Admin123*'),
                role=UserRole.ADMIN.value,
                department='IT'
            )
            db.add(admin)

        existing_security = db.query(User).filter(User.username == 'security').first()
        if not existing_security:
            security = User(
                username='security',
                email='security@example.com',
                password=get_password_hash('Security123*'),
                role=UserRole.SECURITY.value,
                department='安全部'
            )
            db.add(security)

        existing_developer = db.query(User).filter(User.username == 'developer').first()
        if not existing_developer:
            developer = User(
                username='developer',
                email='developer@example.com',
                password=get_password_hash('Developer123*'),
                role=UserRole.DEVELOPER.value,
                department='研发部'
            )
            db.add(developer)

        db.commit()

        # 初始化数据字典
        if db.query(DataDictionary).count() == 0:
            dictionaries = [
                # 漏洞等级
                {"category": "vuln_level", "name": "严重", "code": "critical", "sort_order": 1},
                {"category": "vuln_level", "name": "高危", "code": "high", "sort_order": 2},
                {"category": "vuln_level", "name": "中危", "code": "medium", "sort_order": 3},
                {"category": "vuln_level", "name": "低危", "code": "low", "sort_order": 4},
                {"category": "vuln_level", "name": "信息", "code": "info", "sort_order": 5},
                
                # 漏洞状态
                {"category": "vuln_status", "name": "已提交", "code": "submitted", "sort_order": 1},
                {"category": "vuln_status", "name": "已分派", "code": "assigned", "sort_order": 2},
                {"category": "vuln_status", "name": "修复中", "code": "fixing", "sort_order": 3},
                {"category": "vuln_status", "name": "待复测", "code": "retest", "sort_order": 4},
                {"category": "vuln_status", "name": "已关闭", "code": "closed", "sort_order": 5},
                
                # 漏洞类型
                {"category": "vuln_type", "name": "SQL注入", "code": "sql_injection", "sort_order": 1},
                {"category": "vuln_type", "name": "XSS跨站脚本", "code": "xss", "sort_order": 2},
                {"category": "vuln_type", "name": "CSRF跨站请求伪造", "code": "csrf", "sort_order": 3},
                {"category": "vuln_type", "name": "文件上传漏洞", "code": "file_upload", "sort_order": 4},
                {"category": "vuln_type", "name": "文件包含漏洞", "code": "file_include", "sort_order": 5},
                {"category": "vuln_type", "name": "命令执行", "code": "command_execution", "sort_order": 6},
                {"category": "vuln_type", "name": "代码执行", "code": "code_execution", "sort_order": 7},
                {"category": "vuln_type", "name": "敏感信息泄露", "code": "info_disclosure", "sort_order": 8},
                {"category": "vuln_type", "name": "身份认证绕过", "code": "auth_bypass", "sort_order": 9},
                {"category": "vuln_type", "name": "权限提升", "code": "privilege_escalation", "sort_order": 10},
                {"category": "vuln_type", "name": "业务逻辑漏洞", "code": "business_logic", "sort_order": 11},
                {"category": "vuln_type", "name": "未授权访问", "code": "unauthorized_access", "sort_order": 12},
                {"category": "vuln_type", "name": "弱口令", "code": "weak_password", "sort_order": 13},
                {"category": "vuln_type", "name": "暴力破解", "code": "brute_force", "sort_order": 14},
                {"category": "vuln_type", "name": "敏感文件下载", "code": "file_download", "sort_order": 15},
                
                # 漏洞来源
                {"category": "vuln_source", "name": "人工发现", "code": "manual", "sort_order": 1},
                {"category": "vuln_source", "name": "漏洞扫描器", "code": "scanner", "sort_order": 2},
                {"category": "vuln_source", "name": "渗透测试", "code": "pentest", "sort_order": 3},
                {"category": "vuln_source", "name": "代码审计", "code": "code_review", "sort_order": 4},
                {"category": "vuln_source", "name": "威胁情报", "code": "threat_intel", "sort_order": 5},
                {"category": "vuln_source", "name": "用户举报", "code": "user_report", "sort_order": 6},
                {"category": "vuln_source", "name": "0day监测", "code": "0day_monitor", "sort_order": 7},
                {"category": "vuln_source", "name": "Bug bounty", "code": "bug_bounty", "sort_order": 8},
                
                # 操作系统
                {"category": "os_type", "name": "Windows Server 2022", "code": "win2022", "sort_order": 1},
                {"category": "os_type", "name": "Windows Server 2019", "code": "win2019", "sort_order": 2},
                {"category": "os_type", "name": "Windows Server 2016", "code": "win2016", "sort_order": 3},
                {"category": "os_type", "name": "CentOS 7", "code": "centos7", "sort_order": 10},
                {"category": "os_type", "name": "CentOS 8", "code": "centos8", "sort_order": 11},
                {"category": "os_type", "name": "Rocky Linux 8", "code": "rocky8", "sort_order": 12},
                {"category": "os_type", "name": "Ubuntu 22.04", "code": "ubuntu2204", "sort_order": 20},
                {"category": "os_type", "name": "Ubuntu 20.04", "code": "ubuntu2004", "sort_order": 21},
                {"category": "os_type", "name": "Debian 11", "code": "debian11", "sort_order": 25},
                {"category": "os_type", "name": "Debian 12", "code": "debian12", "sort_order": 26},
                {"category": "os_type", "name": "RHEL 8", "code": "rhel8", "sort_order": 30},
                {"category": "os_type", "name": "RHEL 9", "code": "rhel9", "sort_order": 31},
                
                # 数据库类型
                {"category": "db_type", "name": "MySQL", "code": "mysql", "sort_order": 1},
                {"category": "db_type", "name": "MySQL 8.0", "code": "mysql80", "sort_order": 2},
                {"category": "db_type", "name": "MariaDB", "code": "mariadb", "sort_order": 3},
                {"category": "db_type", "name": "PostgreSQL", "code": "postgresql", "sort_order": 10},
                {"category": "db_type", "name": "Oracle", "code": "oracle", "sort_order": 20},
                {"category": "db_type", "name": "SQL Server", "code": "sqlserver", "sort_order": 30},
                {"category": "db_type", "name": "Redis", "code": "redis", "sort_order": 40},
                {"category": "db_type", "name": "MongoDB", "code": "mongodb", "sort_order": 50},
                {"category": "db_type", "name": "Elasticsearch", "code": "elasticsearch", "sort_order": 60},
                
                # 技术栈
                {"category": "tech_stack", "name": "Java", "code": "java", "sort_order": 1},
                {"category": "tech_stack", "name": "Spring Boot", "code": "springboot", "sort_order": 2},
                {"category": "tech_stack", "name": "Python", "code": "python", "sort_order": 10},
                {"category": "tech_stack", "name": "Django", "code": "django", "sort_order": 11},
                {"category": "tech_stack", "name": "Flask", "code": "flask", "sort_order": 12},
                {"category": "tech_stack", "name": "FastAPI", "code": "fastapi", "sort_order": 13},
                {"category": "tech_stack", "name": "Node.js", "code": "nodejs", "sort_order": 20},
                {"category": "tech_stack", "name": "React", "code": "react", "sort_order": 30},
                {"category": "tech_stack", "name": "Vue.js", "code": "vuejs", "sort_order": 31},
                {"category": "tech_stack", "name": "PHP", "code": "php", "sort_order": 40},
                {"category": "tech_stack", "name": "Laravel", "code": "laravel", "sort_order": 41},
                {"category": "tech_stack", "name": "Nginx", "code": "nginx", "sort_order": 60},
                {"category": "tech_stack", "name": "Apache", "code": "apache", "sort_order": 61},
                
                # 部门
                {"category": "department", "name": "技术部", "code": "tech", "sort_order": 1},
                {"category": "department", "name": "运维部", "code": "ops", "sort_order": 2},
                {"category": "department", "name": "安全部", "code": "security", "sort_order": 3},
                {"category": "department", "name": "开发部", "code": "dev", "sort_order": 4},
                {"category": "department", "name": "测试部", "code": "qa", "sort_order": 5},
                {"category": "department", "name": "产品部", "code": "product", "sort_order": 6},
                {"category": "department", "name": "运营部", "code": "operations", "sort_order": 7},
                {"category": "department", "name": "财务部", "code": "finance", "sort_order": 9},
            ]
            
            for data in dictionaries:
                item = DataDictionary(**data, is_active=1)
                db.add(item)
            
            db.commit()
            print(f'Initialized {len(dictionaries)} dictionary entries')

        print('Database initialized successfully!')
        print('Default users:')
        print('  admin / Admin123*')
        print('  security / Security123*')
        print('  developer / Developer123*')

    except Exception as e:
        print(f'Error: {e}')
        db.rollback()
    finally:
        db.close()


if __name__ == '__main__':
    init_db()
