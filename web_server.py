import os
import subprocess
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from camera_client import CameraClient

client = CameraClient(ip="192.168.0.174")

HTML_PAGE = """<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>كاميرا المراقبة الذكية - البث المباشر</title>
    <style>
        body {
            background-color: #0f172a;
            color: #f8fafc;
            font-family: system-ui, -apple-system, sans-serif;
            margin: 0;
            display: flex;
            flex-direction: column;
            align-items: center;
            min-height: 100vh;
        }
        header {
            width: 100%;
            background: #1e293b;
            padding: 14px 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-sizing: border-box;
            border-bottom: 1px solid #334155;
        }
        .status-badge {
            background-color: #065f46;
            color: #34d399;
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 13px;
            font-weight: bold;
        }
        .main-container {
            display: flex;
            flex-direction: row;
            flex-wrap: wrap;
            gap: 24px;
            margin: 24px;
            justify-content: center;
            max-width: 1200px;
            width: 100%;
        }
        .video-box {
            background: #020617;
            border-radius: 16px;
            overflow: hidden;
            border: 2px solid #334155;
            box-shadow: 0 10px 25px rgba(0,0,0,0.5);
            max-width: 800px;
            width: 100%;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 450px;
            position: relative;
            cursor: grab;
            user-select: none;
        }
        .video-box:active {
            cursor: grabbing;
        }
        .video-box img {
            width: 100%;
            height: auto;
            display: block;
            pointer-events: none;
        }
        .zoom-badge {
            position: absolute;
            top: 14px;
            right: 14px;
            background: rgba(15, 23, 42, 0.90);
            color: #38bdf8;
            padding: 6px 14px;
            border-radius: 14px;
            font-weight: bold;
            font-size: 13px;
            border: 1.5px solid #0284c7;
            display: none;
            pointer-events: none;
            z-index: 10;
            box-shadow: 0 4px 10px rgba(0,0,0,0.4);
        }
        .controls-panel {
            background: #1e293b;
            border-radius: 16px;
            padding: 20px;
            border: 1px solid #334155;
            display: flex;
            flex-direction: column;
            gap: 16px;
            width: 280px;
        }
        .panel-title {
            font-size: 16px;
            font-weight: bold;
            color: #38bdf8;
            border-bottom: 1px solid #334155;
            padding-bottom: 8px;
            margin: 0;
        }
        .d-pad {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 8px;
            justify-items: center;
            margin: 8px 0;
        }
        .ptz-btn {
            width: 60px;
            height: 54px;
            background: #334155;
            color: white;
            border: 1px solid #475569;
            border-radius: 10px;
            font-size: 20px;
            cursor: pointer;
            transition: all 0.15s;
            display: flex;
            align-items: center;
            justify-content: center;
            user-select: none;
        }
        .ptz-btn:hover {
            background: #0284c7;
            border-color: #38bdf8;
        }
        .ptz-btn:active {
            background: #0369a1;
            transform: scale(0.95);
        }
        .ptz-stop {
            background: #ef4444;
            border-color: #dc2626;
        }
        .ptz-stop:hover {
            background: #dc2626;
        }
        .zoom-row {
            display: flex;
            gap: 8px;
            justify-content: center;
        }
        .zoom-btn {
            flex: 1;
            padding: 10px;
            background: #334155;
            color: white;
            border: 1px solid #475569;
            border-radius: 8px;
            font-weight: bold;
            font-size: 13px;
            cursor: pointer;
            user-select: none;
            transition: all 0.15s;
        }
        .zoom-btn:hover {
            background: #0284c7;
            border-color: #38bdf8;
        }
        .zoom-btn:active {
            background: #0369a1;
        }
        .action-btn {
            background: #0284c7;
            color: white;
            border: none;
            padding: 12px 16px;
            border-radius: 8px;
            font-weight: bold;
            cursor: pointer;
            font-size: 14px;
            width: 100%;
            transition: background 0.15s;
        }
        .action-btn:hover {
            background: #0369a1;
        }
    </style>
</head>
<body>
    <header>
        <div>
            <h2 style="margin: 0; font-size: 18px;">كاميرا المراقبة الذكية (Web Viewer)</h2>
            <small style="color: #94a3b8;">IP: 192.168.0.174</small>
        </div>
        <span class="status-badge">● متصلة</span>
    </header>

    <div class="main-container">
        <div class="video-box" id="videoBox">
            <span class="zoom-badge" id="zoomBadge">🔍 1.0x</span>
            <img id="camImg" src="/stream.mjpg" alt="Live Camera Stream">
        </div>

        <div class="controls-panel">
            <h3 class="panel-title">تحكم بالحركة (PTZ)</h3>
            <div class="d-pad">
                <div></div>
                <button class="ptz-btn" onmousedown="ptz('up')" onmouseup="stop()" ontouchstart="ptz('up')" ontouchend="stop()">▲</button>
                <div></div>
                <button class="ptz-btn" onmousedown="ptz('left')" onmouseup="stop()" ontouchstart="ptz('left')" ontouchend="stop()">◄</button>
                <button class="ptz-btn ptz-stop" onclick="stop()">⏹</button>
                <button class="ptz-btn" onmousedown="ptz('right')" onmouseup="stop()" ontouchstart="ptz('right')" ontouchend="stop()">►</button>
                <div></div>
                <button class="ptz-btn" onmousedown="ptz('down')" onmouseup="stop()" ontouchstart="ptz('down')" ontouchend="stop()">▼</button>
                <div></div>
            </div>

            <h3 class="panel-title">التكبير والتصغير (عجلة الماوس)</h3>
            <div class="zoom-row">
                <button class="zoom-btn" onclick="zoom('in')">🔍+ تكبير</button>
                <button class="zoom-btn" onclick="zoom('out')">🔍- تصغير</button>
                <button class="zoom-btn" onclick="resetZoom()">1x</button>
            </div>

            <h3 class="panel-title">الأدوات</h3>
            <button class="action-btn" onclick="takeSnapshot()">📸 التقاط صورة وتنزيلها</button>
        </div>
    </div>

    <script>
        const videoBox = document.getElementById('videoBox');
        const img = document.getElementById('camImg');
        const zoomBadge = document.getElementById('zoomBadge');
        let webZoom = 1.0;
        let originX = 50;
        let originY = 50;

        function setWebZoom(val, cx, cy) {
            webZoom = Math.max(1.0, Math.min(6.0, Math.round(val * 100) / 100));
            if (cx !== undefined && cy !== undefined) {
                originX = cx;
                originY = cy;
            } else if (webZoom <= 1.01) {
                originX = 50;
                originY = 50;
            }
            img.style.transformOrigin = `${originX}% ${originY}%`;
            img.style.transform = `scale(${webZoom})`;
            img.style.transition = 'transform 0.12s ease-out';
            zoomBadge.innerText = '🔍 ' + webZoom.toFixed(1) + 'x';
            zoomBadge.style.display = webZoom > 1.01 ? 'inline-block' : 'none';
        }

        function resetZoom() {
            setWebZoom(1.0);
        }

        // Mouse Wheel Zoom following cursor
        videoBox.addEventListener('wheel', function(e) {
            e.preventDefault();
            const rect = videoBox.getBoundingClientRect();
            const cx = ((e.clientX - rect.left) / rect.width) * 100;
            const cy = ((e.clientY - rect.top) / rect.height) * 100;
            if (e.deltaY < 0) {
                setWebZoom(webZoom + 0.25, cx, cy);
            } else {
                setWebZoom(webZoom - 0.25, cx, cy);
            }
        }, { passive: false });

        videoBox.addEventListener('dblclick', function() {
            resetZoom();
        });

        function zoom(dir) {
            if (dir === 'in') setWebZoom(webZoom + 0.25);
            else if (dir === 'out') setWebZoom(webZoom - 0.25);
        }

        function ptz(dir) {
            fetch('/api/move?dir=' + dir);
        }
        function stop() {
            fetch('/api/stop');
        }
        function takeSnapshot() {
            window.open('/api/snapshot', '_blank');
        }

        window.addEventListener('keydown', function(e) {
            if (e.key === 'ArrowUp') ptz('up');
            else if (e.key === 'ArrowDown') ptz('down');
            else if (e.key === 'ArrowLeft') ptz('left');
            else if (e.key === 'ArrowRight') ptz('right');
            else if (e.key === '+' || e.key === '=') zoom('in');
            else if (e.key === '-' || e.key === '_') zoom('out');
            else if (e.key === '0') resetZoom();
            else if (e.key === ' ') stop();
        });
        window.addEventListener('keyup', function(e) {
            if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key)) {
                stop();
            }
        });
    </script>
</body>
</html>
"""

class CameraHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        
        if url.path == "/" or url.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode('utf-8'))
            
        elif url.path == "/api/move":
            qs = parse_qs(url.query)
            d = qs.get("dir", [""])[0]
            if d == "up":
                client.move(0.0, 0.4)
            elif d == "down":
                client.move(0.0, -0.4)
            elif d == "left":
                client.move(0.4, 0.0) # Inverted: Left sends +0.4
            elif d == "right":
                client.move(-0.4, 0.0) # Inverted: Right sends -0.4
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
            
        elif url.path == "/api/stop":
            client.stop()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
            
        elif url.path == "/api/snapshot":
            snap = client.take_snapshot()
            if snap and os.path.exists(snap):
                with open(snap, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Disposition", f'attachment; filename="{os.path.basename(snap)}"')
                self.end_headers()
                self.wfile.write(data)
            else:
                self.send_response(500)
                self.end_headers()
                
        elif url.path == "/stream.mjpg":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.send_header("Cache-Control", "no-cache, private")
            self.send_header("Pragma", "no-cache")
            self.end_headers()
            
            # Pipe ffmpeg MJPEG stream with exact matching boundary tag
            cmd = [
                "ffmpeg", "-loglevel", "quiet",
                "-rtsp_transport", "tcp",
                "-i", client.sub_rtsp,
                "-an",
                "-f", "mpjpeg",
                "-boundary_tag", "frame",
                "-q:v", "5",
                "-r", "15",
                "-"
            ]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10**6)
            try:
                while True:
                    chunk = proc.stdout.read(4096)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
            except:
                pass
            finally:
                proc.kill()
        else:
            self.send_response(404)
            self.end_headers()

def run_server(port=8088):
    server = HTTPServer(("0.0.0.0", port), CameraHandler)
    print(f"Server started on http://localhost:{port}")
    server.serve_forever()

if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8088
    run_server(port)
