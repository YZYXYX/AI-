# 阿里云百炼网页对话系统

基于阿里云百炼大模型服务平台构建的智能对话系统，支持流式输出。

## 功能特点

- 🤖 基于通义千问大模型
- 💬 流畅的流式对话体验
- 🎨 现代化的用户界面
- 📱 响应式设计，支持移动端
- 🔄 支持多轮对话

## 快速开始

### 1. 安装依赖

```bash
npm install
```

### 2. 配置 API Key

编辑 `.env` 文件，替换为您自己的阿里云百炼 API Key：

```
DASHSCOPE_API_KEY=您的API Key
```

### 3. 启动服务

```bash
npm start
```

### 4. 访问系统

在浏览器中打开: http://localhost:3000

## 可用模型

在 `.env` 文件中配置 `MODEL_NAME`，常用模型包括：

| 模型名称 | 说明 |
|---------|------|
| qwen-plus | 增强版，平衡性能与成本 |
| qwen-max | 最强性能 |
| qwen-turbo | 快速响应 |
| qwen-long | 超长上下文 |

## API 接口

### 聊天接口

```
POST /api/chat
Content-Type: application/json

{
    "messages": [
        {"role": "user", "content": "你好"}
    ],
    "stream": true
}
```

### 获取模型信息

```
GET /api/models
```

### 健康检查

```
GET /api/health
```

## 技术栈

- **后端**: Node.js + Express
- **前端**: 原生 HTML/CSS/JavaScript
- **AI API**: 阿里云百炼 (DashScope)

## 文件结构

```
├── server.js          # 后端服务器
├── package.json       # 项目配置
├── .env               # 环境变量（包含API Key）
├── public/
│   └── index.html     # 前端页面
└── README.md          # 说明文档
```

## 注意事项

1. 请妥善保管您的 API Key，不要泄露给他人
2. 阿里云百炼有免费额度，请合理使用
3. 如遇 API 调用问题，请检查网络连接和 API Key 配置

## 获取 API Key

1. 访问[阿里云百炼平台](https://bailian.console.aliyun.com/)
2. 注册/登录阿里云账号
3. 开通百炼服务
4. 在「密钥管理」中创建 API Key
