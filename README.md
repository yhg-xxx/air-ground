![Air/Ground 空地协同控制与仿真平台](docs/images/banner.svg)

<p align="center">
  <img alt="Vue 3" src="https://img.shields.io/badge/Vue-3-42B883?logo=vuedotjs&amp;logoColor=white">
  <img alt="Three.js" src="https://img.shields.io/badge/Three.js-WebGL-18364C?logo=threedotjs">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Python-009688?logo=fastapi&amp;logoColor=white">
  <img alt="OpenCV" src="https://img.shields.io/badge/OpenCV-ArUco-5262CB?logo=opencv">
  <img alt="WebSocket" src="https://img.shields.io/badge/WebSocket-Realtime-0369A1">
</p>

# 空陆协同竞速系统

**🏆 中国大学生服务外包创新创业大赛 · 全国三等奖**<br>
A06 企业命题「融瓴机器人联盟·空陆协同竞速挑战赛」｜山东融瓴智能制造有限公司命题

**一架无人机、一辆无人车，如何在 15 分钟内一起穿过迷宫？**

无人机能从空中看清岔路，却必须穿过拱门，最终落在车顶直径不超过 50 厘米的指定区域。无人车既要绕过地面障碍，又要在最后一段稳稳载着无人机冲过终点。两台设备都要远程自主运行，全程禁止人工遥控。

我们基于融瓴提供的设备和远程控制 API 开发了这套系统。团队用 **Three.js** 搭建三维赛道，复现空中和地面的视野差异，用 **OpenCV** 识别拱门和车顶标记，并通过 **Vue 与 FastAPI** 组织设备监测、任务下发和降落控制。

