let isProcessing = false;

// 自动调整 textarea 高度
const userInput = document.getElementById('userInput');
userInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = (this.scrollHeight) + 'px';
});

// 处理键盘事件
function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

// 发送示例问题
function sendExample(text) {
    userInput.value = text;
    sendMessage();
}

// 获取当前时间
function getCurrentTime() {
    const now = new Date();
    const hours = String(now.getHours()).padStart(2, '0');
    const minutes = String(now.getMinutes()).padStart(2, '0');
    return `${hours}:${minutes}`;
}

// 添加消息
function addMessage(text, type) {
    const chatContainer = document.getElementById('chatContainer');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;

    // 创建头像
    const avatarDiv = document.createElement('div');
    avatarDiv.className = 'message-avatar';
    avatarDiv.textContent = type === 'user' ? '👤' : '🤖';

    // 创建消息包装器
    const wrapperDiv = document.createElement('div');
    wrapperDiv.className = 'message-wrapper';

    // 创建发送者名称
    const senderDiv = document.createElement('div');
    senderDiv.className = 'message-sender';
    senderDiv.textContent = type === 'user' ? '我' : '智能助手';

    // 创建消息内容
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = text;

    // 创建时间
    const timeDiv = document.createElement('div');
    timeDiv.className = 'message-time';
    timeDiv.textContent = getCurrentTime();

    // 组装 - 注意顺序
    wrapperDiv.appendChild(senderDiv);
    wrapperDiv.appendChild(contentDiv);
    wrapperDiv.appendChild(timeDiv);

    messageDiv.appendChild(avatarDiv);
    messageDiv.appendChild(wrapperDiv);

    chatContainer.appendChild(messageDiv);
    scrollToBottom();
}

// 创建助手消息
function createAssistantMessage() {
    const chatContainer = document.getElementById('chatContainer');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message assistant';

    // 创建头像
    const avatarDiv = document.createElement('div');
    avatarDiv.className = 'message-avatar';
    avatarDiv.textContent = '🤖';

    // 创建消息包装器
    const wrapperDiv = document.createElement('div');
    wrapperDiv.className = 'message-wrapper';

    // 创建发送者名称
    const senderDiv = document.createElement('div');
    senderDiv.className = 'message-sender';
    senderDiv.textContent = '智能助手';

    // 创建消息内容
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';

    // 创建时间
    const timeDiv = document.createElement('div');
    timeDiv.className = 'message-time';
    timeDiv.textContent = getCurrentTime();

    // 组装
    wrapperDiv.appendChild(senderDiv);
    wrapperDiv.appendChild(contentDiv);
    wrapperDiv.appendChild(timeDiv);

    messageDiv.appendChild(avatarDiv);
    messageDiv.appendChild(wrapperDiv);

    chatContainer.appendChild(messageDiv);

    return messageDiv;
}

// 发送消息
async function sendMessage() {
    const message = userInput.value.trim();
    if (!message || isProcessing) return;

    // 隐藏欢迎消息
    const welcomeMsg = document.querySelector('.welcome-message');
    if (welcomeMsg) {
        welcomeMsg.style.display = 'none';
    }

    // 添加用户消息
    addMessage(message, 'user');

    // 清空输入框
    userInput.value = '';
    userInput.style.height = 'auto';

    // 禁用发送按钮
    isProcessing = true;
    updateSendButton(true);

    // 创建助手消息容器
    const assistantMsg = createAssistantMessage();
    const contentDiv = assistantMsg.querySelector('.message-content');

    try {
        // 使用 fetch + SSE 方式
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: message })
        });

        if (!response.ok) {
            throw new Error('请求失败');
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop();

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const data = JSON.parse(line.slice(6));
                    handleStreamData(data, contentDiv);
                }
            }
        }

    } catch (error) {
        console.error('Error:', error);
        contentDiv.innerHTML = `<span style="color: #EF4444;">❌ 处理请求时出错: ${error.message}</span>`;
    } finally {
        isProcessing = false;
        updateSendButton(false);
        scrollToBottom();
    }
}

// 处理流式数据
function handleStreamData(data, contentDiv) {
    switch (data.type) {
        case 'start':
            break;

        case 'status':
            const statusDiv = document.createElement('div');
            statusDiv.className = 'status-message';
            statusDiv.innerHTML = `<span class="spinner"></span>${data.content}`;
            contentDiv.appendChild(statusDiv);
            scrollToBottom();
            break;

        case 'content':
            const statusMsg = contentDiv.querySelector('.status-message');
            if (statusMsg) {
                statusMsg.remove();
            }
            const content = data.content.replace(/\n/g, '<br>');
            contentDiv.innerHTML += content;
            scrollToBottom();
            break;

        case 'done':
            break;

        case 'error':
            contentDiv.innerHTML = `<span style="color: #EF4444;">❌ ${data.content}</span>`;
            break;
    }
}

// 更新发送按钮状态
function updateSendButton(disabled) {
    const sendBtn = document.getElementById('sendBtn');
    sendBtn.disabled = disabled;
}

// 滚动到底部
function scrollToBottom() {
    const chatContainer = document.getElementById('chatContainer');
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// 清除历史
async function clearHistory() {
    if (!confirm('确定要清除对话历史吗？')) return;

    try {
        const response = await fetch('/api/clear', {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            const chatContainer = document.getElementById('chatContainer');
            chatContainer.innerHTML = `
                <div class="welcome-message">
                    <h2>👋 欢迎使用智能出行助手</h2>
                    <p>我可以帮您规划出行路线、查询天气、综合推荐最优方案</p>
                    <div class="examples">
                        <p>试试这些问题：</p>
                        <button class="example-btn" onclick="sendExample('从陆家嘴到迪士尼怎么走？')">从陆家嘴到迪士尼怎么走？</button>
                        <button class="example-btn" onclick="sendExample('浦东机场到虹桥火车站需要多久？')">浦东机场到虹桥火车站需要多久？</button>
                        <button class="example-btn" onclick="sendExample('人民广场到外滩，公交怎么坐？')">人民广场到外滩，公交怎么坐？</button>
                    </div>
                </div>
            `;
        }
    } catch (error) {
        alert('清除历史失败: ' + error.message);
    }
}

// 页面加载时检查服务状态
window.addEventListener('load', async () => {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();
        console.log('服务状态:', data);
    } catch (error) {
        console.error('无法连接到服务:', error);
    }
});
