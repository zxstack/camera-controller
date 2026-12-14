import os
import time
import socket
import signal
import subprocess
import threading
import urllib.request
import urllib.error
from datetime import datetime

class CameraClient:
    def __init__(self, ip="192.168.0.174", http_port=80, rtsp_port=554, profile_token="Profile_1"):
        self.ip = ip
        self.http_port = http_port
        self.rtsp_port = rtsp_port
        self.profile_token = profile_token
        
        self.main_rtsp = f"rtsp://{self.ip}:{self.rtsp_port}/0/av0"
        self.sub_rtsp = f"rtsp://{self.ip}:{self.rtsp_port}/0/av1"
        self.ptz_service = f"http://{self.ip}:{self.http_port}/onvif/PTZ"
        
        self._record_proc = None
        self._record_file = None
        self._recording_start_time = None
        self._lock = threading.RLock()

    def is_online(self, timeout=1.0):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(timeout)
            code = s.connect_ex((self.ip, self.rtsp_port))
            s.close()
            return code == 0
        except Exception:
            return False

    def _soap_request(self, action, body_xml, timeout=2.0):
        envelope = f"""<?xml version="1.0" encoding="utf-8"?>
        <soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope"
                       xmlns:tptz="http://www.onvif.org/ver20/ptz/wsdl"
                       xmlns:tt="http://www.onvif.org/ver10/schema">
            <soap:Header/>
            <soap:Body>
                {body_xml}
            </soap:Body>
        </soap:Envelope>"""
        headers = {
            "Content-Type": f'application/soap+xml; charset=utf-8; action="{action}"',
            "Content-Length": str(len(envelope.encode('utf-8')))
        }
        req = urllib.request.Request(self.ptz_service, data=envelope.encode('utf-8'), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status == 200
        except Exception as e:
            return False

    def move(self, pan, tilt, timeout_str="PT1S"):
        """
        pan: float from -1.0 to 1.0
        tilt: float from -1.0 to 1.0
        """
        body = f"""<tptz:ContinuousMove>
            <tptz:ProfileToken>{self.profile_token}</tptz:ProfileToken>
            <tptz:Velocity>
                <tt:PanTilt x="{pan:.2f}" y="{tilt:.2f}" space="http://www.onvif.org/ver10/tptz/PanTiltSpaces/VelocityGenericSpace"/>
            </tptz:Velocity>
            <tptz:Timeout>{timeout_str}</tptz:Timeout>
        </tptz:ContinuousMove>"""
        return self._soap_request("http://www.onvif.org/ver20/ptz/wsdl/ContinuousMove", body)

    def zoom(self, speed, timeout_str="PT1S"):
        """
        speed: float from -1.0 (zoom out) to 1.0 (zoom in)
        """
        body = f"""<tptz:ContinuousMove>
            <tptz:ProfileToken>{self.profile_token}</tptz:ProfileToken>
            <tptz:Velocity>
                <tt:Zoom x="{speed:.2f}" space="http://www.onvif.org/ver10/tptz/ZoomSpaces/VelocityGenericSpace"/>
            </tptz:Velocity>
            <tptz:Timeout>{timeout_str}</tptz:Timeout>
        </tptz:ContinuousMove>"""
        return self._soap_request("http://www.onvif.org/ver20/ptz/wsdl/ContinuousMove", body)

    def stop(self):
        body = f"""<tptz:Stop>
            <tptz:ProfileToken>{self.profile_token}</tptz:ProfileToken>
            <tptz:PanTilt>true</tptz:PanTilt>
            <tptz:Zoom>true</tptz:Zoom>
        </tptz:Stop>"""
        return self._soap_request("http://www.onvif.org/ver20/ptz/wsdl/Stop", body)

    def take_snapshot(self, output_dir=None):
        if output_dir is None:
            output_dir = os.path.expanduser("~/الصور/الكاميرا")
        os.makedirs(output_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"snapshot_{timestamp}.jpg"
        filepath = os.path.join(output_dir, filename)
        
        cmd = [
            "ffmpeg", "-rtsp_transport", "tcp",
            "-i", self.main_rtsp,
            "-frames:v", "1",
            "-y", filepath
        ]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
        if res.returncode == 0 and os.path.exists(filepath) and os.path.getsize(filepath) > 0:
            return filepath
        return None

    def start_recording(self, output_dir=None):
        with self._lock:
            if self._record_proc is not None and self._record_proc.poll() is None:
                return False, "التسجيل قيد العمل بالفعل"
                
            if output_dir is None:
                output_dir = os.path.expanduser("~/الفيديوهات/الكاميرا")
            os.makedirs(output_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"record_{timestamp}.mp4"
            filepath = os.path.join(output_dir, filename)
            
            cmd = [
                "ffmpeg", "-y", "-rtsp_transport", "tcp",
                "-i", self.main_rtsp,
                "-c:v", "copy",
                "-c:a", "aac",
                filepath
            ]
            try:
                self._record_proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self._record_file = filepath
                self._recording_start_time = time.time()
                return True, filepath
            except Exception as e:
                self._record_proc = None
                return False, str(e)

    def stop_recording(self):
        with self._lock:
            if self._record_proc is None:
                return False, "لا يوجد تسجيل نشط"
                
            proc = self._record_proc
            file = self._record_file
            self._record_proc = None
            self._record_file = None
            self._recording_start_time = None
            
            try:
                proc.send_signal(signal.SIGINT)
                proc.wait(timeout=4)
            except Exception:
                try:
                    proc.kill()
                    proc.wait(timeout=2)
                except:
                    pass
            
            if file and os.path.exists(file) and os.path.getsize(file) > 0:
                return True, file
            return False, "الملف فارغ أو فشل التسجيل"

    def is_recording(self):
        with self._lock:
            return self._record_proc is not None and self._record_proc.poll() is None

    def get_recording_duration(self):
        with self._lock:
            if self._recording_start_time and self._record_proc is not None and self._record_proc.poll() is None:
                return int(time.time() - self._recording_start_time)
            return 0
