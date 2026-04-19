from http.server import HTTPServer, BaseHTTPRequestHandler  # 内置HTTP服务器
import cgi                          # 处理表单上传
import os                           # 文件/目录操作
import sys                          # 系统相关
import urllib.parse                 # URL编码/解码
import json                         # JSON数据处理
import mimetypes                    # 获取文件MIME类型
from datetime import datetime       # 时间格式化
import time                         # 时间相关

# 文件保存目录：当前脚本所在目录
UPLOAD_DIR = os.path.dirname(os.path.abspath(__file__))
os.makedirs(UPLOAD_DIR, exist_ok=True)  # 确保目录存在

# 文件类型图标映射
FILE_ICONS = {
    'image': '🖼️',
    'text': '📄',
    'video': '🎬',
    'audio': '🎵',
    'application/pdf': '📕',
    'application/zip': '📦',
    'application/x-tar': '📦',
    'application/gzip': '📦',
}

def get_file_icon(file_path):
    """根据文件类型返回对应的图标"""
    mime_type, _ = mimetypes.guess_type(file_path)
    if mime_type:
        if mime_type.startswith('image/'):
            return FILE_ICONS.get('image', '📎')
        elif mime_type.startswith('text/'):
            return FILE_ICONS.get('text', '📄')
        elif mime_type.startswith('video/'):
            return FILE_ICONS.get('video', '🎬')
        elif mime_type.startswith('audio/'):
            return FILE_ICONS.get('audio', '🎵')
        elif mime_type in FILE_ICONS:
            return FILE_ICONS[mime_type]
    return '📎'  # 默认图标

def is_previewable(file_path):
    """判断文件是否可以在线预览（图片/文本）"""
    mime_type, _ = mimetypes.guess_type(file_path)
    if mime_type:
        if mime_type.startswith('image/'):
            return 'image'
        elif mime_type.startswith('text/'):
            return 'text'
    return None

