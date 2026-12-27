@echo off
chcp 65001 >nul
cd /d "%~dp0web"
echo 正在启动 Aether GT-V8 三维建模检视网页 (http://127.0.0.1:8765/) ...
start "" "http://127.0.0.1:8765/"
python -m http.server 8765 --bind 127.0.0.1
