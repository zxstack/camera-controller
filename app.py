#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time
import subprocess
import threading
from datetime import datetime

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('Gst', '1.0')
from gi.repository import Gtk, Gdk, Gst, GLib

from camera_client import CameraClient

CSS_STYLE = b"""
window {
    background-color: #0f172a;
    color: #f8fafc;
}

headerbar {
    background: linear-gradient(to bottom, #1e293b, #0f172a);
    border-bottom: 1px solid #334155;
    color: #f8fafc;
}

.video-container {
    background-color: #020617;
    border-radius: 12px;
    border: 1px solid #1e293b;
}

.panel-box {
    background-color: #1e293b;
    border-radius: 14px;
    padding: 14px;
    border: 1px solid #334155;
}

.panel-title {
    font-weight: bold;
    font-size: 14px;
    color: #38bdf8;
    margin-bottom: 8px;
}

.ptz-btn {
    min-width: 50px;
    min-height: 48px;
    border-radius: 10px;
    background-color: #334155;
    color: #f8fafc;
    font-size: 18px;
    font-weight: bold;
    border: 1px solid #475569;
    box-shadow: 0 2px 4px rgba(0,0,0,0.2);
}

.ptz-btn:hover {
    background-color: #0284c7;
    border-color: #38bdf8;
}

.ptz-btn:active {
    background-color: #0369a1;
}

.zoom-btn {
    min-height: 38px;
    border-radius: 8px;
    background-color: #334155;
    color: #f8fafc;
    font-size: 13px;
    font-weight: bold;
    border: 1px solid #475569;
    padding: 4px 10px;
    box-shadow: 0 2px 4px rgba(0,0,0,0.2);
}

.zoom-btn:hover {
    background-color: #0284c7;
    border-color: #38bdf8;
}

.zoom-btn:active {
    background-color: #0369a1;
}

.zoom-badge {
    background-color: rgba(15, 23, 42, 0.90);
    color: #38bdf8;
    padding: 6px 14px;
    border-radius: 14px;
    font-weight: bold;
    font-size: 13px;
    border: 1.5px solid #0284c7;
    box-shadow: 0 4px 8px rgba(0,0,0,0.4);
}

.zoom-val-badge {
    color: #38bdf8;
    font-weight: bold;
    font-size: 13px;
}

.ptz-center-btn {
    min-width: 50px;
    min-height: 48px;
    border-radius: 10px;
    background-color: #ef4444;
    color: #ffffff;
    font-size: 16px;
    font-weight: bold;
    border: 1px solid #b91c1c;
}

.ptz-center-btn:hover {
    background-color: #dc2626;
}

.action-btn {
    padding: 10px 16px;
    border-radius: 8px;
    font-weight: bold;
    font-size: 13px;
}

.btn-snapshot {
    background: linear-gradient(to bottom, #0284c7, #0369a1);
    color: white;
    border: 1px solid #38bdf8;
}
.btn-snapshot:hover {
    background: #0284c7;
}

.btn-record {
    background: linear-gradient(to bottom, #ef4444, #dc2626);
    color: white;
    border: 1px solid #f87171;
}
.btn-record:hover {
    background: #dc2626;
}

.btn-recording-active {
    background: linear-gradient(to bottom, #dc2626, #991b1b);
    color: white;
    border: 2px solid #fecaca;
}

.badge-connected {
    background-color: #065f46;
    color: #34d399;
    padding: 4px 10px;
    border-radius: 12px;
    font-weight: bold;
    font-size: 11px;
    border: 1px solid #059669;
}

.badge-disconnected {
    background-color: #7f1d1d;
    color: #fca5a5;
    padding: 4px 10px;
    border-radius: 12px;
    font-weight: bold;
    font-size: 11px;
    border: 1px solid #dc2626;
}

.recording-bar {
    background-color: rgba(220, 38, 38, 0.95);
    color: white;
    padding: 6px 14px;
    border-radius: 20px;
    font-weight: bold;
    font-size: 13px;
    box-shadow: 0 4px 6px rgba(0,0,0,0.3);
}

.toast-msg {
    background-color: rgba(15, 23, 42, 0.95);
    color: #38bdf8;
    padding: 10px 20px;
    border-radius: 8px;
    border: 1px solid #38bdf8;
    font-size: 13px;
    font-weight: bold;
    box-shadow: 0 4px 10px rgba(0,0,0,0.4);
}
"""

