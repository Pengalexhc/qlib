"""
实时数据 WebSocket 端点
提供实时行情数据推送
"""
import asyncio
import json
import random
from datetime import datetime
from typing import List, Set, Dict
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


class ConnectionManager:
    """WebSocket 连接管理器"""
    
    def __init__(self):
        # 活跃连接
        self.active_connections: List[WebSocket] = []
        # 每个连接订阅的股票
        self.subscriptions: Dict[WebSocket, Set[str]] = {}
    
    async def connect(self, websocket: WebSocket):
        """接受新连接"""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.subscriptions[websocket] = set()
    
    def disconnect(self, websocket: WebSocket):
        """断开连接"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if websocket in self.subscriptions:
            del self.subscriptions[websocket]
    
    def subscribe(self, websocket: WebSocket, instruments: List[str]):
        """订阅股票"""
        if websocket in self.subscriptions:
            self.subscriptions[websocket].update(instruments)
    
    def unsubscribe(self, websocket: WebSocket, instruments: List[str]):
        """取消订阅"""
        if websocket in self.subscriptions:
            self.subscriptions[websocket] -= set(instruments)
    
    async def send_personal(self, websocket: WebSocket, message: dict):
        """发送消息给单个连接"""
        try:
            await websocket.send_json(message)
        except Exception:
            self.disconnect(websocket)
    
    async def broadcast(self, message: dict):
        """广播消息给所有连接"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)
        
        for conn in disconnected:
            self.disconnect(conn)
    
    async def send_to_subscribers(self, instrument: str, data: dict):
        """发送给订阅了该股票的连接"""
        disconnected = []
        for connection, subs in self.subscriptions.items():
            if instrument in subs:
                try:
                    await connection.send_json(data)
                except Exception:
                    disconnected.append(connection)
        
        for conn in disconnected:
            self.disconnect(conn)


# 创建全局连接管理器
manager = ConnectionManager()


def generate_mock_quote(code: str) -> dict:
    """生成模拟行情数据"""
    base_price = hash(code) % 100 + 10  # 基于股票代码生成一个基础价格
    price = base_price * (1 + random.uniform(-0.05, 0.05))
    change = random.uniform(-5, 5)
    
    return {
        "type": "quote",
        "data": {
            "code": code,
            "price": round(price, 2),
            "change": round(change, 2),
            "change_pct": round(change / price * 100, 2),
            "volume": random.randint(10000, 1000000),
            "amount": round(price * random.randint(10000, 500000), 2),
            "high": round(price * 1.02, 2),
            "low": round(price * 0.98, 2),
            "open": round(price * (1 + random.uniform(-0.02, 0.02)), 2),
            "timestamp": datetime.now().isoformat()
        }
    }


@router.websocket("/realtime")
async def websocket_endpoint(websocket: WebSocket):
    """
    实时数据 WebSocket 端点
    
    客户端消息格式:
    - 订阅: {"action": "subscribe", "instruments": ["SH600000", "SZ000001"]}
    - 取消订阅: {"action": "unsubscribe", "instruments": ["SH600000"]}
    - 心跳: {"action": "ping"}
    
    服务端消息格式:
    - 行情数据: {"type": "quote", "data": {...}}
    - 心跳响应: {"type": "pong", "timestamp": "..."}
    - 错误: {"type": "error", "message": "..."}
    """
    await manager.connect(websocket)
    
    # 发送欢迎消息
    await manager.send_personal(websocket, {
        "type": "connected",
        "message": "WebSocket 连接成功",
        "timestamp": datetime.now().isoformat()
    })
    
    # 启动行情推送任务
    push_task = asyncio.create_task(push_quotes(websocket))
    
    try:
        while True:
            # 接收客户端消息
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                action = message.get("action")
                
                if action == "subscribe":
                    instruments = message.get("instruments", [])
                    manager.subscribe(websocket, instruments)
                    await manager.send_personal(websocket, {
                        "type": "subscribed",
                        "instruments": instruments,
                        "timestamp": datetime.now().isoformat()
                    })
                
                elif action == "unsubscribe":
                    instruments = message.get("instruments", [])
                    manager.unsubscribe(websocket, instruments)
                    await manager.send_personal(websocket, {
                        "type": "unsubscribed",
                        "instruments": instruments,
                        "timestamp": datetime.now().isoformat()
                    })
                
                elif action == "ping":
                    await manager.send_personal(websocket, {
                        "type": "pong",
                        "timestamp": datetime.now().isoformat()
                    })
                
                else:
                    await manager.send_personal(websocket, {
                        "type": "error",
                        "message": f"未知操作: {action}"
                    })
                    
            except json.JSONDecodeError:
                await manager.send_personal(websocket, {
                    "type": "error",
                    "message": "无效的 JSON 格式"
                })
                
    except WebSocketDisconnect:
        push_task.cancel()
        manager.disconnect(websocket)


async def push_quotes(websocket: WebSocket):
    """推送行情数据"""
    while True:
        try:
            # 获取该连接订阅的股票
            subscriptions = manager.subscriptions.get(websocket, set())
            
            for instrument in subscriptions:
                quote = generate_mock_quote(instrument)
                await manager.send_personal(websocket, quote)
            
            # 每秒推送一次
            await asyncio.sleep(1)
            
        except asyncio.CancelledError:
            break
        except Exception:
            break
