document.addEventListener('DOMContentLoaded', () => {
    const urlInput = document.getElementById('url-input');
    const downloadBtn = document.getElementById('download-btn');
    const typeBtns = document.querySelectorAll('.type-btn');
    const formatSelect = document.getElementById('format-select');
    const btnText = downloadBtn.querySelector('.btn-text');
    const btnLoader = document.getElementById('btn-loader');
    const statusCard = document.getElementById('status-card');
    const videoThumb = document.getElementById('video-thumb');
    const videoTitle = document.getElementById('video-title');
    const videoUploader = document.getElementById('video-uploader');
    const progressFill = document.getElementById('progress-fill');
    const statusText = document.getElementById('status-text');
    const errorMsg = document.getElementById('error-msg');

    let selectedType = 'audio';

    // Alternar tipo Áudio/Vídeo
    typeBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            typeBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            selectedType = btn.dataset.type;
            updateFormatOptions();
        });
    });

    function updateFormatOptions() {
        formatSelect.innerHTML = '';
        if (selectedType === 'audio') {
            formatSelect.innerHTML = `
                <option value="mp3">MP3</option>
                <option value="wav">WAV</option>
                <option value="best">Original (HQ)</option>
            `;
        } else {
            formatSelect.innerHTML = `
                <option value="mp4">MP4 (Vídeo)</option>
            `;
        }
    }

    // Initial call to set default options
    updateFormatOptions();

    downloadBtn.addEventListener('click', async () => {
        const url = urlInput.value.trim();
        const format = formatSelect.value;
        if (!url) {
            showError('Por favor, insira uma URL do YouTube.');
            return;
        }

        resetUI();
        setLoading(true);

        try {
            // 1. Buscar info do vídeo primeiro
            statusText.innerText = 'Buscando informações...';
            const infoRes = await fetch(`/api/info?url=${encodeURIComponent(url)}`);
            if (!infoRes.ok) throw new Error('Vídeo não encontrado ou URL inválida.');

            const info = await infoRes.json();
            showStatus(info);

            // 2. Iniciar download
            statusText.innerText = 'Processando download...';
            progressFill.style.width = '60%'; // Fake progress for UX

            const response = await fetch(`/api/download?url=${encodeURIComponent(url)}&type=${selectedType}&format=${format}`);

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.detail || 'Erro ao processar download.');
            }

            // Pegar o nome do arquivo do header Content-Disposition se disponível
            const contentDisposition = response.headers.get('Content-Disposition');
            let filename = 'music.mp3';
            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="(.+)"/);
                if (filenameMatch) filename = filenameMatch[1];
            }

            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = downloadUrl;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            a.remove();

            progressFill.style.width = '100%';
            statusText.innerText = 'Download concluído!';
            setLoading(false);

        } catch (err) {
            showError(err.message);
            setLoading(false);
        }
    });

    function setLoading(isLoading) {
        if (isLoading) {
            downloadBtn.disabled = true;
            btnText.style.display = 'none';
            btnLoader.style.display = 'block';
        } else {
            downloadBtn.disabled = false;
            btnText.style.display = 'block';
            btnLoader.style.display = 'none';
        }
    }

    function showStatus(info) {
        statusCard.classList.remove('hidden');
        videoThumb.src = info.thumbnail;
        videoTitle.innerText = info.title;
        videoUploader.innerText = info.uploader;
        progressFill.style.width = '20%';
        errorMsg.classList.add('hidden');
    }

    function showError(msg) {
        errorMsg.innerText = msg;
        errorMsg.classList.remove('hidden');
        statusCard.classList.add('hidden');
    }

    function resetUI() {
        errorMsg.classList.add('hidden');
        statusCard.classList.add('hidden');
        progressFill.style.width = '0%';
    }
});
