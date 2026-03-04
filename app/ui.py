from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import mss
import numpy as np
from PIL import Image, ImageTk

from .color_tools import ColorLabel, similarity_mask
from .script_engine import Action, Branch, RuntimeEngine, Script, ScriptStore


class MacroStudioApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Pixel Macro Studio")
        self.geometry("1280x760")

        self.screenshot_dir = Path("screenshots")
        self.screenshot_dir.mkdir(exist_ok=True)
        self.store = ScriptStore(Path("scripts/macro_scripts.json"))

        self.current_image: Image.Image | None = None
        self.current_np: np.ndarray | None = None
        self.tk_img = None
        self.labels: list[ColorLabel] = []
        self.last_pixel = (0, 0, (0, 0, 0))

        self.scripts: list[Script] = self.store.load() or [Script(name="default")]
        self.script_map = {s.name: s for s in self.scripts}

        self.engine = RuntimeEngine(self.send_hotkey)
        self.engine.set_script(self.scripts[0], replace=True)
        self.state_vars = {"hp_low": False, "buff_ready": True}

        self._build_ui()
        self.after(500, self._engine_loop)

    def _build_ui(self):
        root = ttk.Panedwindow(self, orient=tk.HORIZONTAL)
        root.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(root, width=900)
        right = ttk.Frame(root, width=360)
        root.add(left, weight=4)
        root.add(right, weight=2)

        toolbar = ttk.Frame(left)
        toolbar.pack(fill=tk.X)
        ttk.Button(toolbar, text="스크린샷 캡처", command=self.capture_screen).pack(side=tk.LEFT, padx=4, pady=4)
        ttk.Button(toolbar, text="이미지 불러오기", command=self.load_image).pack(side=tk.LEFT, padx=4)
        ttk.Button(toolbar, text="유사 영역 마스크", command=self.highlight_similarity).pack(side=tk.LEFT, padx=4)

        self.canvas = tk.Canvas(left, bg="#111")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Button-1>", self.pick_pixel)
        self.canvas.bind("<Motion>", self.on_hover)

        info = ttk.LabelFrame(right, text="픽셀 정보")
        info.pack(fill=tk.X, padx=6, pady=6)
        self.pixel_var = tk.StringVar(value="x=0, y=0, rgb=(0,0,0)")
        ttk.Label(info, textvariable=self.pixel_var).pack(anchor="w", padx=6, pady=4)
        self.tol_var = tk.DoubleVar(value=5.0)
        ttk.Label(info, text="오차 허용(%)").pack(anchor="w", padx=6)
        ttk.Scale(info, from_=0, to=100, variable=self.tol_var, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=6)

        self.zoom_canvas = tk.Canvas(info, width=120, height=120, bg="#222")
        self.zoom_canvas.pack(padx=6, pady=6)

        label_frame = ttk.LabelFrame(right, text="라벨")
        label_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.label_list = tk.Listbox(label_frame, height=10)
        self.label_list.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        ttk.Button(label_frame, text="선택 라벨 삭제", command=self.remove_label).pack(fill=tk.X, padx=6, pady=4)

        script_frame = ttk.LabelFrame(right, text="스크립트")
        script_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        ttk.Button(script_frame, text="액션 추가", command=self.add_action).pack(fill=tk.X, padx=6, pady=2)
        ttk.Button(script_frame, text="분기 추가", command=self.add_branch).pack(fill=tk.X, padx=6, pady=2)
        ttk.Button(script_frame, text="스크립트 저장", command=self.save_scripts).pack(fill=tk.X, padx=6, pady=2)
        ttk.Button(script_frame, text="스크립트 불러오기", command=self.load_scripts).pack(fill=tk.X, padx=6, pady=2)

    def capture_screen(self):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.screenshot_dir / f"shot_{ts}.png"
        with mss.mss() as sct:
            mon = sct.monitors[1]
            shot = sct.grab(mon)
            img = Image.frombytes("RGB", shot.size, shot.rgb)
            img.save(path)
        self.open_image(path)

    def load_image(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image", "*.png;*.jpg;*.jpeg")])
        if file_path:
            self.open_image(Path(file_path))

    def open_image(self, path: Path):
        self.current_image = Image.open(path).convert("RGB")
        self.current_np = np.array(self.current_image)
        self.render_image(self.current_image)

    def render_image(self, img: Image.Image):
        self.tk_img = ImageTk.PhotoImage(img)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.tk_img, anchor=tk.NW)
        self.canvas.config(scrollregion=self.canvas.bbox("all"))

    def pick_pixel(self, event):
        if self.current_np is None:
            return
        x, y = event.x, event.y
        h, w, _ = self.current_np.shape
        if x >= w or y >= h:
            return
        rgb = tuple(int(v) for v in self.current_np[y, x])
        self.last_pixel = (x, y, rgb)
        self.pixel_var.set(f"x={x}, y={y}, rgb={rgb}")
        name = f"L{len(self.labels)+1}"
        label = ColorLabel(name=name, x=x, y=y, rgb=rgb, tolerance_percent=self.tol_var.get())
        self.labels.append(label)
        self.label_list.insert(tk.END, f"{name}: ({x},{y}) {rgb} tol={label.tolerance_percent:.1f}%")
        self.draw_zoom(x, y)

    def on_hover(self, event):
        if self.current_np is None:
            return
        x, y = event.x, event.y
        h, w, _ = self.current_np.shape
        if 0 <= x < w and 0 <= y < h:
            rgb = tuple(int(v) for v in self.current_np[y, x])
            self.pixel_var.set(f"x={x}, y={y}, rgb={rgb}")
            self.draw_zoom(x, y)

    def draw_zoom(self, x: int, y: int):
        if self.current_image is None:
            return
        crop = self.current_image.crop((max(0, x - 8), max(0, y - 8), x + 8, y + 8)).resize((120, 120), Image.NEAREST)
        tk_zoom = ImageTk.PhotoImage(crop)
        self.zoom_canvas.image = tk_zoom
        self.zoom_canvas.delete("all")
        self.zoom_canvas.create_image(0, 0, image=tk_zoom, anchor=tk.NW)
        self.zoom_canvas.create_rectangle(56, 56, 64, 64, outline="red", width=2)

    def highlight_similarity(self):
        if self.current_np is None or not self.labels:
            return
        label = self.labels[-1]
        mask = similarity_mask(self.current_np, label.rgb, label.tolerance_percent)
        overlay = self.current_np.copy()
        overlay[mask] = np.array([255, 0, 255], dtype=np.uint8)
        self.render_image(Image.fromarray(overlay))

    def remove_label(self):
        sel = self.label_list.curselection()
        if not sel:
            return
        idx = sel[0]
        self.label_list.delete(idx)
        self.labels.pop(idx)

    def add_action(self):
        script = self.engine.current_script
        if script is None:
            return
        action = Action(name=f"action_{len(script.actions)+1}", hotkey="F1", interval_sec=5.0)
        script.actions.append(action)
        messagebox.showinfo("액션", f"{action.name} 추가됨 (F1 / 5초)")

    def add_branch(self):
        script = self.engine.current_script
        if script is None:
            return
        branch = Branch(variable="buff_ready", op="==", value=True, target_script=script.name, policy="pause")
        script.branches.append(branch)
        messagebox.showinfo("분기", "샘플 분기 추가됨")

    def save_scripts(self):
        self.store.save(self.scripts)
        messagebox.showinfo("저장", "스크립트 저장 완료")

    def load_scripts(self):
        self.scripts = self.store.load() or [Script(name="default")]
        self.script_map = {s.name: s for s in self.scripts}
        self.engine.set_script(self.scripts[0], replace=True)
        messagebox.showinfo("불러오기", "스크립트 불러오기 완료")

    def send_hotkey(self, hotkey: str):
        print(f"[HOTKEY] {hotkey}")

    def _engine_loop(self):
        self.engine.tick(self.state_vars, self.script_map)
        self.after(500, self._engine_loop)