# 请求处理器
class UploadHandler(BaseHTTPRequestHandler):
    def send_error(self, code, message=None):
        """重写错误发送，避免异常崩溃"""
        try:
            super().send_error(code, message)
        except:
            pass

    def get_file_info(self, file_path):
        """获取文件大小、修改时间并格式化"""
        try:
            stat = os.stat(file_path)
            size = stat.st_size
            mtime = datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            
            # 大小单位转换
            if size < 1024:
                size_str = f"{size} B"
            elif size < 1024 * 1024:
                size_str = f"{size / 1024:.1f} KB"
            elif size < 1024 * 1024 * 1024:
                size_str = f"{size / (1024 * 1024):.1f} MB"
            else:
                size_str = f"{size / (1024 * 1024 * 1024):.1f} GB"
            return size_str, mtime
        except:
            return "Unknown", "Unknown"

    def do_GET(self):
        """处理所有GET请求：访问页面、下载、删除"""
        # 删除文件请求
        if self.path.startswith('/delete/'):
            self.handle_delete()
            return

        # 下载文件请求
        if self.path != '/' and not self.path.startswith('/?'):
            file_path = os.path.join(UPLOAD_DIR, urllib.parse.unquote(self.path[1:]))
            real_path = os.path.realpath(file_path)
            
            # 安全校验：禁止访问上传目录外的文件
            if not real_path.startswith(os.path.realpath(UPLOAD_DIR)):
                self.send_error(403, "Access denied")
                return
            
            # 文件存在则下载
            if os.path.isfile(file_path):
                try:
                    with open(file_path, 'rb') as f:
                        self.send_response(200)
                        mime_type, _ = mimetypes.guess_type(file_path)
                        if not mime_type:
                            mime_type = 'application/octet-stream'
                        self.send_header('Content-Type', mime_type)
                        fname = urllib.parse.quote(os.path.basename(file_path))
                        self.send_header('Content-Disposition', f'attachment; filename*=UTF-8\'\'{fname}')
                        self.end_headers()
                        self.wfile.write(f.read())
                    return
                except:
                    self.send_error(404)
                    return
            self.send_error(404)
            return

        # 返回主页
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()

        # 获取文件列表并按修改时间倒序
        files = []
        try:
            files = [f for f in os.listdir(UPLOAD_DIR) if os.path.isfile(os.path.join(UPLOAD_DIR, f))]
            files.sort(key=lambda x: os.path.getmtime(os.path.join(UPLOAD_DIR, x)), reverse=True)
        except:
            pass
        
        # 拼接文件列表HTML
        file_list = ''
        for f in files:
            file_path = os.path.join(UPLOAD_DIR, f)
            fname = urllib.parse.quote(f)
            size_str, mtime = self.get_file_info(file_path)
            icon = get_file_icon(file_path)
            preview_type = is_previewable(file_path)
            preview_attr = f' data-preview="{preview_type}" data-filename="{fname}"' if preview_type else ''
            file_list += f'''<li>
                <div class="file-info">
                    <span class="file-icon">{icon}</span>
                    <div class="file-details">
                        <a href="/{fname}" download title="Download"{preview_attr}>{f}</a>
                        <span class="file-meta">{size_str} | {mtime}</span>
                    </div>
                </div>
                <div class="file-actions">
                    <a href="/{fname}" download class="download-btn" title="Download">⬇️</a>
                    <button class="delete-btn" onclick="deleteFile(\'{fname}\', \'{f}\')" title="Delete">×</button>
                </div>
            </li>'''

        self.send_index_page(file_list, len(files))

    def handle_delete(self):
        """处理文件删除请求"""
        try:
            filename = urllib.parse.unquote(self.path[8:])
            file_path = os.path.join(UPLOAD_DIR, filename)
            real_path = os.path.realpath(file_path)
            
            # 安全校验
            if not real_path.startswith(os.path.realpath(UPLOAD_DIR)):
                self.send_error(403, "Access denied")
                return
            
            # 删除文件
            if os.path.isfile(file_path):
                os.remove(file_path)
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"success": True, "message": "Deleted"}).encode())
            else:
                self.send_error(404, "File not found")
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode())

    def send_index_page(self, file_list, total_files=0):
        """发送完整的前端页面（HTML+CSS+JS）"""
        html = f'''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>File Manager</title>
    <style>
        *{{
            margin:0;
            padding:0;
            box-sizing:border-box;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }}
        body{{
            background:#f5f7fa;
            padding:30px;
            display:flex;
            justify-content:center;
        }}
        .container{{
            width:100%;
            max-width:700px;
        }}
        .card{{
            background:#fff;
            border-radius:12px;
            box-shadow:0 4px 20px rgba(0,0,0,0.06);
            padding:28px;
            margin-bottom:20px;
        }}
        .title{{
            font-size:22px;
            font-weight:600;
            color:#1f2937;
            margin-bottom:20px;
            text-align:center;
        }}
        .upload-box{{
            border:2px dashed #cbd5e1;
            border-radius:8px;
            padding:28px 20px;
            text-align:center;
            margin-bottom:20px;
        }}
        #file{{ display:none; }}
        .choose-btn{{
            padding:10px 18px;
            background:#3b82f6;
            color:#fff;
            border-radius:6px;
            cursor:pointer;
            display:inline-block;
            margin-bottom:10px;
        }}
        .filename{{
            color:#64748b;
            font-size:14px;
        }}
        .progress{{
            width:100%;
            height:10px;
            border-radius:5px;
            margin:16px 0;
            display:none;
        }}
        .percent{{
            text-align:right;
            font-size:14px;
            color:#333;
        }}
        .upload-btn{{
            width:100%;
            padding:12px;
            background:#16a34a;
            color:white;
            border:none;
            border-radius:6px;
            font-size:15px;
            cursor:pointer;
        }}
        .upload-btn:disabled{{
            background:#94a3b8;
            cursor:not-allowed;
        }}
        .status{{
            margin-top:12px;
            text-align:center;
            color:#16a34a;
        }}
        .file-list{{
            list-style:none;
            margin-top:12px;
        }}
        .file-list li{{
            padding:10px 14px;
            border-bottom:1px solid #eee;
            display:flex;
            justify-content:space-between;
            align-items:center;
        }}
        .file-list li:hover{{
            background:#f8fafc;
        }}
        .file-info{{
            display:flex;
            align-items:center;
            gap:12px;
            flex:1;
        }}
        .file-icon{{
            font-size:20px;
            width:24px;
            text-align:center;
        }}
        .file-details{{
            display:flex;
            flex-direction:column;
            gap:4px;
        }}
        .file-list a{{
            color:#2563eb;
            text-decoration:none;
            font-weight:500;
            cursor:pointer;
        }}
        .file-list a:hover{{
            text-decoration:underline;
        }}
        .file-list a[data-preview]{{
            color:#059669;
        }}
        .file-meta{{
            color:#94a3b8;
            font-size:12px;
        }}
        .file-actions{{
            display:flex;
            gap:8px;
            align-items:center;
        }}
        .download-btn{{
            background:#3b82f6;
            color:white;
            border:none;
            border-radius:4px;
            width:28px;
            height:28px;
            cursor:pointer;
            font-size:14px;
            text-decoration:none;
            display:flex;
            align-items:center;
            justify-content:center;
        }}
        .download-btn:hover{{
            background:#2563eb;
        }}
        .delete-btn{{
            background:#ef4444;
            color:white;
            border:none;
            border-radius:4px;
            width:28px;
            height:28px;
            cursor:pointer;
            font-size:16px;
            line-height:1;
        }}
        .delete-btn:hover{{
            background:#dc2626;
        }}
        .upload-box.dragover{{
            border-color:#3b82f6;
            background:#eff6ff;
        }}
        .file-item{{
            display:flex;
            align-items:center;
            gap:10px;
            padding:8px;
            background:#f8fafc;
            border-radius:6px;
            margin-bottom:8px;
        }}
        .file-item .remove-btn{{
            background:#94a3b8;
            color:white;
            border:none;
            border-radius:4px;
            padding:4px 8px;
            cursor:pointer;
            font-size:12px;
        }}
        .search-box{{
            width:100%;
            padding:10px 14px;
            border:1px solid #e2e8f0;
            border-radius:8px;
            font-size:14px;
            margin-bottom:16px;
        }}
        .search-box:focus{{
            outline:none;
            border-color:#3b82f6;
        }}
        .file-count{{
            color:#64748b;
            font-size:13px;
            margin-bottom:12px;
        }}
        .preview-modal{{
            display:none;
            position:fixed;
            top:0;
            left:0;
            width:100%;
            height:100%;
            background:rgba(0,0,0,0.8);
            z-index:1000;
            justify-content:center;
            align-items:center;
        }}
        .preview-content{{
            background:white;
            border-radius:8px;
            max-width:90%;
            max-height:90%;
            overflow:auto;
            position:relative;
        }}
        .preview-close{{
            position:absolute;
            top:10px;
            right:10px;
            background:#374151;
            color:white;
            border:none;
            border-radius:4px;
            padding:8px 12px;
            cursor:pointer;
            font-size:14px;
        }}
        .preview-image{{
            max-width:800px;
            max-height:600px;
            display:block;
        }}
        .preview-text{{
            padding:20px;
            min-width:400px;
            max-width:800px;
            white-space:pre-wrap;
            font-family:monospace;
            font-size:13px;
            line-height:1.5;
        }}
    </style>
</head>
<body>
<!-- 上传区域 -->
<div class="container">
    <div class="card">
        <div class="title">Upload Files</div>
        <div class="upload-box" id="uploadBox">
            <label for="file" class="choose-btn">Choose Files</label>
            <input type="file" id="file" multiple>
            <div class="filename" id="fname">Drag & drop files here or click to select</div>
        </div>
        <div id="fileList"></div>
        <progress class="progress" id="progress" max="100" value="0"></progress>
        <div class="percent" id="percent"></div>
        <button class="upload-btn" id="uploadBtn" disabled>Start Upload</button>
        <div class="status" id="status"></div>
    </div>

    <!-- 文件列表区域 -->
    <div class="card">
        <div class="title">Download Files ({total_files} total)</div>
        <input type="text" class="search-box" id="searchBox" placeholder="Search files...">
        <div class="file-count" id="fileCount">Showing all files</div>
        <ul class="file-list" id="fileListContainer">
            {file_list}
        </ul>
    </div>
</div>

<!-- 预览弹窗 -->
<div class="preview-modal" id="previewModal">
    <div class="preview-content">
        <button class="preview-close" onclick="closePreview()">Close</button>
        <div id="previewBody"></div>
    </div>
</div>

<script>
    // JS 变量获取DOM元素
    const fileInput = document.getElementById('file');
    const uploadBtn = document.getElementById('uploadBtn');
    const fname = document.getElementById('fname');
    const progress = document.getElementById('progress');
    const percent = document.getElementById('percent');
    const status = document.getElementById('status');
    const uploadBox = document.getElementById('uploadBox');
    const fileListDiv = document.getElementById('fileList');
    let selectedFiles = [];  // 保存选中的文件

    // 选择文件后更新列表
    fileInput.onchange = () => {{
        selectedFiles = Array.from(fileInput.files);
        updateFileList();
    }};

    // 更新待上传文件列表
    function updateFileList() {{
        if (selectedFiles.length === 0) {{
            fileListDiv.innerHTML = '';
            fname.textContent = 'Drag & drop files here or click to select';
            uploadBtn.disabled = true;
            return;
        }}
        fname.textContent = `${{selectedFiles.length}} file(s) selected`;
        uploadBtn.disabled = false;
        
        let html = '';
        selectedFiles.forEach((file, index) => {{
            html += `<div class="file-item">
                <span>${{file.name}} (${{formatSize(file.size)}})</span>
                <button class="remove-btn" onclick="removeFile(${{index}})">Remove</button>
            </div>`;
        }});
        fileListDiv.innerHTML = html;
    }}

    // 文件大小格式化
    function formatSize(bytes) {{
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
        return (bytes / (1024 * 1024 * 1024)).toFixed(1) + ' GB';
    }}

    // 移除选中的文件
    window.removeFile = (index) => {{
        selectedFiles.splice(index, 1);
        updateFileList();
    }};

    // 拖拽上传样式
    uploadBox.ondragover = (e) => {{
        e.preventDefault();
        uploadBox.classList.add('dragover');
    }};

    uploadBox.ondragleave = () => {{
        uploadBox.classList.remove('dragover');
    }};

    // 拖拽放入文件
    uploadBox.ondrop = (e) => {{
        e.preventDefault();
        uploadBox.classList.remove('dragover');
        const files = Array.from(e.dataTransfer.files);
        selectedFiles = selectedFiles.concat(files);
        updateFileList();
    }};

    // 开始上传
    uploadBtn.onclick = async () => {{
        if (selectedFiles.length === 0) return;
        uploadBtn.disabled = true;
        progress.style.display = 'block';

        // 逐个上传
        for (let i = 0; i < selectedFiles.length; i++) {{
            const file = selectedFiles[i];
            status.textContent = `Uploading: ${{file.name}} (${{i + 1}}/${{selectedFiles.length}})`;
            
            await uploadSingleFile(file, i, selectedFiles.length);
        }}

        status.textContent = 'All uploads completed!';
        uploadBtn.textContent = 'Done';
        setTimeout(() => location.reload(), 1500);
    }};

    // 单个文件上传
    function uploadSingleFile(file, index, total) {{
        return new Promise((resolve, reject) => {{
            const form = new FormData();
            form.append('file', file);
            const xhr = new XMLHttpRequest();
            xhr.open('POST', '/');

            // 上传进度
            xhr.upload.onprogress = e => {{
                if (e.lengthComputable) {{
                    const p = (e.loaded / e.total) * 100;
                    progress.value = p;
                    percent.textContent = `File ${{index + 1}}/${{total}}: ${{p.toFixed(1)}}%`;
                }}
            }};

            xhr.onload = () => {{
                if (xhr.status === 200) {{
                    resolve();
                }} else {{
                    status.textContent = `Upload failed: ${{file.name}} (Error ${{xhr.status}})`;
                    reject(new Error(`HTTP ${{xhr.status}}`));
                }}
            }};
            xhr.onerror = () => {{
                status.textContent = `Upload failed: ${{file.name}}`;
                reject(new Error('Network error'));
            }};
            xhr.send(form);
        }});
    }}

    // 删除文件
    window.deleteFile = (encodedName, displayName) => {{
        if (!confirm(`Are you sure you want to delete "${{displayName}}"?`)) return;
        
        fetch('/delete/' + encodedName, {{ method: 'GET' }})
            .then(r => r.json())
            .then(data => {{
                if (data.success) {{
                    location.reload();
                }} else {{
                    alert('Delete failed: ' + (data.error || ''));
                }}
            }})
            .catch(() => alert('Delete failed'));
    }};

    // 文件搜索
    const searchBox = document.getElementById('searchBox');
    const fileListContainer = document.getElementById('fileListContainer');
    const fileCount = document.getElementById('fileCount');
    const allFiles = Array.from(fileListContainer.querySelectorAll('li'));

    searchBox.addEventListener('input', (e) => {{
        const query = e.target.value.toLowerCase();
        let visibleCount = 0;
        
        allFiles.forEach(li => {{
            const fileName = li.querySelector('a').textContent.toLowerCase();
            if (fileName.includes(query)) {{
                li.style.display = 'flex';
                visibleCount++;
            }} else {{
                li.style.display = 'none';
            }}
        }});
        
        fileCount.textContent = query 
            ? `Found ${{visibleCount}} file(s) matching "${{query}}"`
            : `Showing all ${{allFiles.length}} files`;
    }});

    // 预览相关
    const previewModal = document.getElementById('previewModal');
    const previewBody = document.getElementById('previewBody');

    // 点击预览
    fileListContainer.addEventListener('click', (e) => {{
        const link = e.target.closest('a[data-preview]');
        if (link) {{
            e.preventDefault();
            const previewType = link.dataset.preview;
            const filename = link.dataset.filename;
            openPreview(previewType, filename, link.textContent);
        }}
    }});

    // 打开预览
    async function openPreview(type, encodedFilename, displayName) {{
        try {{
            const response = await fetch('/' + encodedFilename);
            if (!response.ok) throw new Error('Failed to load file');
            
            previewBody.innerHTML = '';
            
            if (type === 'image') {{
                const blob = await response.blob();
                const url = URL.createObjectURL(blob);
                const img = document.createElement('img');
                img.src = url;
                img.className = 'preview-image';
                img.alt = displayName;
                previewBody.appendChild(img);
            }} else if (type === 'text') {{
                const text = await response.text();
                const pre = document.createElement('pre');
                pre.className = 'preview-text';
                pre.textContent = text;
                previewBody.appendChild(pre);
            }}
            
            previewModal.style.display = 'flex';
        }} catch (err) {{
            alert('Preview failed: ' + err.message);
        }}
    }}

    // 关闭预览
    window.closePreview = () => {{
        previewModal.style.display = 'none';
        previewBody.innerHTML = '';
    }};

    // 点击空白关闭预览
    previewModal.addEventListener('click', (e) => {{
        if (e.target === previewModal) {{
            closePreview();
        }}
    }});

    // 快捷键：ESC关闭预览 / / 键快速搜索
    document.addEventListener('keydown', (e) => {{
        if (e.key === 'Escape' && previewModal.style.display === 'flex') {{
            closePreview();
        }}
        if (e.key === '/' && document.activeElement !== searchBox) {{
            e.preventDefault();
            searchBox.focus();
        }}
    }});
</script>
</body>
</html>
        '''
        self.wfile.write(html.encode('utf-8'))

    def do_POST(self):
        """处理POST请求：文件上传"""
        try:
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={'REQUEST_METHOD': 'POST'}
            )

            # 接收上传的文件
            if 'file' in form:
                file_item = form['file']
                if file_item.file and file_item.filename:
                    fn = os.path.basename(file_item.filename)
                    file_path = os.path.join(UPLOAD_DIR, fn)
                    
                    # 文件名重复自动重命名
                    base, ext = os.path.splitext(file_path)
                    counter = 1
                    while os.path.exists(file_path):
                        file_path = f"{base}_{counter}{ext}"
                        counter += 1
                    
                    # 写入文件
                    with open(file_path, 'wb') as f:
                        while True:
                            data = file_item.file.read(8192)
                            if not data:
                                break
                            f.write(data)
                    print(f'✅ Saved: {os.path.basename(file_path)}')

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'OK')
        except Exception as e:
            print(f'❌ Upload error: {e}')
            self.send_error(500, str(e))

# 启动服务器
if __name__ == '__main__':
    port = 8888
    print(f"🚀 Server running at http://127.0.0.1:{port}")
    print(f"🌐 LAN access: http://0.0.0.0:{port}")
    print(f"📂 Files stored in: {UPLOAD_DIR}\n")
    HTTPServer(('0.0.0.0', port), UploadHandler).serve_forever()