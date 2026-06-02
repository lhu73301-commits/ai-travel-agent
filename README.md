# 智能出行助手 Agent

基于 LangChain 和智谱 AI 的智能出行规划助手，支持自然语言交互，自动调用高德地图和天气 API，提供最优出行方案推荐。

## ✨ 功能特性

- 🤖 **自然语言理解**：支持口语化的出行需求输入
- 🗺️ **多种路线规划**：驾车、公交、骑行、步行多种方式
- 🌤️ **天气查询**：实时天气及未来预报
- 🚦 **路况分析**：实时路况拥堵信息
- 💡 **智能推荐**：综合时间、费用、拥堵、天气给出最优方案
- 💬 **上下文记忆**：支持多轮对话，理解上下文

## 🛠️ 技术栈

- **AI 框架**：LangChain
- **大模型**：智谱 AI (GLM-4)
- **地图服务**：高德地图 API
- **天气服务**：和风天气 API
- **编程语言**：Python 3.9+

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并填入你的 API Keys：

```bash
copy .env.example .env
```

编辑 `.env` 文件，填入以下配置：

```env
ZHIPUAI_API_KEY=your_zhipuai_api_key
AMAP_API_KEY=your_amap_api_key
TIANDITU_API_KEY=your_tianditu_api_key
QWEATHER_API_KEY=your_qweather_api_key
```

### 3. 获取 API Keys

| 服务 | 获取地址 | 说明 |
|------|---------|------|
| **智谱 AI** | https://open.bigmodel.cn/ | 注册后免费获得一定额度 |
| **高德地图** | https://lbs.amap.com/ | Web服务API，每天有免费配额 |
| **和风天气** | https://dev.qweather.com/ | 免费订阅可用 |

### 4. 运行项目

```bash
python main.py
```

## 📖 使用示例

启动后，可以使用自然语言与助手对话：

```
用户：周六下午3点从陆家嘴去迪士尼，怎么走最快？
助手：[分析路线、天气、路况，给出推荐方案]

用户：明天早上8点从北京西站去颐和园，推荐一下
助手：[综合分析多种交通方式，给出建议]

用户：今天晚上从浦东机场回虹桥火车站，会堵车吗？
助手：[查询路况，评估拥堵情况]
```

**特殊命令：**
- `exit` 或 `quit`：退出程序
- `clear`：清除对话历史

## 📁 项目结构

```
智能出行助手/
├── README.md                 # 项目说明文档
├── requirements.txt          # Python 依赖包
├── .env.example             # 环境变量模板
├── config.py                # 配置管理模块
├── main.py                  # 程序主入口
├── agent/                   # Agent 模块
│   ├── __init__.py
│   ├── travel_agent.py      # Agent 核心逻辑
│   └── prompts.py           # 提示词模板
├── tools/                   # 工具模块
│   ├── __init__.py
│   ├── amap_tool.py         # 高德地图工具
│   └── weather_tool.py      # 和风天气工具
└── utils/                   # 工具函数
    ├── __init__.py
    └── parser.py            # 时间/地点解析器
```

## 🔧 核心组件说明

### Agent 核心 ([agent/travel_agent.py](agent/travel_agent.py))

基于 LangChain 的 Agent 框架，包含：
- LLM 初始化（智谱 AI GLM-4 模型）
- 工具集成（地图、天气）
- 对话记忆管理
- 意图理解与任务规划

### 高德地图工具 ([tools/amap_tool.py](tools/amap_tool.py))

封装高德地图 API，提供：
- `geocode()` - 地理编码（地址 → 坐标）
- `get_driving_route()` - 驾车路线规划
- `get_transit_route()` - 公交路线规划
- `get_bicycling_route()` - 骑行路线规划
- `get_walking_route()` - 步行路线规划

### 天气工具 ([tools/weather_tool.py](tools/weather_tool.py))

封装和风天气 API，提供：
- `get_weather()` - 实时天气查询
- `get_weather_forecast()` - 天气预报

### 辅助工具 ([utils/parser.py](utils/parser.py))

- `TimeParser` - 自然语言时间解析（"明天早上8点" → datetime）
- `LocationParser` - 地点验证与城市提取

## 🎯 工作流程

1. **用户输入** → 自然语言出行需求
2. **意图识别** → Agent 理解并提取关键信息（出发地、目的地、时间等）
3. **工具调用** → 自动调用相关 API（地理编码、路线规划、天气查询）
4. **综合分析** → 基于多维度数据（时间、费用、天气、路况）进行推理
5. **生成回复** → 用自然语言给出推荐方案和出行建议

## 📋 开发计划

- [x] 基础 Agent 框架
- [x] 意图识别与自然语言理解
- [x] 路线规划工具（驾车/公交/骑行/步行）
- [x] 天气查询工具
- [x] 短期对话记忆
- [x] 自然语言回答生成
- [ ] 长期用户偏好存储
- [ ] 出发提醒功能
- [ ] Web UI 界面
- [ ] 语音交互支持
- [ ] 多城市路况实时监控

## ⚠️ 注意事项

1. **API 配额**：各服务都有免费额度限制，生产环境建议升级付费版
2. **网络连接**：需要稳定的网络连接访问各 API 服务
3. **坐标系统**：高德地图使用 GCJ-02 坐标系（火星坐标系）
4. **时间解析**：目前支持常见的中文时间表达，复杂表达可能需要手动指定

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

---

**Happy Traveling! 🚀**
