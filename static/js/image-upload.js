document.addEventListener('DOMContentLoaded', function() {
    setupUploadZone();
    loadImages();
    loadFilters();
});

function setupUploadZone() {
    const zone = document.getElementById('uploadZone');
    const input = document.getElementById('uploadInput');
    const progress = document.getElementById('uploadProgress');
    const progressBar = document.getElementById('uploadProgressBar');
    const progressText = document.getElementById('uploadProgressText');

    zone.addEventListener('click', () => input.click());
    zone.addEventListener('dragover', (e) => { e.preventDefault(); zone.classList.add('drag-over'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('drag-over'));
    zone.addEventListener('drop', (e) => {
        e.preventDefault();
        zone.classList.remove('drag-over');
        handleFiles(e.dataTransfer.files);
    });
    input.addEventListener('change', () => handleFiles(input.files));

    async function handleFiles(files) {
        if (!files.length) return;
        progress.classList.remove('d-none');
        const formData = new FormData();
        for (const f of files) {
            formData.append('files', f);
        }
        formData.append('class_id', document.getElementById('filterClass').value || '');
        formData.append('scene_id', document.getElementById('filterScene').value || '');

        try {
            progressText.textContent = `正在上传 ${files.length} 个文件...`;
            progressBar.style.width = '50%';
            await apiPost('/api/images/upload', formData);
            progressBar.style.width = '100%';
            progressText.textContent = '上传完成!';
            setTimeout(() => {
                progress.classList.add('d-none');
                progressBar.style.width = '0%';
                loadImages();
            }, 1000);
        } catch (e) {
            progressText.textContent = '上传失败: ' + e.message;
            progressBar.classList.replace('progress-bar', 'progress-bar bg-danger');
        }
    }
}

async function loadImages(page = 1) {
    const grid = document.getElementById('imageGrid');
    grid.innerHTML = '<p class="text-muted text-center w-100 py-5">加载中...</p>';

    const params = {
        page,
        per_page: 20,
        class_id: document.getElementById('filterClass').value,
        scene_id: document.getElementById('filterScene').value,
        status: document.getElementById('filterStatus').value,
        date_from: document.getElementById('filterDateFrom').value,
        date_to: document.getElementById('filterDateTo').value,
    };
    Object.keys(params).forEach(k => { if (!params[k]) delete params[k]; });

    try {
        const data = await apiGet('/api/images', params);
        if (!data.images || data.images.length === 0) {
            grid.innerHTML = `
                <div class="text-center w-100 py-5">
                    <i class="bi bi-inbox" style="font-size: 48px; color: #ccc;"></i>
                    <p class="text-muted mt-2">暂无图片，请上传</p>
                </div>`;
            return;
        }
        grid.innerHTML = data.images.map(img => `
            <div class="image-card" onclick="location.href='/images/${img.id}'">
                <img src="/uploads/${img.file_path}" class="thumb" alt="${img.original_filename}"
                     onerror="this.src='data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%22240%22 height=%22160%22><rect fill=%22%23f0f1f5%22 width=%22240%22 height=%22160%22/><text x=%2250%25%22 y=%2250%25%22 text-anchor=%22middle%22 fill=%22%23aaa%22 font-size=%2214%22>No Image</text></svg>'">
                <div class="card-info">
                    <div class="d-flex justify-content-between align-items-center mb-1">
                        <span class="badge bg-light text-dark">${img.class_name || '-'}</span>
                        <span class="status-badge status-${img.status}">${{pending:'待分析',analyzing:'分析中',completed:'已完成',error:'异常'}[img.status]||img.status}</span>
                    </div>
                    <small class="text-muted">${formatDate(img.upload_time)}</small>
                </div>
            </div>
        `).join('');

        renderPagination(data.pages, data.page, loadImages);
    } catch (e) {
        grid.innerHTML = `<p class="text-danger text-center w-100 py-5">加载失败: ${e.message}</p>`;
    }
}

function renderPagination(totalPages, currentPage, callback) {
    const ul = document.querySelector('#pagination ul');
    if (!ul) return;
    ul.innerHTML = '';
    for (let i = 1; i <= totalPages; i++) {
        const li = document.createElement('li');
        li.className = `page-item ${i === currentPage ? 'active' : ''}`;
        li.innerHTML = `<a class="page-link" href="#">${i}</a>`;
        li.addEventListener('click', (e) => { e.preventDefault(); callback(i); });
        ul.appendChild(li);
    }
}

async function loadFilters() {
    try {
        const classes = await apiGet('/api/classes');
        const scenes = await apiGet('/api/scenes');
        ['filterClass'].forEach(id => {
            const sel = document.getElementById(id);
            if (sel && classes.classes) {
                classes.classes.forEach(c => {
                    sel.innerHTML += `<option value="${c.id}">${c.name}</option>`;
                });
            }
        });
        ['filterScene'].forEach(id => {
            const sel = document.getElementById(id);
            if (sel && scenes.scenes) {
                scenes.scenes.forEach(s => {
                    sel.innerHTML += `<option value="${s.id}">${s.name}</option>`;
                });
            }
        });
    } catch (e) {
        console.error('Failed to load filters:', e);
    }
}

// Filter change handlers
['filterClass','filterScene','filterStatus','filterDateFrom','filterDateTo'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener('change', () => loadImages());
});
