// Django 模板带有 CSRF cookie，写操作必须带回该值。
function csrfToken() { return document.cookie.split('; ').find(row => row.startsWith('csrftoken='))?.split('=')[1]; }
const uploadForm = document.querySelector('#upload-form');
if (uploadForm) uploadForm.addEventListener('submit', async event => {
  event.preventDefault(); const status = document.querySelector('#upload-status');
  // 上传在后端同步完成解析、Embedding 和 Milvus 写入，因此先提示用户等待。
  status.textContent = '正在解析、切分并写入 Milvus，请稍候…';
  try {
    const response = await fetch('/api/documents/', {method: 'POST', headers: {'X-CSRFToken': csrfToken()}, body: new FormData(uploadForm)});
    const data = await response.json(); if (!response.ok) throw new Error(data.error || '上传失败');
    status.textContent = `完成：已建立 ${data.chunks} 个文本块。`; setTimeout(() => location.reload(), 900);
  } catch (error) { status.textContent = error.message; status.classList.add('error'); }
});
document.querySelectorAll('.delete-button').forEach(button => button.addEventListener('click', async () => {
  // 删除会同时清除 SQLite 文档记录和 Milvus 对应向量，操作前要求明确确认。
  if (!window.confirm('确认删除该文档及其 Milvus 向量吗？')) return;
  const response = await fetch(`/api/documents/${button.dataset.id}/delete/`, {method: 'POST', headers: {'X-CSRFToken': csrfToken()}});
  const data = await response.json(); if (!response.ok) { window.alert(data.error); return; } location.reload();
}));
