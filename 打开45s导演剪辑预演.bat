@echo off
chcp 65001 >nul
cd /d "%~dp0web"
echo 正在启动 Aether GT-V8 45s 导演剪辑版 v2 网页实时预演 (http://127.0.0.1:8765/previz.html) ...
start "" "http://127.0.0.1:8765/previz.html"
python -m http.server 8765 --bind 127.0.0.1