[赛题与方案](#赛题与方案) · [效果展示](#效果展示) · [技术架构](#技术架构) · [快速部署](#快速部署) · [项目结构](#项目结构)

## 赛题与方案

赛场由 **50 m × 50 m** 的物理围栏划定，障碍物高度不超过 **1.5 m**。比赛允许重新降落最多两次，冲刺途中无人机掉落即判失败。最后一次交接决定了两台设备能否共同完赛。

### 任务流程

```mermaid
flowchart LR
    A["无人机起飞观测"] --> B["空中穿越拱门"]
    A --> C["引导无人车穿越迷宫"]
    B --> D["会合并对准车顶"]
    C --> D
    D --> E["无人机降落"]
    E --> F["无人车载机冲刺"]
    classDef air fill:#15365c,stroke:#60a5fa,color:#eff6ff
    classDef ground fill:#064e45,stroke:#2dd4bf,color:#ecfeff
    classDef joint fill:#493616,stroke:#fbbf24,color:#fffbeb
    class A,B air
    class C ground
    class D,E,F joint
```

### 关键技术与代码

| 挑战 | 实现思路 | 代码入口 |
| --- | --- | --- |
| 空中如何找准拱门？ | 从图像中提取轮廓，结合几何特征和颜色筛选拱门，计算相对位置与穿越目标。 | [拱门检测](air_mock_test/airtest_backend/suanfa/arch_detection.py) |
| 地面如何选择路线？ | 将赛道俯视图转成可通行区域与障碍物组成的栅格，用 A* 搜索起点到终点的路线。 | [路径规划](path_planning.py) |
| 如何认出目标车辆？ | 通过车顶 ArUco 标记区分车辆，估算标记相对相机的位置和姿态。 | [位姿估计](air_mock_test/airtest_backend/test2.py) |
| 如何对准车顶？ | 根据标记中心与画面中心的偏差，用 PID 调整位置。降落服务分别管理检测、对齐和下降，并支持取消任务。 | [降落控制](backend/app/services/landing_service.py) |
| 如何协调两台设备？ | 通过 WebSocket 传递控制指令与遥测数据，仿真脚本按阶段调度起飞、穿越、降落与冲刺。 | [任务调度](air_mock_test/airtest_backend/auto_control.py) · [控制台](frontend/src/views/MainControl.vue) |

> **复现范围**　上图展示赛题目标。仓库中的仿真脚本按预设拱门和路线演练任务，视觉识别、A* 寻路和车顶降落服务可分别调试。键盘与摇杆用于开发测试，比赛要求设备自主运行。

## 效果展示

### 同一赛道，三个视角

左上是无人机视角，左下是无人车视角，右侧是全局赛道。[启动本地仿真](#快速部署)后，按住 I 升高无人机，再用 Q 调整云台俯角。对照两路画面，可以看到地面视角被墙体挡住的岔路。

![本地三维仿真运行截图，包含两路相机与全局迷宫](docs/images/simulation.png)

### 空地协同控制台

顶部并列显示两台设备的遥测数据，下方分区操作车辆、飞行器和云台。截图来自本地运行的控制台，处于离线状态，数值为初始值。

![控制台离线运行截图](docs/images/control.png)

### 从俯拍图定位车辆

在[原始样图](air_mock_test/airtest_backend/img_2.png)中，检测器找到了一个 **ID 为 2** 的标记。图中的彩色坐标轴展示估计姿态。距离估算依赖标记边长和相机内参，部署前需要按实际设备标定。

![OpenCV 标记检测和位姿叠加结果](air_mock_test/airtest_backend/img_2_result.png)

## 技术架构

三维仿真和赛事控制台有各自的通信入口。控制台通过 Vite 代理访问赛事服务，也会直接调用本地 FastAPI。离线实验可以单独验证算法，无需接入设备。

```mermaid
flowchart TB
  subgraph SIM["本地仿真"]
    direction LR
    K["键盘输入"] --> S["Three.js 赛道与碰撞检测"]
    S --> V["无人机 / 无人车 / 全局相机"]
    S <-->|WebSocket 30081| M["Python 模拟服务"]
  end
  subgraph LIVE["赛事控制"]
    direction LR
    UI["Vue 3 + Element Plus"] <-->|HTTP 8000| API["FastAPI 控制与任务服务"]
    UI <-->|"/api · /ws"| P["Vite 代理"]
    P <--> F["赛事 HTTP / WebSocket 服务"]
    API <--> F
    F <--> D["无人机与无人车"]
  end
  subgraph LAB["离线算法实验"]
    direction LR
    IMG["车顶标记图像"] --> CV["OpenCV · ArUco"] --> POSE["ID 与相对位姿"]
    MAP["赛道俯视图"] --> GRID["颜色分割与栅格化"] --> A["A* 路径搜索"]
  end
  classDef teal fill:#073b46,stroke:#2dd4bf,color:#ecfeff
  classDef blue fill:#172d52,stroke:#60a5fa,color:#eff6ff
  class S,UI,CV,GRID teal
  class V,API,POSE,A blue
```

## 快速部署

建议使用 Node.js 22.12+ 和 Python 3.11+。以下各节均从仓库根目录开始，前端依赖在各自目录安装。

```bash
git clone https://github.com/yhg-xxx/air-ground.git
cd air-ground
```

### 1. 浏览器体验三维赛道

```bash
cd air_mock_test/airtest_frontend
npm ci
npm run dev
```

打开终端打印的本地地址，点击场景后操作。页面会尝试连接本机 30081 端口，未启动模拟服务时仍可使用键盘浏览赛道。

| 对象 | 按键 | 动作 |
| --- | --- | --- |
| 无人机 | W / S · A / D | 前进、后退 · 左转、右转 |
| 无人机 | I / K · Q / E | 上升、下降 · 调整云台俯仰 |
| 无人车 | ↑ / ↓ · ← / → | 前进、后退 · 左转、右转 |

### 2. 复现视觉检测与路径规划

在带桌面环境的终端运行，建议先激活 Python 虚拟环境。

```bash
python -m pip install -r backend/requirements.txt
python air_mock_test/airtest_backend/test2.py image air_mock_test/airtest_backend/img_2.png
python path_planning.py
```

第一条实验命令会弹出识别窗口，按任意键关闭。第二条读取 [Reference/ref.png](Reference/ref.png)，本仓库样例可找到包含 **1,239 个栅格点** 的路径，并生成 `path_result.png`。点数取决于图片分辨率，不能直接换算为行驶距离。

### 3. 启动赛事控制台

安装上节的 Python 依赖后，在仓库根目录运行后端。

```bash
python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

访问 [健康检查](http://127.0.0.1:8000/api/health) 或 [交互式 API 文档](http://127.0.0.1:8000/docs)。另开一个终端启动前端。

```bash
cd frontend
npm ci
npm run dev
```

打开 Vite 输出地址下的 `/#/auth`。本地后端默认允许 localhost 的 5173 和 5174 端口。接入前请核对 [代理配置](frontend/vite.config.js)、[前端接口](frontend/src/services/officialAPI.js) 和 [后端配置](backend/app/config/settings.py)。

> **联调提示**　控制台默认指向赛事服务。仅在获得授权并确认设备环境安全后连接。开发时可在 `frontend/.env.local` 设置 `VITE_DEV_TOKEN` 使用临时测试令牌，该值在浏览器可见，且不会自动切换到模拟服务。请勿提交真实凭据。实机飞行与自动降落需在目标环境单独验证。

## 项目结构

```text
air-ground/
├── frontend/src/                 赛事控制台、路由与通信客户端
├── backend/
│   ├── app/api/                  认证、抓拍、控制、迷宫与降落接口
│   ├── app/services/             设备通信与任务逻辑
│   └── main.py                   FastAPI 入口
├── air_mock_test/
│   ├── airtest_frontend/         Three.js 仿真与多视角渲染
│   └── airtest_backend/          模拟服务、感知、规划与控制实验
├── Reference/                    赛道、车辆标记与接口示例
├── path_planning.py              独立 A* 图片寻路实验
└── docs/images/                  项目横幅与运行截图
```