def get_xdg_dir(dir_type, fallback_name):
    try:
        res = subprocess.run(["xdg-user-dir", dir_type], capture_output=True, text=True)
        p = res.stdout.strip()
        if p and os.path.exists(p):
            target = os.path.join(p, "الكاميرا")
            os.makedirs(target, exist_ok=True)
            return target
    except:
        pass
    target = os.path.expanduser(f"~/{fallback_name}/الكاميرا")
    os.makedirs(target, exist_ok=True)
    return target


class SmartCameraWindow(Gtk.Window):
    def __init__(self, camera_ip="192.168.0.174"):
        super().__init__(title="كاميرا المراقبة الذكية")
        self.set_default_size(1050, 680)
        self.set_position(Gtk.WindowPosition.CENTER)

        self.camera_ip = camera_ip
        self.client = CameraClient(ip=self.camera_ip)
        self.pan_speed = 0.35
        self.tilt_speed = 0.35
        self.is_hd = True
        self.is_muted = False
        self.is_fullscreen = False

        # Digital Zoom state (1.0x to 6.0x)
        self.zoom_level = 1.0
        self._is_dragging = False
        self._drag_start_x = 0
        self._drag_start_y = 0
        self._drag_start_hadj = 0
        self._drag_start_vadj = 0

        self._timer_counter = 0
        self._checking_status = False

        self.pictures_dir = get_xdg_dir("PICTURES", "الصور")
        self.videos_dir = get_xdg_dir("VIDEOS", "الفيديوهات")

        # Load CSS
        self._load_css()

        # Initialize GStreamer Video Sink
        Gst.init(None)
        self.video_sink = Gst.ElementFactory.make("gtksink", "video_sink")
        self.video_widget = self.video_sink.props.widget
        self.pipeline = None

        # Build UI
        self._build_headerbar()
        self._build_body()

        # Connect window events
        self.connect("destroy", self.on_quit)
        self.connect("key-press-event", self.on_key_press)
        self.connect("key-release-event", self.on_key_release)

        # Periodic health check & record duration timer
        GLib.timeout_add(1000, self._periodic_timer)

        # Start Video Stream
        self.start_stream()

    def _load_css(self):
        css_provider = Gtk.CssProvider()
        css_provider.load_from_data(CSS_STYLE)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def _build_headerbar(self):
        hb = Gtk.HeaderBar()
        hb.set_show_close_button(True)
        hb.props.title = "كاميرا المراقبة الذكية"
        hb.props.subtitle = f"IP: {self.camera_ip} (TAS-Tech ONVIF / RTSP)"
        self.set_titlebar(hb)

        # Status badge
        self.status_badge = Gtk.Label(label="● متصلة")
        self.status_badge.get_style_context().add_class("badge-connected")
        hb.pack_start(self.status_badge)

        # Refresh / Reconnect Button
        reconnect_btn = Gtk.Button(label="🔄 إعادة الاتصال")
        reconnect_btn.connect("clicked", lambda w: self.start_stream())
        hb.pack_start(reconnect_btn)

        # Open Folders Buttons
        snap_folder_btn = Gtk.Button(label="📁 الصور")
        snap_folder_btn.set_tooltip_text("فتح مجلد لقطات الشاشة")
        snap_folder_btn.connect("clicked", lambda w: subprocess.Popen(["xdg-open", self.pictures_dir]))
        hb.pack_end(snap_folder_btn)

        rec_folder_btn = Gtk.Button(label="📁 الفيديوهات")
        rec_folder_btn.set_tooltip_text("فتح مجلد التسجيلات")
        rec_folder_btn.connect("clicked", lambda w: subprocess.Popen(["xdg-open", self.videos_dir]))
        hb.pack_end(rec_folder_btn)

        # Fullscreen Toggle Button
        self.fs_btn = Gtk.Button(label="⛶ ملء الشاشة")
        self.fs_btn.connect("clicked", self.toggle_fullscreen)
        hb.pack_end(self.fs_btn)

    def _build_body(self):
        main_hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        main_hbox.set_margin_start(12)
        main_hbox.set_margin_end(12)
        main_hbox.set_margin_top(12)
        main_hbox.set_margin_bottom(12)
        self.add(main_hbox)

        # Video Area (Left/Center)
        video_overlay_box = Gtk.Overlay()
        video_overlay_box.set_hexpand(True)
        video_overlay_box.set_vexpand(True)

        # ScrolledWindow with hidden scrollbars for smooth crash-free digital zoom
        self.scrolled_win = Gtk.ScrolledWindow()
        self.scrolled_win.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER)
        self.scrolled_win.set_shadow_type(Gtk.ShadowType.NONE)

        # EventBox wrapping video widget to catch mouse wheel scroll, clicks, and dragging
        self.video_event_box = Gtk.EventBox()
        self.video_event_box.add_events(
            Gdk.EventMask.SCROLL_MASK | 
            Gdk.EventMask.SMOOTH_SCROLL_MASK |
            Gdk.EventMask.BUTTON_PRESS_MASK |
            Gdk.EventMask.BUTTON_RELEASE_MASK |
            Gdk.EventMask.POINTER_MOTION_MASK
        )
        self.video_event_box.connect("scroll-event", self.on_scroll_event)
        self.video_event_box.connect("button-press-event", self.on_button_press)
        self.video_event_box.connect("button-release-event", self.on_button_release)
        self.video_event_box.connect("motion-notify-event", self.on_motion_notify)
        self.video_event_box.add(self.video_widget)

        self.scrolled_win.add(self.video_event_box)

        # Video Frame
        self.video_frame = Gtk.AspectFrame(xalign=0.5, yalign=0.5, ratio=16/9, obey_child=False)
        self.video_frame.get_style_context().add_class("video-container")
        self.video_frame.add(self.scrolled_win)
        video_overlay_box.add(self.video_frame)

        # Floating recording bar (Top-Left)
        self.rec_indicator_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.rec_indicator_box.get_style_context().add_class("recording-bar")
        self.rec_indicator_box.set_halign(Gtk.Align.START)
        self.rec_indicator_box.set_valign(Gtk.Align.START)
        self.rec_indicator_box.set_margin_start(16)
        self.rec_indicator_box.set_margin_top(16)
        self.rec_label = Gtk.Label(label="🔴 REC 00:00")
        self.rec_indicator_box.add(self.rec_label)
        self.rec_indicator_box.set_no_show_all(True)
        self.rec_indicator_box.hide()
        video_overlay_box.add_overlay(self.rec_indicator_box)

        # Floating Zoom Badge (Top-Right)
        self.floating_zoom_badge = Gtk.Label(label="🔍 1.0x")
        self.floating_zoom_badge.get_style_context().add_class("zoom-badge")
        self.floating_zoom_badge.set_halign(Gtk.Align.END)
        self.floating_zoom_badge.set_valign(Gtk.Align.START)
        self.floating_zoom_badge.set_margin_end(16)
        self.floating_zoom_badge.set_margin_top(16)
        self.floating_zoom_badge.set_no_show_all(True)
        self.floating_zoom_badge.hide()
        video_overlay_box.add_overlay(self.floating_zoom_badge)

        # Toast notification (Bottom-Center)
        self.toast_label = Gtk.Label(label="")
        self.toast_label.get_style_context().add_class("toast-msg")
        self.toast_label.set_halign(Gtk.Align.CENTER)
        self.toast_label.set_valign(Gtk.Align.END)
        self.toast_label.set_margin_bottom(20)
        self.toast_label.set_no_show_all(True)
        self.toast_label.hide()
        video_overlay_box.add_overlay(self.toast_label)

        main_hbox.pack_start(video_overlay_box, True, True, 0)

        # Control Panel (Right)
        control_panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        control_panel.set_size_request(240, -1)
        main_hbox.pack_end(control_panel, False, False, 0)

        # 1. PTZ & Zoom Box
        ptz_panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        ptz_panel.get_style_context().add_class("panel-box")
        
        lbl_ptz = Gtk.Label(label="🎮 تحكم بالحركة (PTZ)")
        lbl_ptz.get_style_context().add_class("panel-title")
        ptz_panel.add(lbl_ptz)

        # Grid for D-Pad
        grid = Gtk.Grid()
        grid.set_row_spacing(6)
        grid.set_column_spacing(6)
        grid.set_halign(Gtk.Align.CENTER)

        # Left/Right correctly mapped:
        # Left button sends +1.0, Right button sends -1.0
        btn_up = self._create_ptz_btn("▲", 0.0, 1.0, "تحريك للأعلى (سهم للأعلى)")
        btn_down = self._create_ptz_btn("▼", 0.0, -1.0, "تحريك للأسفل (سهم للأسفل)")
        btn_left = self._create_ptz_btn("◄", 1.0, 0.0, "تحريك لليسار (سهم لليسار)")
        btn_right = self._create_ptz_btn("►", -1.0, 0.0, "تحريك لليمين (سهم لليمين)")
        
        btn_stop = Gtk.Button(label="⏹")
        btn_stop.get_style_context().add_class("ptz-center-btn")
        btn_stop.set_tooltip_text("إيقاف الحركة (مسافة)")
        btn_stop.connect("clicked", lambda w: self._send_ptz_stop())

        grid.attach(btn_up, 1, 0, 1, 1)
        grid.attach(btn_left, 0, 1, 1, 1)
        grid.attach(btn_stop, 1, 1, 1, 1)
        grid.attach(btn_right, 2, 1, 1, 1)
        grid.attach(btn_down, 1, 2, 1, 1)
        ptz_panel.add(grid)

        # Zoom Controls with Cursor Follow & Mouse Scroll
        zoom_panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        zoom_panel.set_margin_top(6)

        zoom_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        lbl_zoom = Gtk.Label(label="🔍 التكبير (باتباع المؤشر):")
        lbl_zoom.set_halign(Gtk.Align.START)
        self.zoom_val_lbl = Gtk.Label(label="1.0x")
        self.zoom_val_lbl.get_style_context().add_class("zoom-val-badge")
        zoom_header.pack_start(lbl_zoom, True, True, 0)
        zoom_header.pack_end(self.zoom_val_lbl, False, False, 0)
        zoom_panel.add(zoom_header)

        zoom_btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_zoom_in = Gtk.Button(label="🔍+ تكبير")
        btn_zoom_in.get_style_context().add_class("zoom-btn")
        btn_zoom_in.set_tooltip_text("تكبير باتجاه المؤشر أو حرّك عجلة الماوس لأعلى (+)")
        btn_zoom_in.connect("clicked", lambda w: self.zoom_in())

        btn_zoom_out = Gtk.Button(label="🔍- تصغير")
        btn_zoom_out.get_style_context().add_class("zoom-btn")
        btn_zoom_out.set_tooltip_text("تصغير أو حرّك عجلة الماوس لأسفل (-)")
        btn_zoom_out.connect("clicked", lambda w: self.zoom_out())

        btn_zoom_reset = Gtk.Button(label="1x")
        btn_zoom_reset.get_style_context().add_class("zoom-btn")
        btn_zoom_reset.set_tooltip_text("إعادة التكبير للوضع الطبيعي (0)")
        btn_zoom_reset.connect("clicked", lambda w: self.reset_zoom())

        zoom_btn_box.pack_start(btn_zoom_in, True, True, 0)
        zoom_btn_box.pack_start(btn_zoom_out, True, True, 0)
        zoom_btn_box.pack_start(btn_zoom_reset, False, False, 0)
        zoom_panel.add(zoom_btn_box)

        ptz_panel.add(zoom_panel)

        # Speed slider
        speed_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        speed_box.set_margin_top(4)
        lbl_speed = Gtk.Label(label="سرعة التحريك:")
        lbl_speed.set_halign(Gtk.Align.START)
        speed_box.add(lbl_speed)
        
        self.speed_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.1, 1.0, 0.05)
        self.speed_scale.set_value(0.35)
        self.speed_scale.connect("value-changed", self.on_speed_changed)
        speed_box.add(self.speed_scale)
        ptz_panel.add(speed_box)

        control_panel.add(ptz_panel)

        # 2. Quality Selection Box
        stream_panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        stream_panel.get_style_context().add_class("panel-box")
        
        lbl_quality = Gtk.Label(label="📺 جودة البث المباشر")
        lbl_quality.get_style_context().add_class("panel-title")
        stream_panel.add(lbl_quality)

        self.rb_hd = Gtk.RadioButton.new_with_label(None, "عالية الدقة 1080p (HD)")
        self.rb_hd.connect("toggled", self.on_quality_toggled, True)
        stream_panel.add(self.rb_hd)

        self.rb_sd = Gtk.RadioButton.new_with_label_from_widget(self.rb_hd, "سريعة وسلسة 360p (SD)")
        self.rb_sd.connect("toggled", self.on_quality_toggled, False)
        stream_panel.add(self.rb_sd)

        control_panel.add(stream_panel)

        # 3. Actions Box (Snapshot / Record / Audio)
        act_panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        act_panel.get_style_context().add_class("panel-box")
        
        lbl_act = Gtk.Label(label="⚡ أدوات التسجيل والوسائط")
        lbl_act.get_style_context().add_class("panel-title")
        act_panel.add(lbl_act)

        # Snapshot Button
        self.snap_btn = Gtk.Button(label="📷 التقاط صورة (S)")
        self.snap_btn.get_style_context().add_class("action-btn")
        self.snap_btn.get_style_context().add_class("btn-snapshot")
        self.snap_btn.connect("clicked", self.on_take_snapshot)
        act_panel.add(self.snap_btn)

        # Record Button
        self.rec_btn = Gtk.Button(label="⏺ بدء التسجيل (R)")
        self.rec_btn.get_style_context().add_class("action-btn")
        self.rec_btn.get_style_context().add_class("btn-record")
        self.rec_btn.connect("clicked", self.on_toggle_recording)
        act_panel.add(self.rec_btn)

        # Mute / Audio Toggle Button
        self.mute_btn = Gtk.Button(label="🔊 كتم الصوت")
        self.mute_btn.connect("clicked", self.toggle_audio_mute)
        act_panel.add(self.mute_btn)

        control_panel.add(act_panel)

    def _create_ptz_btn(self, label, pan_mult, tilt_mult, tooltip):
        btn = Gtk.Button(label=label)
        btn.get_style_context().add_class("ptz-btn")
        btn.set_tooltip_text(tooltip)
        
        # Press and hold support
        btn.connect("button-press-event", lambda w, e: self._send_ptz_move(pan_mult, tilt_mult))
        btn.connect("button-release-event", lambda w, e: self._send_ptz_stop())
        return btn

    def _send_ptz_move(self, pan_mult, tilt_mult):
        pan = pan_mult * self.pan_speed
        tilt = tilt_mult * self.tilt_speed
        threading.Thread(target=self.client.move, args=(pan, tilt), daemon=True).start()
        return False

    def _send_ptz_stop(self):
        threading.Thread(target=self.client.stop, daemon=True).start()
        return False

    # Smooth, crash-free Digital Zoom with Cursor Tracking
    def set_zoom(self, level, cursor_x=None, cursor_y=None, notify=True):
        new_zoom = max(1.0, min(6.0, round(level, 2)))
        old_zoom = self.zoom_level
        self.zoom_level = new_zoom

        alloc = self.scrolled_win.get_allocation()
        view_w = alloc.width if alloc.width > 50 else 800
        view_h = alloc.height if alloc.height > 50 else 450

        hadj = self.scrolled_win.get_hadjustment()
        vadj = self.scrolled_win.get_vadjustment()

        if new_zoom <= 1.01:
            self.video_widget.set_size_request(-1, -1)
            hadj.set_value(0)
            vadj.set_value(0)
        else:
            new_w = int(view_w * new_zoom)
            new_h = int(view_h * new_zoom)
            self.video_widget.set_size_request(new_w, new_h)

            cur_x = cursor_x if cursor_x is not None else (view_w / 2)
            cur_y = cursor_y if cursor_y is not None else (view_h / 2)

            old_w = view_w * old_zoom
            old_h = view_h * old_zoom

            cx = hadj.get_value() + cur_x
            cy = vadj.get_value() + cur_y

            rel_x = (cx / old_w) if old_w > 0 else 0.5
            rel_y = (cy / old_h) if old_h > 0 else 0.5

            target_hadj = max(0, min(new_w - view_w, (rel_x * new_w) - cur_x))
            target_vadj = max(0, min(new_h - view_h, (rel_y * new_h) - cur_y))

            def _apply_scroll():
                hadj.set_upper(new_w)
                vadj.set_upper(new_h)
                hadj.set_value(target_hadj)
                vadj.set_value(target_vadj)
                return False

            GLib.idle_add(_apply_scroll)

        # Update UI labels
        zoom_str = f"{self.zoom_level:.1f}x"
        self.zoom_val_lbl.set_text(zoom_str)
        self.floating_zoom_badge.set_text(f"🔍 {zoom_str}")

        if self.zoom_level > 1.01:
            self.floating_zoom_badge.show()
        else:
            self.floating_zoom_badge.hide()

        if notify:
            msg = f"🔍 تكبير الفيديو: {zoom_str}" if self.zoom_level > 1.01 else "🔍 تكبير الفيديو: 1.0x (الوضع الطبيعي)"
            self.show_toast(msg)

    def zoom_in(self, step=0.25, cursor_x=None, cursor_y=None):
        self.set_zoom(self.zoom_level + step, cursor_x, cursor_y)

    def zoom_out(self, step=0.25, cursor_x=None, cursor_y=None):
        self.set_zoom(self.zoom_level - step, cursor_x, cursor_y)

    def reset_zoom(self):
        self.set_zoom(1.0)

    def on_scroll_event(self, widget, event):
        # Zoom follows mouse cursor position on the video frame
        cx, cy = event.x, event.y
        if event.direction == Gdk.ScrollDirection.UP:
            self.zoom_in(0.25, cx, cy)
            return True
        elif event.direction == Gdk.ScrollDirection.DOWN:
            self.zoom_out(0.25, cx, cy)
            return True
        elif event.direction == Gdk.ScrollDirection.SMOOTH:
            success, dx, dy = event.get_scroll_deltas()
            if success:
                if dy < 0:
                    self.zoom_in(0.25, cx, cy)
                    return True
                elif dy > 0:
                    self.zoom_out(0.25, cx, cy)
                    return True
        return False

    def on_button_press(self, widget, event):
        if event.type == Gdk.EventType._2BUTTON_PRESS:
            # Double click: reset zoom if zoomed in, or toggle fullscreen
            if self.zoom_level > 1.01:
                self.reset_zoom()
            else:
                self.toggle_fullscreen()
            return True
        elif event.button == 1 and self.zoom_level > 1.01:
            # Start dragging the zoomed video to pan view
            self._is_dragging = True
            self._drag_start_x = event.x_root
            self._drag_start_y = event.y_root
            hadj = self.scrolled_win.get_hadjustment()
            vadj = self.scrolled_win.get_vadjustment()
            self._drag_start_hadj = hadj.get_value()
            self._drag_start_vadj = vadj.get_value()
            return True
        return False

    def on_button_release(self, widget, event):
        if event.button == 1 and self._is_dragging:
            self._is_dragging = False
            return True
        return False

    def on_motion_notify(self, widget, event):
        if self._is_dragging and self.zoom_level > 1.01:
            dx = event.x_root - self._drag_start_x
            dy = event.y_root - self._drag_start_y
            hadj = self.scrolled_win.get_hadjustment()
            vadj = self.scrolled_win.get_vadjustment()
            new_h = self._drag_start_hadj - dx
            new_v = self._drag_start_vadj - dy
            hadj.set_value(max(0, min(hadj.get_upper() - hadj.get_page_size(), new_h)))
            vadj.set_value(max(0, min(vadj.get_upper() - vadj.get_page_size(), new_v)))
            return True
        return False

    def on_speed_changed(self, scale):
        val = scale.get_value()
        self.pan_speed = val
        self.tilt_speed = val

    def on_quality_toggled(self, button, is_hd):
        if button.get_active():
            if self.is_hd != is_hd:
                self.is_hd = is_hd
                self.start_stream()

    def start_stream(self):
        if self.pipeline:
            self.pipeline.set_state(Gst.State.NULL)
            self.pipeline = None

        uri = self.client.main_rtsp if self.is_hd else self.client.sub_rtsp
        
        self.pipeline = Gst.ElementFactory.make("playbin", "player")
        self.pipeline.set_property("video-sink", self.video_sink)
        self.pipeline.set_property("uri", uri)
        
        # Configure RTSP source on setup
        def on_source_setup(pb, src):
            if hasattr(src.props, 'protocols'):
                src.set_property('protocols', 0x00000004) # TCP
            if hasattr(src.props, 'latency'):
                src.set_property('latency', 200)
            if hasattr(src.props, 'drop_on_latency'):
                src.set_property('drop_on_latency', True)

        self.pipeline.connect("source-setup", on_source_setup)
        self.pipeline.set_state(Gst.State.PLAYING)
        self.show_toast(f"جاري البث: {'HD (1080p)' if self.is_hd else 'SD (360p)'}")

    def toggle_audio_mute(self, button):
        self.is_muted = not self.is_muted
        if self.pipeline:
            self.pipeline.set_property("mute", self.is_muted)
        self.mute_btn.set_label("🔈 تشغيل الصوت" if self.is_muted else "🔊 كتم الصوت")

    def toggle_fullscreen(self, button=None):
        if not self.is_fullscreen:
            self.fullscreen()
            self.is_fullscreen = True
            self.fs_btn.set_label("🗗 تصغير النافذة")
        else:
            self.unfullscreen()
            self.is_fullscreen = False
            self.fs_btn.set_label("⛶ ملء الشاشة")

    def on_take_snapshot(self, button=None):
        self.snap_btn.set_sensitive(False)
        self.show_toast("📷 جاري التقاط الصورة...")

        def _worker():
            filepath = self.client.take_snapshot(self.pictures_dir)
            GLib.idle_add(self._on_snapshot_done, filepath)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_snapshot_done(self, filepath):
        self.snap_btn.set_sensitive(True)
        if filepath:
            fname = os.path.basename(filepath)
            self.show_toast(f"✓ تم حفظ الصورة: {fname}")
        else:
            self.show_toast("⚠ تعذر التقاط الصورة، تحقق من الاتصال")

    def on_toggle_recording(self, button=None):
        if not self.client.is_recording():
            self.rec_btn.set_sensitive(False)
            self.show_toast("⏳ جاري بدء التسجيل...")

            def _start_worker():
                success, res = self.client.start_recording(self.videos_dir)
                GLib.idle_add(self._on_record_started, success, res)

            threading.Thread(target=_start_worker, daemon=True).start()
        else:
            self.rec_btn.set_sensitive(False)
            self.show_toast("⏳ جاري إنهاء وحفظ ملف الفيديو...")

            def _stop_worker():
                success, res = self.client.stop_recording()
                GLib.idle_add(self._on_record_stopped, success, res)

            threading.Thread(target=_stop_worker, daemon=True).start()

    def _on_record_started(self, success, res):
        self.rec_btn.set_sensitive(True)
        if success:
            self.rec_btn.set_label("⏹ إيقاف التسجيل")
            self.rec_btn.get_style_context().remove_class("btn-record")
            self.rec_btn.get_style_context().add_class("btn-recording-active")
            self.rec_indicator_box.show_all()
            self.show_toast("🔴 بدأ تسجيل الفيديو...")
        else:
            self.show_toast(f"⚠ فشل بدء التسجيل: {res}")

    def _on_record_stopped(self, success, res):
        self.rec_btn.set_sensitive(True)
        self.rec_btn.set_label("⏺ بدء التسجيل (R)")
        self.rec_btn.get_style_context().remove_class("btn-recording-active")
        self.rec_btn.get_style_context().add_class("btn-record")
        self.rec_indicator_box.hide()
        
        if success:
            fname = os.path.basename(res)
            self.show_toast(f"✓ تم حفظ الفيديو: {fname}")
        else:
            self.show_toast(f"⚠ تعذر إنهاء التسجيل: {res}")

    def show_toast(self, message):
        self.toast_label.set_text(message)
        self.toast_label.show()
        # Auto-hide after 3.5s
        GLib.timeout_add(3500, lambda: self.toast_label.hide())

    def _periodic_timer(self):
        self._timer_counter += 1

        # Update record duration
        if self.client.is_recording():
            sec = self.client.get_recording_duration()
            m, s = divmod(sec, 60)
            self.rec_label.set_text(f"🔴 REC {m:02d}:{s:02d}")

        # Check online status every 5 seconds without stacking threads
        if self._timer_counter % 5 == 0 and not self._checking_status:
            self._checking_status = True
            def check_status():
                try:
                    online = self.client.is_online()
                    GLib.idle_add(self._update_status_ui, online)
                finally:
                    self._checking_status = False

            threading.Thread(target=check_status, daemon=True).start()

        return True

    def _update_status_ui(self, online):
        if online:
            self.status_badge.set_label("● متصلة")
            self.status_badge.get_style_context().remove_class("badge-disconnected")
            self.status_badge.get_style_context().add_class("badge-connected")
        else:
            self.status_badge.set_label("✕ غير متصلة")
            self.status_badge.get_style_context().remove_class("badge-connected")
            self.status_badge.get_style_context().add_class("badge-disconnected")
        return False

    def on_key_press(self, widget, event):
        val = event.keyval
        if val == Gdk.KEY_Up:
            self._send_ptz_move(0.0, 1.0)
            return True
        elif val == Gdk.KEY_Down:
            self._send_ptz_move(0.0, -1.0)
            return True
        elif val == Gdk.KEY_Left:
            self._send_ptz_move(1.0, 0.0) # Inverted: Left sends +1.0
            return True
        elif val == Gdk.KEY_Right:
            self._send_ptz_move(-1.0, 0.0) # Inverted: Right sends -1.0
            return True
        elif val in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add):
            self.zoom_in(0.25)
            return True
        elif val in (Gdk.KEY_minus, Gdk.KEY_underscore, Gdk.KEY_KP_Subtract):
            self.zoom_out(0.25)
            return True
        elif val in (Gdk.KEY_0, Gdk.KEY_KP_0):
            self.reset_zoom()
            return True
        elif val == Gdk.KEY_space:
            self._send_ptz_stop()
            return True
        elif val in (Gdk.KEY_s, Gdk.KEY_S):
            self.on_take_snapshot()
            return True
        elif val in (Gdk.KEY_r, Gdk.KEY_R):
            self.on_toggle_recording()
            return True
        elif val == Gdk.KEY_F11:
            self.toggle_fullscreen()
            return True
        elif val == Gdk.KEY_Escape and self.is_fullscreen:
            self.toggle_fullscreen()
            return True
        return False

    def on_key_release(self, widget, event):
        val = event.keyval
        if val in (Gdk.KEY_Up, Gdk.KEY_Down, Gdk.KEY_Left, Gdk.KEY_Right):
            self._send_ptz_stop()
            return True
        return False

    def on_quit(self, *args):
        if self.client.is_recording():
            self.client.stop_recording()
        if self.pipeline:
            self.pipeline.set_state(Gst.State.NULL)
        Gtk.main_quit()


if __name__ == "__main__":
    ip = "192.168.0.174"
    if len(sys.argv) > 1:
        ip = sys.argv[1]
    
    app = SmartCameraWindow(camera_ip=ip)
    app.show_all()
    Gtk.main()
