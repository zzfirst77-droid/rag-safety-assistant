// 页面脚本只负责交互；检索、拒答和 API 生成逻辑位于 knowledge/services/rag.py。
const form = document.querySelector('#ask-form');
if (form) {
  const box = document.querySelector('#messages');
  const input = document.querySelector('#question');
  function addMessage(text, kind) {
    // 用 textContent 写入用户内容，避免把输入或模型回答当作 HTML 执行。
    const node = document.createElement('div');
    node.className = `bubble ${kind}`;
    node.textContent = text; // 使用 textContent，避免将回答当成 HTML 执行。
    box.appendChild(node);
    box.scrollTop = box.scrollHeight;
    return node;
  }
  document.querySelectorAll('.suggestion').forEach(button => button.addEventListener('click', () => {
    // 示例问题只填入输入框，仍由用户主动发送。
    input.value = button.textContent.trim(); input.focus();
  }));
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const question = input.value.trim();
    if (!question) return;
    // 先显示用户问题和等待提示，API 响应回来后再替换等待消息。
    addMessage(question, 'user-bubble'); input.value = '';
    const waiting = addMessage('正在检索知识库…', 'assistant-bubble');
    const csrf = document.cookie.split('; ').find(row => row.startsWith('csrftoken='))?.split('=')[1];
    try {
      const response = await fetch('/api/ask/', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf}, body: JSON.stringify({question})});
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || '请求失败');
      waiting.textContent = data.answer;
      // 来源内容作为纯文本展示，保留标题和 PDF 页码供用户核查。
      if (data.sources?.length) {
        const sourceList = document.createElement('div'); sourceList.className = 'source-list';
        sourceList.textContent = '引用来源：' + data.sources.map(s => `${s.title} · 第 ${s.page} 页/段`).join('；');
        waiting.appendChild(sourceList);
      }
    } catch (error) { waiting.textContent = `暂时无法回答：${error.message}`; }
    box.scrollTop = box.scrollHeight;
  });
}
