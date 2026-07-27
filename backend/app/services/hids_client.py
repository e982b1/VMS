import httpx
import base64
from typing import Optional, Dict, Any, List
from datetime import datetime

class HIDSClient:
    """青藤云 HIDS 系统 API 客户端"""

    def __init__(self, base_url: str, username: str, password: str):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.password = password
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            timeout=30.0,
            verify=False,
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._client:
            await self._client.aclose()

    def _get_auth_headers(self) -> Dict[str, str]:
        credentials = f"{self.username}:{self.password}"
        encoded = base64.b64encode(credentials.encode('utf-8')).decode('utf-8')
        return {
            "Authorization": f"Basic {encoded}",
            "Content-Type": "application/json"
        }

    async def test_connection(self) -> Dict[str, Any]:
        """测试连接并获取系统状态"""
        url = f"{self.base_url}/api/v1/system/info"

        try:
            response = await self._client.get(url, headers=self._get_auth_headers())

            if response.status_code == 200:
                data = response.json()
                if data.get('code') == 0 or data.get('status') == 'success':
                    system_info = data.get('data', data.get('result', {}))
                    return {
                        "success": True,
                        "message": "连接成功",
                        "scanner_info": {
                            "system_name": system_info.get('system_name', '青藤云 HIDS'),
                            "version": system_info.get('version', ''),
                            "build": system_info.get('build', ''),
                            "host_count": system_info.get('host_count', 0),
                            "alert_count": system_info.get('alert_count', 0)
                        }
                    }
                else:
                    return {
                        "success": False,
                        "message": f"API 返回错误：{data.get('msg', data.get('message', 'Unknown error'))}"
                    }
            elif response.status_code == 401:
                return {
                    "success": False,
                    "message": "认证失败：用户名或密码错误"
                }
            elif response.status_code == 403:
                return {
                    "success": False,
                    "message": "权限不足"
                }
            else:
                return {
                    "success": False,
                    "message": f"连接失败：HTTP {response.status_code}"
                }
        except httpx.ConnectTimeout:
            return {
                "success": False,
                "message": "连接超时：无法访问 HIDS 系统"
            }
        except httpx.ConnectError:
            return {
                "success": False,
                "message": "连接错误：HIDS 系统不可达"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"未知错误：{str(e)}"
            }

    async def get_assets(self, page: int = 1, page_size: int = 100) -> Dict[str, Any]:
        """获取资产列表"""
        url = f"{self.base_url}/api/v1/asset/list"

        params = {
            "page": page,
            "page_size": page_size
        }

        try:
            response = await self._client.get(
                url,
                headers=self._get_auth_headers(),
                params=params
            )

            if response.status_code == 200:
                data = response.json()
                if data.get('code') == 0 or data.get('status') == 'success':
                    return {
                        "success": True,
                        "data": data.get('data', {}).get('items', data.get('data', []))
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('msg', '获取资产列表失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"获取资产列表失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"获取资产列表异常：{str(e)}"
            }

    async def get_alerts(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        level: Optional[str] = None,
        page: int = 1,
        page_size: int = 100
    ) -> Dict[str, Any]:
        """获取告警列表"""
        url = f"{self.base_url}/api/v1/alert/list"

        params: Dict[str, Any] = {
            "page": page,
            "page_size": page_size
        }

        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time
        if level:
            params["level"] = level

        try:
            response = await self._client.get(
                url,
                headers=self._get_auth_headers(),
                params=params
            )

            if response.status_code == 200:
                data = response.json()
                if data.get('code') == 0 or data.get('status') == 'success':
                    return {
                        "success": True,
                        "data": data.get('data', {}).get('items', data.get('data', []))
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('msg', '获取告警列表失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"获取告警列表失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"获取告警列表异常：{str(e)}"
            }

    async def get_vulnerabilities(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        level: Optional[str] = None,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 100
    ) -> Dict[str, Any]:
        """获取漏洞列表"""
        url = f"{self.base_url}/api/v1/vulnerability/list"

        params: Dict[str, Any] = {
            "page": page,
            "page_size": page_size
        }

        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time
        if level:
            params["level"] = level
        if status:
            params["status"] = status

        try:
            response = await self._client.get(
                url,
                headers=self._get_auth_headers(),
                params=params
            )

            if response.status_code == 200:
                data = response.json()
                if data.get('code') == 0 or data.get('status') == 'success':
                    return {
                        "success": True,
                        "data": data.get('data', {}).get('items', data.get('data', []))
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('msg', '获取漏洞列表失败')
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

    async def get_vulnerability_detail(self, vuln_id: str) -> Dict[str, Any]:
        """获取漏洞详情"""
        url = f"{self.base_url}/api/v1/vulnerability/{vuln_id}"

        try:
            response = await self._client.get(url, headers=self._get_auth_headers())

            if response.status_code == 200:
                data = response.json()
                if data.get('code') == 0 or data.get('status') == 'success':
                    return {
                        "success": True,
                        "data": data.get('data', {})
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('msg', '获取漏洞详情失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"获取漏洞详情失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"获取漏洞详情异常：{str(e)}"
            }

    async def get_risk_list(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        level: Optional[str] = None,
        page: int = 1,
        page_size: int = 100
    ) -> Dict[str, Any]:
        """获取风险列表"""
        url = f"{self.base_url}/api/v1/risk/list"

        params: Dict[str, Any] = {
            "page": page,
            "page_size": page_size
        }

        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time
        if level:
            params["level"] = level

        try:
            response = await self._client.get(
                url,
                headers=self._get_auth_headers(),
                params=params
            )

            if response.status_code == 200:
                data = response.json()
                if data.get('code') == 0 or data.get('status') == 'success':
                    return {
                        "success": True,
                        "data": data.get('data', {}).get('items', data.get('data', []))
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get('msg', '获取风险列表失败')
                    }
            else:
                return {
                    "success": False,
                    "message": f"获取风险列表失败：HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"获取风险列表异常：{str(e)}"
            }
