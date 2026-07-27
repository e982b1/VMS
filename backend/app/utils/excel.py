from typing import List, Dict, Any, Optional
from datetime import datetime, date
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from io import BytesIO


class ExcelExporter:
    def __init__(self):
        self.workbook = openpyxl.Workbook()
        self.workbook.remove(self.workbook.active)

    def add_sheet(self, title: str, headers: List[str], data: List[List[Any]]):
        ws = self.workbook.create_sheet(title=title)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)

        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        for row_idx, row_data in enumerate(data, 2):
            for col_idx, value in enumerate(row_data, 1):
                if isinstance(value, (datetime, date)):
                    value = value.strftime("%Y-%m-%d %H:%M:%S")
                elif value is None:
                    value = ""
                ws.cell(row=row_idx, column=col_idx, value=value)

        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

    def export(self) -> BytesIO:
        output = BytesIO()
        self.workbook.save(output)
        output.seek(0)
        return output


class ExcelImporter:
    @staticmethod
    def read_asset_template(file_content: bytes) -> List[Dict[str, Any]]:
        wb = openpyxl.load_workbook(BytesIO(file_content))
        ws = wb.active

        headers = [str(cell.value).strip() if cell.value else '' for cell in ws[1]]
        data = []

        for row in ws.iter_rows(min_row=2, values_only=True):
            if not any(row):
                continue
            item = {}
            for header, value in zip(headers, row):
                if header:
                    # 清理列名并确保值类型正确
                    header = header.strip()
                    if value is not None and isinstance(value, str):
                        value = value.strip()
                    item[header] = value
            data.append(item)

        return data

    @staticmethod
    def read_vulnerability_template(file_content: bytes) -> List[Dict[str, Any]]:
        return ExcelImporter.read_asset_template(file_content)


def export_assets_to_excel(assets: List[Dict[str, Any]]) -> BytesIO:
    exporter = ExcelExporter()
    headers = ["序号", "系统名称", "IP 地址", "URL", "部门", "负责人", "技术栈", "操作系统", "数据库类型", "端口/服务", "系统类型", "创建时间"]
    data = []

    for asset in assets:
        data.append([
            asset.get("idx", ""),
            asset.get("app_system", ""),
            asset.get("ip", ""),
            asset.get("url", ""),
            asset.get("department", ""),
            asset.get("owner_username", ""),
            asset.get("tech_stack", ""),
            asset.get("os", ""),
            asset.get("db_type", ""),
            asset.get("port_service", ""),
            asset.get("system_type", ""),
            asset.get("created_at", ""),
        ])

    exporter.add_sheet("资产列表", headers, data)
    return exporter.export()


def create_asset_template() -> BytesIO:
    exporter = ExcelExporter()
    headers = ["系统名称", "IP 地址", "URL", "部门", "负责人", "技术栈", "操作系统", "数据库类型", "端口/服务", "系统类型"]
    data = [
        ["CRM 系统", "192.168.1.1", "https://crm.example.com", "技术部", "张三", "Vue + Spring Boot", "Linux", "MySQL", "80/HTTP, 443/HTTPS", "internal"],
        ["OA 办公系统", "192.168.1.2;192.168.1.3", "https://oa.example.com", "运营部", "李四", "React + Django", "Windows", "SQL Server", "3306/MySQL, 8080/Tomcat", "internet"],
    ]

    exporter.add_sheet("资产导入模板", headers, data)
    return exporter.export()


def create_vulnerability_template() -> BytesIO:
    exporter = ExcelExporter()
    headers = ["漏洞标题", "描述", "修复建议", "CVE 编号", "来源", "等级", "类型", "影响版本", "资产 IP", "发现日期"]
    data = [
        ["SQL 注入漏洞", "某参数存在 SQL 注入风险", "使用参数化查询或预编译语句", "CVE-2024-0001", "代码审计", "high", "注入", "v1.0.0 - v2.3.1", "192.168.1.1", "2024-01-15"],
        ["XSS 跨站脚本", "用户输入未经过滤直接展示", "对用户输入进行 HTML 实体编码", "CVE-2024-0002", "渗透测试", "medium", "跨站脚本", "v2.0.0", "192.168.1.2", "2024-01-16"],
    ]

    exporter.add_sheet("漏洞导入模板", headers, data)
    return exporter.export()


def export_vulnerabilities_to_excel(vulnerabilities: List[Dict[str, Any]]) -> BytesIO:
    exporter = ExcelExporter()
    headers = ["ID", "漏洞标题", "CVE 编号", "来源", "等级", "类型", "状态", "修复建议", "资产 IP", "发现者", "指派人", "发现日期", "创建时间"]
    data = []

    for vuln in vulnerabilities:
        data.append([
            vuln.get("id"),
            vuln.get("title", ""),
            vuln.get("cve_id", ""),
            vuln.get("source", ""),
            vuln.get("level", ""),
            vuln.get("vuln_type", ""),
            vuln.get("status", ""),
            vuln.get("solution", ""),
            vuln.get("asset_ip", ""),
            vuln.get("discoverer_username", ""),
            vuln.get("assignee_username", ""),
            vuln.get("discovered_at", ""),
            vuln.get("created_at", ""),
        ])

    exporter.add_sheet("漏洞列表", headers, data)
    return exporter.export()
