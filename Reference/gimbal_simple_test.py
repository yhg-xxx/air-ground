import asyncio
import json
from loguru import logger
import websockets

from demo_auth import get_token

# ===================== 官方通道定义 =====================
WS_HOST = "fcs.botzooo.com"
WS_PORT = 30081  
# 无人机通道
AIRCRAFT_CHANNEL_GIMBAL_PITCH = 5     # 云台俯仰 1000下 2000上
AIRCRAFT_CHANNEL_GIMBAL_RESET = 10    # 云台复位
# 官方控制值
MAX = 2000
MIN = 1000
MID = 1500

# 最小间隔（官方定义）
MIN_INTERVAL = 0.1

logger.add(
    "gimbal_simple_test.log",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
    rotation="10MB"
)

async def send_ctrl(ws, target, channel, value):
    """官方标准控制指令发送函数"""
    msg = json.dumps({
        "type": "control",
        "target": target,
        "channel": channel,
        "value": value
    })
    await ws.send(msg)
    logger.info(f"[{target}] 通道{channel} 发送值 {value}")
    await asyncio.sleep(MIN_INTERVAL)

async def gimbal_test(token, target_pitch):
    ws_url = f"ws://{WS_HOST}:{WS_PORT}?token={token}"
    logger.info("连接比赛官方WebSocket服务")
    # 标记连接状态
    is_connected = True
    async with websockets.connect(ws_url, ping_interval=None) as ws:
        # 循环接收遥测 & 心跳
        async def recv_loop():
            nonlocal is_connected
            try:
                while is_connected:
                    msg = await ws.recv()
                    data = json.loads(msg)
                    typ = data.get("type")

                    if typ == "auth_success":
                        logger.info("【官方】WebSocket 登录成功")
                    elif typ == "ping":
                        logger.info("【官方】收到服务端心跳")
            except websockets.exceptions.ConnectionClosed:
                # 捕获连接关闭异常，优雅处理
                print("WebSocket连接已正常关闭")
            except Exception as e:
                print(f"接收消息异常：{str(e)}")
        # 启动接收
        recv_task = asyncio.create_task(recv_loop())
        await asyncio.sleep(1)

        logger.info("\n===== 云台控制测试开始 =====")

        # 云台复位
        logger.info("→ 云台复位到初始状态")
        await send_ctrl(ws, "aircraft", AIRCRAFT_CHANNEL_GIMBAL_RESET, MAX)
        await asyncio.sleep(3)

        # 发送目标俯仰值并持续指定时间
        logger.info(f"→ 发送目标俯仰值 {target_pitch} 并持续 3 秒")
        start = asyncio.get_event_loop().time()
        while asyncio.get_event_loop().time() - start < 3:
            await send_ctrl(ws, "aircraft", AIRCRAFT_CHANNEL_GIMBAL_PITCH, target_pitch)

        logger.info(f"✅ 测试完成：俯仰值 {target_pitch} 已发送并持续 3 秒")
        print(f"\n✅ 测试完成：俯仰值 {target_pitch} 已发送并持续 3 秒")
        print("请观察摄像头画面，判断是否正对地面")
        print(f"如果角度不合适，请修改代码中的 target_pitch 值后重新测试")

        # 保持当前状态一段时间便于观察
        await asyncio.sleep(5)

        # 测试完成后复位云台
        logger.info("→ 测试完成，云台复位")
        await send_ctrl(ws, "aircraft", AIRCRAFT_CHANNEL_GIMBAL_RESET, MAX)
        await asyncio.sleep(3)

        logger.info("\n===== 云台控制测试完成 =====")
        # 标记连接关闭，停止接收任务
        is_connected = False

        # 停止接收任务
        recv_task.cancel()
        try:
            await recv_task
        except asyncio.CancelledError:
            # 静默处理取消异常，不打印任何信息
            pass


if __name__ == "__main__":
    # ===================== 测试参数设置 =====================
    # 修改这个值来测试不同的云台俯仰角度
    # 1500 = 水平向前
    # 值越小，云台俯角越大（更向下）
    # 值越大，云台仰角越大（更向上）
    # 建议从 1400 开始测试，根据效果调整
    target_pitch = 1400
    # =====================================================

    try:
        token = get_token()
        asyncio.run(gimbal_test(token, target_pitch))
    except Exception as e:
        print(f"\n异常：{str(e)}")
    finally:
        print("程序退出")
