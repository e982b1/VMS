import httpx
import base64
from typing import Optional, Dict, Any, List, Union
from datetime import datetime
from app.config import settings
from app.models.scanner import ScannerType


class RSASClient:
    """绿盟 RSAS 扫描器 API 客户端"""
    
    def __init__(self, base_url: str, username: str, password: str):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.password = password
        self._client: Optional[httpx.AsyncClient] = None
    
    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            timeout=30.0,
            verify=False,  # 扫描器通常使用自签名证书
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._client:
            await self._client.aclose()
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """获取 Basic 认证头"""
        credentials = f"{self.username}:{self.password}"
        encoded = base64.b64encode(credentials.encode('utf-8')).decode('utf-8')
        return {
            "Authorization": f"Basic {encoded}",
            "Content-Type": "application/json"
        }
    
    async def test_connection(self) -> Dict[str, Any]:
        """测试连接并获取系统状态"""
        url = f"{self.base_url}/api/system/status"
        
        try:
            response = await self._client.get(url, headers=self._get_auth_headers())
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    scanner_info = data.get('data', {})
                    return {
                        "success": True,
                        "message": "连接成功",
                        "scanner_info": {
                            "device_name": scanner_info.get('device_name', ''),
                            "device_type": scanner_info.get('device_type', ''),
                            "version": scanner_info.get('version', ''),
                            "product_ip": scanner_info.get('product_ip', []),
                            "task_running": scanner_info.get('task_running', 0)
                        }
                    }
                else:
                    return {
                        "success": False,
                        "message": f"API 返回错误：{data.get('ret_msg', 'Unknown error')}"
                    }
            elif response.status_code == 401:
                return {
                    "success": False,
                    "message": "认证失败：用户名或密码错误"
                }
            else:
                return {
                    "success": False,
                    "message": f"连接失败：HTTP {response.status_code}"
                }
        except httpx.ConnectTimeout:
            return {
                "success": False,
                "message": "连接超时：无法访问扫描器"
            }
        except httpx.ConnectError:
            return {
                "success": False,
                "message": "连接错误：扫描器不可达"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"未知错误：{str(e)}"
            }
    
    async def get_system_templates(self, template_type: str = "sysvuln") -> List[Dict[str, Any]]:
        """获取系统漏洞模板列表"""
        url = f"{self.base_url}/api/template/{template_type}/list"
        
        try:
            response = await self._client.get(url, headers=self._get_auth_headers())
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return data.get('data', [])
            return []
        except Exception:
            return []
    
    async def create_vuln_task(
        self,
        name: str,
        targets: str,
        template_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """创建漏洞扫描任务"""
        url = f"{self.base_url}/api/task/vul/create"
        
        params = {
            "tName": name,
            "tTargets": targets
        }
        
        if template_id:
            params["tTemplateId"] = template_id
        
        try:
            response = await self._client.post(
                url,
                headers=self._get_auth_headers(),
                params=params
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return {
                        "success": True,
                        "task_id": data.get('data', {}).get('task_id'),
                        "message": "任务创建成功"
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('ret_msg', '创建任务失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"创建任务失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"创建任务异常：{str(e)}"
            }
    
    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """获取任务状态"""
        url = f"{self.base_url}/api/task/status/{task_id}"
        
        try:
            response = await self._client.get(
                url,
                headers=self._get_auth_headers()
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return {
                        "success": True,
                        "data": data.get('data', {})
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('ret_msg', '获取任务状态失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"获取任务状态失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"获取任务状态异常：{str(e)}"
            }
    
    async def get_task_list(
        self,
        task_type: Optional[int] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """获取任务列表"""
        url = f"{self.base_url}/api/task/list"
        
        params = {
            "page": page,
            "page_size": page_size
        }
        
        if task_type:
            params["type"] = task_type
        
        try:
            response = await self._client.get(
                url,
                headers=self._get_auth_headers(),
                params=params
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return {
                        "success": True,
                        "data": data.get('data', {})
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('ret_msg', '获取任务列表失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"获取任务列表失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"获取任务列表异常：{str(e)}"
            }
    
    async def pause_task(self, task_id: str) -> Dict[str, Any]:
        """暂停任务"""
        url = f"{self.base_url}/api/task/pause/{task_id}"
        
        try:
            response = await self._client.post(
                url,
                headers=self._get_auth_headers()
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return {"success": True, "message": "任务暂停成功"}
                else:
                    return {
                        "success": False,
                        "message": data.get('ret_msg', '暂停任务失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"暂停任务失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"暂停任务异常：{str(e)}"
            }
    
    async def resume_task(self, task_id: str) -> Dict[str, Any]:
        """继续任务"""
        url = f"{self.base_url}/api/task/resume/{task_id}"
        
        try:
            response = await self._client.post(
                url,
                headers=self._get_auth_headers()
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return {"success": True, "message": "任务继续成功"}
                else:
                    return {
                        "success": False,
                        "message": data.get('ret_msg', '继续任务失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"继续任务失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"继续任务异常：{str(e)}"
            }
    
    async def stop_task(self, task_id: str) -> Dict[str, Any]:
        """停止任务"""
        url = f"{self.base_url}/api/task/stop/{task_id}"
        
        try:
            response = await self._client.post(
                url,
                headers=self._get_auth_headers()
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return {"success": True, "message": "任务停止成功"}
                else:
                    return {
                        "success": False,
                        "message": data.get('ret_msg', '停止任务失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"停止任务失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"停止任务异常：{str(e)}"
            }
    
    async def delete_task(self, task_id: str) -> Dict[str, Any]:
        """删除任务"""
        url = f"{self.base_url}/api/task/delete/{task_id}"
        
        try:
            response = await self._client.post(
                url,
                headers=self._get_auth_headers()
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return {"success": True, "message": "任务删除成功"}
                else:
                    return {
                        "success": False,
                        "message": data.get('ret_msg', '删除任务失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"删除任务失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"删除任务异常：{str(e)}"
            }
    
    async def get_task_result(self, task_id: str, targets: Optional[str] = None) -> Dict[str, Any]:
        """获取任务结果"""
        url = f"{self.base_url}/api/report/task/{task_id}"
        
        params = {}
        if targets:
            params["targets"] = targets
        
        try:
            response = await self._client.get(
                url,
                headers=self._get_auth_headers(),
                params=params
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return {
                        "success": True,
                        "data": data.get('data', {})
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('ret_msg', '获取任务结果失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"获取任务结果失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"获取任务结果异常：{str(e)}"
            }
    
    async def get_active_tasks(self) -> Dict[str, Any]:
        """获取正在运行的任务列表"""
        url = f"{self.base_url}/api/task/active_list"
        
        try:
            response = await self._client.get(
                url,
                headers=self._get_auth_headers()
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return {
                        "success": True,
                        "data": data.get('data', {})
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('ret_msg', '获取活动任务列表失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"获取活动任务列表失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"获取活动任务列表异常：{str(e)}"
            }
    
    async def get_task_vul_list(self, task_id: str) -> Dict[str, Any]:
        """获取扫描任务的漏洞列表"""
        url = f"{self.base_url}/api/task/vul/list/{task_id}"
        
        try:
            response = await self._client.get(
                url,
                headers=self._get_auth_headers()
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ret_code') == 0:
                    return {
                        "success": True,
                        "data": data.get('data', [])
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('ret_msg', '获取漏洞列表失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"获取漏洞列表失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"获取漏洞列表异常：{str(e)}"
            }


def create_scanner_client(
    scanner_ip: str, 
    port: int, 
    username: str, 
    password: str,
    scanner_type: str = ScannerType.RSAS.value
) -> Union[RSASClient, 'HIDSClient']:
    """创建扫描器客户端"""
    base_url = f"https://{scanner_ip}:{port}"
    
    if scanner_type == ScannerType.HIDS.value:
        from app.services.hids_client import HIDSClient
        return HIDSClient(base_url, username, password)
    
    return RSASClient(base_url, username, password)
