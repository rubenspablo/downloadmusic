import os
import shutil
import uuid
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import yt_dlp

app = FastAPI(title="YouTube Music Downloader")

# Configuração de pastas
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
os.makedirs("static", exist_ok=True)

# Servir arquivos estáticos
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_index():
    return FileResponse("static/index.html")

def cleanup_file(path: str):
    """Remove o arquivo após o download."""
    if os.path.exists(path):
        try:
            os.remove(path)
        except Exception as e:
            print(f"Erro ao remover arquivo {path}: {e}")

@app.get("/api/info")
async def get_video_info(url: str):
    """Retorna informações básicas do vídeo."""
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                "title": info.get('title'),
                "thumbnail": info.get('thumbnail'),
                "duration": info.get('duration'),
                "uploader": info.get('uploader')
            }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/download")
async def download_content(url: str, type: str, format: str, background_tasks: BackgroundTasks):
    """Suporta áudio (mp3, wav, best) e vídeo (mp4)."""
    file_id = str(uuid.uuid4())
    output_template = os.path.join(DOWNLOAD_DIR, f"{file_id}.%(ext)s")
    
    has_ffmpeg = shutil.which("ffmpeg") is not None

    ydl_opts = {
        'outtmpl': output_template,
        'quiet': True,
        'no_warnings': True,
    }

    # Configuração se for ÁUDIO
    if type == "audio":
        ydl_opts['format'] = 'bestaudio/best'
        ydl_opts['writethumbnail'] = True
        
        if format in ["mp3", "wav"] and has_ffmpeg:
            ydl_opts['postprocessors'] = [
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': format,
                    'preferredquality': '192',
                },
                {
                    'key': 'EmbedThumbnail',
                },
                {
                    'key': 'FFmpegMetadata',
                    'add_metadata': True,
                }
            ]
        else:
            # Fallback sem FFmpeg ou formato Original
            ydl_opts['format'] = 'bestaudio[ext=m4a]/bestaudio/best'
            if has_ffmpeg:
                ydl_opts['postprocessors'] = [{'key': 'EmbedThumbnail'}, {'key': 'FFmpegMetadata'}]
    
    # Configuração se for VÍDEO
    else:
        ydl_opts['format'] = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'
        ydl_opts['writethumbnail'] = True
        if has_ffmpeg:
            ydl_opts['postprocessors'] = [{'key': 'EmbedThumbnail'}, {'key': 'FFmpegMetadata'}]

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            
            # Localizar arquivo real
            files = [f for f in os.listdir(DOWNLOAD_DIR) if f.startswith(file_id) and not f.endswith('.jpg') and not f.endswith('.webp')]
            if not files:
                raise HTTPException(status_code=500, detail="Arquivo não encontrado após download.")
            
            file_path = os.path.join(DOWNLOAD_DIR, files[0])
            ext = files[0].split('.')[-1]

            # Limpeza de título mais robusta, preservando espaços e acentos comuns se possível, 
            # mas sendo seguro para nomes de arquivo
            clean_title = info.get('title', 'music').replace('/', '_').replace('\\', '_').replace('|', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_')
            filename = f"{clean_title}.{ext}"
            
            background_tasks.add_task(cleanup_file, file_path)
            
            # Limpar thumbnails temporárias se existirem
            for f in os.listdir(DOWNLOAD_DIR):
                if f.startswith(file_id) and (f.endswith('.jpg') or f.endswith('.webp')):
                    background_tasks.add_task(cleanup_file, os.path.join(DOWNLOAD_DIR, f))

            media_types = {
                'mp3': 'audio/mpeg',
                'wav': 'audio/wav',
                'mp4': 'video/mp4',
                'm4a': 'audio/mp4',
                'webm': 'audio/webm'
            }
            media_type = media_types.get(ext, 'application/octet-stream')
            
            return FileResponse(
                path=file_path,
                filename=filename,
                media_type=media_type
            )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
