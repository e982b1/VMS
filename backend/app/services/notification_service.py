import aiosmtplib
import hmac
import hashlib
import base64
import time
import json
import urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Optional, Any
from datetime import datetime
import logging
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, config=None):
        self.config = config
    
    async def send_email(
        self, 
        to: List[str], 
        subject: str, 
        content: str,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_password: str,
        smtp_from: str,
        use_html: bool = False
    ) -> bool:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = smtp_from
            msg["To"] = ", ".join(to)
            
            if use_html:
                msg.attach(MIMEText(content, "html", "utf-8"))
            else:
                msg.attach(MIMEText(content, "plain", "utf-8"))
            
            await aiosmtplib.send(
                msg,
                hostname=smtp_host,
                port=smtp_port,
                username=smtp_user,
                password=smtp_password,
                start_tls=True
            )
            
            logger.info(f"邮件发送成功：{to}")
            return True
            
        except Exception as e:
            logger.error(f"邮件发送失败：{e}")
            return False
    
    async def send_dingtalk(
        self, 
        webhook_url: str, 
        content: dict,
        secret: Optional[str] = None
    ) -> bool:
        try:
            import httpx
            
            timestamp = str(round(time.time() * 1000))
            
            if secret:
                secret_enc = secret.encode('utf-8')
                string_to_sign = f"{timestamp}\n{secret}"
                string_to_sign_enc = string_to_sign.encode('utf-8')
                hmac_code = hmac.new(
                    secret_enc, 
                    string_to_sign_enc, 
                    digestmod=hashlib.sha256
                ).digest()
                sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
                webhook_url = f"{webhook_url}&timestamp={timestamp}&sign={sign}"
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    webhook_url,
                    json=content,
                    headers={"Content-Type": "application/json; charset=utf-8"},
                    timeout=30
                )
                
                result = response.json()
                if result.get("errcode") == 0:
                    logger.info("钉钉消息发送成功")
                    return True
                else:
                    logger.error(f"钉钉消息发送失败：{result}")
                    return False
                    
        except Exception as e:
            logger.error(f"钉钉消息发送失败：{e}")
            return False
    
    async def send_scan_complete_notification(
        self,
        db: Session,
        user_id: int,
        task_name: str,
        task_id: int,
        status: str,
        start_time: Optional[datetime],
        end_time: Optional[datetime],
        vuln_count: Optional[int] = None,
        error_message: Optional[str] = None,
        receivers: Optional[List[str]] = None,
        channels: Optional[List[str]] = None,
        smtp_config: Optional[dict] = None,
        dingtalk_config: Optional[dict] = None
    ) -> None:
        from app.routers.notifications_internal import create_notification
        
        subject = f"[VMS] 扫描任务完成通知 - {task_name}"
        
        if status == "completed":
            email_content = self._generate_success_email(
                task_name, task_id, start_time, end_time, vuln_count
            )
            dingtalk_content = self._generate_success_dingtalk(
                task_name, task_id, end_time, vuln_count
            )
            internal_title = f"✅ 扫描任务已完成：{task_name}"
            internal_content = f"扫描任务 {task_name} 已完成，共发现 {vuln_count or 0} 个漏洞。"
            notification_type = "success"
        else:
            email_content = self._generate_failure_email(
                task_name, task_id, start_time, error_message
            )
            dingtalk_content = self._generate_failure_dingtalk(
                task_name, task_id, error_message
            )
            internal_title = f"❌ 扫描任务失败：{task_name}"
            internal_content = f"扫描任务 {task_name} 执行失败：{error_message or '未知错误'}"
            notification_type = "error"
        
        create_notification(
            db=db,
            user_id=user_id,
            title=internal_title,
            content=internal_content,
            notification_type=notification_type,
            scanner_task_id=task_id
        )
        
        if channels:
            if "email" in channels and smtp_config and smtp_config.get("smtp_enabled"):
                if receivers:
                    await self.send_email(
                        to=receivers,
                        subject=subject,
                        content=email_content,
                        smtp_host=smtp_config["smtp_host"],
                        smtp_port=smtp_config["smtp_port"],
                        smtp_user=smtp_config["smtp_user"],
                        smtp_password=smtp_config["smtp_password"],
                        smtp_from=smtp_config["smtp_from"],
                        use_html=True
                    )
            
            if "dingtalk" in channels and dingtalk_config and dingtalk_config.get("dingtalk_enabled"):
                await self.send_dingtalk(
                    webhook_url=dingtalk_config["dingtalk_webhook"],
                    content=dingtalk_content,
                    secret=dingtalk_config.get("dingtalk_secret")
                )
        else:
            logger.warning("未指定通知渠道")
    
    def _generate_success_email(
        self,
        task_name: str,
        task_id: int,
        start_time: Optional[datetime],
        end_time: Optional[datetime],
        vuln_count: Optional[int]
    ) -> str:
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6;">
            <h2 style="color: #28a745;">✅ 扫描任务完成</h2>
            <table style="border-collapse: collapse; width: 100%; max-width: 600px;">
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">任务名称</td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{task_name}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">任务 ID</td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{task_id}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">任务状态</td>
                    <td style="padding: 8px; border: 1px solid #ddd; color: #28a745;">✅ 已完成</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">开始时间</td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{start_time.strftime('%Y-%m-%d %H:%M:%S') if start_time else 'N/A'}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">结束时间</td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{end_time.strftime('%Y-%m-%d %H:%M:%S') if end_time else 'N/A'}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">发现漏洞</td>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold; color: #dc3545;">{vuln_count if vuln_count is not None else 0} 个</td>
                </tr>
            </table>
            <p style="margin-top: 20px; color: #6c757d; font-size: 12px;">
                此邮件由 VMS 系统自动发送，请勿回复。
            </p>
        </body>
        </html>
        """
        return html
    
    def _generate_failure_email(
        self,
        task_name: str,
        task_id: int,
        start_time: Optional[datetime],
        error_message: Optional[str]
    ) -> str:
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6;">
            <h2 style="color: #dc3545;">❌ 扫描任务失败</h2>
            <table style="border-collapse: collapse; width: 100%; max-width: 600px;">
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">任务名称</td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{task_name}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">任务 ID</td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{task_id}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">任务状态</td>
                    <td style="padding: 8px; border: 1px solid #ddd; color: #dc3545;">❌ 失败</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">开始时间</td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{start_time.strftime('%Y-%m-%d %H:%M:%S') if start_time else 'N/A'}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">错误信息</td>
                    <td style="padding: 8px; border: 1px solid #ddd; color: #dc3545;">{error_message or '未知错误'}</td>
                </tr>
            </table>
            <p style="margin-top: 20px; color: #6c757d; font-size: 12px;">
                此邮件由 VMS 系统自动发送，请勿回复。
            </p>
        </body>
        </html>
        """
        return html
    
    def _generate_success_dingtalk(
        self,
        task_name: str,
        task_id: int,
        end_time: Optional[datetime],
        vuln_count: Optional[int]
    ) -> dict:
        return {
            "msgtype": "markdown",
            "markdown": {
                "title": f"扫描任务完成 - {task_name}",
                "text": f"""## ✅ 扫描任务完成

- **任务名称**: {task_name}
- **任务 ID**: {task_id}
- **任务状态**: ✅ 已完成
- **结束时间**: {end_time.strftime('%Y-%m-%d %H:%M:%S') if end_time else 'N/A'}
- **发现漏洞**: {vuln_count if vuln_count is not None else 0} 个
"""
            }
        }
    
    def _generate_failure_dingtalk(
        self,
        task_name: str,
        task_id: int,
        error_message: Optional[str]
    ) -> dict:
        return {
            "msgtype": "markdown",
            "markdown": {
                "title": f"扫描任务失败 - {task_name}",
                "text": f"""## ❌ 扫描任务失败

- **任务名称**: {task_name}
- **任务 ID**: {task_id}
- **任务状态**: ❌ 失败
- **错误信息**: {error_message or '未知错误'}
"""
            }
        }


notification_service = NotificationService()
