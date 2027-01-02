import json
import os
import queue
import re
import sys
import threading
from datetime import datetime

try:
    import webview
except ImportError:
    raise SystemExit(
        "pywebview가 설치되어 있지 않습니다.\n터미널에서 아래 명령어를 실행한 뒤 다시 켜 주세요:\n  pip install pywebview pynput"
    )

try:
    from pynput import keyboard, mouse
except ImportError:
    raise SystemExit(
        "pynput이 설치되어 있지 않습니다.\n터미널에서 아래 명령어를 실행한 뒤 다시 켜 주세요:\n  pip install pywebview pynput"
    )

try:
    import tkinter as tk
except ImportError:
    tk = None

# ============================================================
# 사이클 콤보 어시스트 v1.0 (Web UI Edition)
# 기존 v0.5 / v0.6의 세이브/*.json 파일과 100% 호환됩니다.
# 설치: pip install pywebview pynput
# ============================================================

DEFAULT_COMBO = [
    {"key": "e", "count": 1, "name": "E"},
    {"key": "q", "count": 1, "name": "Q"},
    {"key": "mouse", "count": 4, "name": "평타"},
    {"key": "r", "count": 1, "name": "R"},
]

BASE_DIR = (
    os.path.dirname(sys.executable)
    if getattr(sys, "frozen", False)
    else os.path.dirname(os.path.abspath(__file__))
)
SAVE_DIR = os.path.join(BASE_DIR, "세이브")
os.makedirs(SAVE_DIR, exist_ok=True)
PROFILE_FILE = os.path.join(SAVE_DIR, "combo_profiles.json")
SETTINGS_FILE = os.path.join(SAVE_DIR, "app_settings.json")
STATS_FILE = os.path.join(SAVE_DIR, "combo_stats.json")
ICON_FILE = os.path.join(SAVE_DIR, "app_icon.ico")
APP_VERSION = "1.3.1"
UPDATE_VERSION_URL = "https://raw.githubusercontent.com/npensoma/Cycle-Combo-Assist/main/version.json"
UPDATE_SCRIPT_URL = "https://raw.githubusercontent.com/npensoma/Cycle-Combo-Assist/main/main.py"


def _parse_ver(v):
    nums = re.findall(r"\d+", str(v or "0"))
    return tuple(int(x) for x in (nums + ["0", "0", "0"])[:3])
ICON_B64 = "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"


def ensure_app_icon():
    """내장 아이콘을 세이브/app_icon.ico로 자동 생성하고 경로를 반환합니다."""
    try:
        if not os.path.exists(ICON_FILE):
            import base64
            with open(ICON_FILE, "wb") as f:
                f.write(base64.b64decode(ICON_B64))
        return ICON_FILE
    except Exception:
        return None

DEFAULT_SETTINGS = {
    "accent": "#F4F5F7",
    "opacity": 0.92,
    "overlay_scale": 1,
    "hotkey_overlay": "f8",
    "hotkey_reset": "f9",
    "favorites": [],
    "total_cycles": 0,
    "overlay_x": 100,
    "overlay_y": 100,
    "overlay_show_cycle": True,
    "overlay_show_sequence": True,
    "overlay_show_progress": True,
    "overlay_style": "dock",  # "dock" | "ribbon" | "ring"
    "ui_skin": "default",  # "default" | "scifi" | "light" | "pixel" | "wood"
    "last_game": "",
    "last_combo": "",
    "ui_accent": "#FF7A9E",
    "ui_bg": "#120B0E",
    "ui_card": "#1F1419",
    "theme_version": 3,
}


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default.copy() if isinstance(default, dict) else default


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def combo_to_text(items):
    out = []
    for it in items:
        k = it["key"]
        if k == "mouse":
            out.append("평타" if it["count"] == 1 else f"평타x{it['count']}")
        elif k == "hold":
            out.append("평꾹")
        elif k.startswith("hold:"):
            out.append(f"{k.split(':', 1)[1].upper()} 꾹")
        else:
            out.append(it["name"])
    return ", ".join(out)


PAD_TOKENS = {
    "lb": "LB", "rb": "RB", "lt": "LT", "rt": "RT",
    "ls": "LS", "rs": "RS", "view": "VIEW", "menu": "MENU",
    "l1": "L1", "r1": "R1", "l2": "L2", "r2": "R2",
    "l3": "L3", "r3": "R3", "share": "SHARE", "opt": "OPT",
    "up": "UP", "down": "DOWN", "left": "LEFT", "right": "RIGHT",
    "cross": "✕", "circle": "○", "square": "□", "triangle": "△",
    "✕": "✕", "○": "○", "□": "□", "△": "△",
}
PS_SYM_TO_KEY = {"✕": "cross", "○": "circle", "□": "square", "△": "triangle"}


def parse_combo(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("콤보 내용이 비어 있습니다.")
    result = []
    for part in value.split(","):
        part = part.strip()
        m = re.fullmatch(r"(?:평타|좌클릭|좌)(?:x(\d+))?", part, re.I)
        hp = re.fullmatch(r"([a-zA-Z0-9]+|[✕○□△])(?:\s*(?:꾹|홀드))+", part, re.I)
        low = part.lower()
        if m:
            n = int(m.group(1) or 1)
            if not 1 <= n <= 100:
                raise ValueError("평타 횟수는 1~100회로 설정해주세요.")
            result.append({"key": "mouse", "count": n, "name": "평타"})
        elif part == "평꾹":
            result.append({"key": "hold", "count": 1, "name": "평꾹"})
        elif hp:
            tok = hp.group(1).lower()
            if tok in PAD_TOKENS:
                key_id = PS_SYM_TO_KEY.get(tok, tok)
                result.append({"key": f"hold:{key_id}", "count": 1, "name": f"{PAD_TOKENS[tok]} 꾹"})
            elif len(tok) == 1 and tok.isalnum():
                result.append({"key": f"hold:{tok}", "count": 1, "name": f"{tok.upper()} 꾹"})
            else:
                raise ValueError(f"'{part}' 항목을 이해할 수 없습니다.")
        elif low in PAD_TOKENS:
            key_id = PS_SYM_TO_KEY.get(low, low)
            result.append({"key": key_id, "count": 1, "name": PAD_TOKENS[low]})
        elif re.fullmatch(r"[a-zA-Z0-9]", part):
            result.append({"key": low, "count": 1, "name": part.upper()})
        else:
            raise ValueError(f"'{part}' 항목을 이해할 수 없습니다.")
    return result


def profile_key(game, name):
    return f"{game} / {name}"


class ComboEngine:
    def __init__(self):
        self.lock = threading.RLock()
        self.combo = [x.copy() for x in DEFAULT_COMBO]
        self.step = 0
        self.click_count = 0
        self.cycle_number = 1
        self.paused = False
        self.closing = False
        self.mouse_press_target = None
        self.key_hold_target = None
        self.current_profile = None  # tuple (game, name) or None
        self.overlay_wanted = False
        self.overlay_running = False
        self.gamepad_name = ""
        self.input_queue = queue.Queue()

        self.settings = DEFAULT_SETTINGS.copy()
        self.stats = {"by_combo": {}, "by_game": {}, "recent": []}
        self.load_persistent()

        # 마지막 콤보 자동 복원
        lg = self.settings.get("last_game", "")
        ln = self.settings.get("last_combo", "")
        if lg and ln:
            profs = self.load_profiles()
            if ln in profs.get(lg, {}):
                try:
                    self.apply_combo(parse_combo(profs[lg][ln]), (lg, ln), record_recent=False)
                except Exception:
                    pass

    def load_persistent(self):
        raw_s = load_json(SETTINGS_FILE, {})
        if isinstance(raw_s, dict):
            self.settings.update(raw_s)
        if int(self.settings.get("theme_version", 0)) < 3:
            self.settings["ui_accent"] = "#FF7A9E"
            self.settings["ui_bg"] = "#120B0E"
            self.settings["ui_card"] = "#1F1419"
            self.settings["theme_version"] = 3
            self.persist_settings()
        raw_st = load_json(STATS_FILE, {})
        if isinstance(raw_st, dict):
            self.stats.update(raw_st)
        self.settings["favorites"] = list(self.settings.get("favorites", []))
        self.settings["opacity"] = max(0.35, min(1.0, float(self.settings.get("opacity", 0.92))))
        self.settings["overlay_scale"] = max(1, min(3, int(self.settings.get("overlay_scale", 1))))
        self.stats.setdefault("by_combo", {})
        self.stats.setdefault("by_game", {})
        self.stats.setdefault("recent", [])

    def load_profiles(self):
        d = load_json(PROFILE_FILE, {})
        return d if isinstance(d, dict) else {}

    def save_profiles(self, d):
        save_json(PROFILE_FILE, d)

    def persist_settings(self):
        save_json(SETTINGS_FILE, self.settings)

    def persist_stats(self):
        save_json(STATS_FILE, self.stats)

    def get_progress(self):
        if not self.combo:
            return 0
        amount = float(self.step)
        cur = self.combo[self.step]
        if cur["key"] == "mouse":
            amount += self.click_count / max(1, cur["count"])
        return max(0, min(100, round(amount / len(self.combo) * 100)))

    def item_text(self, it, is_current=False):
        if it["key"] == "mouse":
            n = it["count"] - (self.click_count if is_current else 0)
            return "평" if n == 1 else f"평 x{n}"
        return it["name"]

    def get_sequence(self):
        if not self.combo:
            return []
        seq = []
        for i in range(4):
            it = self.combo[(self.step + i) % len(self.combo)]
            seq.append({
                "text": self.item_text(it, i == 0),
                "current": i == 0,
                "next": i == 1,
            })
        return seq

    def snapshot(self):
        with self.lock:
            return {
                "cycle": self.cycle_number,
                "total_cycles": int(self.settings.get("total_cycles", 0)),
                "step": self.step + 1 if self.combo else 0,
                "steps_total": len(self.combo),
                "progress": self.get_progress(),
                "paused": self.paused,
                "profile": list(self.current_profile) if self.current_profile else None,
                "profile_name": self.current_profile[1] if self.current_profile else "기본 콤보",
                "sequence": self.get_sequence(),
                "combo": [x.copy() for x in self.combo],
                "combo_text": combo_to_text(self.combo),
                "overlay_open": self.overlay_wanted,
                "settings": dict(self.settings),
            }

    def apply_combo(self, items, profile=None, record_recent=True):
        if not items:
            raise ValueError("콤보가 비어 있습니다.")
        with self.lock:
            self.combo = [x.copy() for x in items]
            self.step = 0
            self.click_count = 0
            self.cycle_number = 1
            self.mouse_press_target = None
            self.key_hold_target = None
            self.current_profile = tuple(profile) if profile else None
            self.paused = False
            if profile and record_recent:
                self.settings["last_game"], self.settings["last_combo"] = profile
                self.stats.setdefault("recent", []).insert(
                    0, {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "profile": profile_key(*profile)}
                )
                self.stats["recent"] = self.stats["recent"][:100]
                self.persist_settings()
                self.persist_stats()

    def record_cycle(self):
        self.settings["total_cycles"] = int(self.settings.get("total_cycles", 0)) + 1
        ident = profile_key(*self.current_profile) if self.current_profile else "현재 콤보"
        self.stats["by_combo"][ident] = int(self.stats["by_combo"].get(ident, 0)) + 1
        if self.current_profile:
            g = self.current_profile[0]
            self.stats["by_game"][g] = int(self.stats["by_game"].get(g, 0)) + 1
        self.stats["recent"].insert(
            0, {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "profile": ident}
        )
        self.stats["recent"] = self.stats["recent"][:100]
        self.persist_settings()
        self.persist_stats()

    def advance(self):
        if self.closing or self.paused or not self.combo:
            return
        self.step += 1
        self.click_count = 0
        self.mouse_press_target = None
        self.key_hold_target = None
        if self.step >= len(self.combo):
            self.step = 0
            self.cycle_number += 1
            self.record_cycle()

    def reset_progress(self):
        with self.lock:
            self.step = 0
            self.click_count = 0
            self.cycle_number = 1
            self.mouse_press_target = None
            self.key_hold_target = None

    def toggle_pause(self):
        with self.lock:
            self.paused = not self.paused
            self.mouse_press_target = None
            self.key_hold_target = None

    def process_event(self, ev):
        with self.lock:
            if self.closing:
                return
            kind = ev[0]
            if kind == "special_press":
                key = ev[1]
                if key == self.settings.get("hotkey_overlay", "f8"):
                    self.toggle_overlay()
                elif key == self.settings.get("hotkey_reset", "f9"):
                    self.reset_progress()
                return
            if self.paused or not self.combo:
                return
            if kind == "key_press":
                k = ev[1]
                cur = self.combo[self.step]["key"]
                if cur == k:
                    self.advance()
                elif cur == f"hold:{k}":
                    self.key_hold_target = (k, self.step)
            elif kind == "key_release":
                k = ev[1]
                if not self.key_hold_target:
                    return
                target, idx = self.key_hold_target
                if target != k:
                    return
                self.key_hold_target = None
                if idx == self.step and self.combo[self.step]["key"] == f"hold:{k}":
                    self.advance()
            elif kind == "mouse_press":
                cur = self.combo[self.step]["key"]
                self.mouse_press_target = (cur, self.step) if cur in ("mouse", "hold") else None
            elif kind == "mouse_release":
                target = self.mouse_press_target
                self.mouse_press_target = None
                if not target or target[1] != self.step:
                    return
                if target[0] == "hold" and self.combo[self.step]["key"] == "hold":
                    self.advance()
                elif target[0] == "mouse" and self.combo[self.step]["key"] == "mouse":
                    self.click_count += 1
                    if self.click_count >= self.combo[self.step]["count"]:
                        self.advance()

    def cycle_overlay_style(self):
        order = ["dock", "ribbon", "ring"]
        with self.lock:
            cur = str(self.settings.get("overlay_style", "dock")).lower()
            if cur == "card":
                cur = "dock"
            elif cur == "focus":
                cur = "ring"
            idx = order.index(cur) if cur in order else 0
            nxt = order[(idx + 1) % len(order)]
            self.settings["overlay_style"] = nxt
            self.persist_settings()
            return nxt

    def toggle_overlay(self):
        with self.lock:
            self.overlay_wanted = not self.overlay_wanted
            return self.overlay_wanted


def hex_contrast(hex_color):
    h = (hex_color or "#F4F5F7").lstrip("#")
    if len(h) != 6:
        return "#101114"
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
        return "#101114" if lum > 0.6 else "#F8F9FB"
    except ValueError:
        return "#101114"


def _round_rect(canvas, x1, y1, x2, y2, r, **kwargs):
    pts = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(pts, smooth=True, **kwargs)


def _build_pil_overlay_image(style, s, st, w, h, scale):
    """검정 번짐(halo) 없이 선명한 3D 유리 그라데이션 · 네온 림 · 사이버 HUD 눈금으로 오버레이를 렌더링합니다."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    def h2rgb(hx):
        hx = (hx or "#F4F5F7").lstrip("#")
        if len(hx) != 6:
            return (244, 245, 247)
        return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))

    def mix(c1, c2, t):
        return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))

    def load_font(size, bold=True):
        candidates = [
            "C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf",
            "C:/Windows/Fonts/Pretendard-Bold.ttf" if bold else "C:/Windows/Fonts/Pretendard-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        for p in candidates:
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, max(8, int(size)))
                except Exception:
                    pass
        return ImageFont.load_default()

    SS = 2
    W, H = int(w * SS), int(h * SS)
    sc = scale * SS
    ac_rgb = h2rgb(st.get("ui_accent", "#F4F5F7"))
    bg_rgb = h2rgb(st.get("ui_bg", "#0B0D14"))
    cd_rgb = h2rgb(st.get("ui_card", "#161A26"))
    # 단색 검정 느낌이 나지 않도록 은은한 블루-슬레이트 3D 깊이 보정
    surf_top = mix(cd_rgb, (255, 255, 255), 0.11)
    surf_bot = mix(bg_rgb, (14, 18, 28), 0.45)
    # 포인트가 순백에 가까우면 보조 네온 림은 은은한 아이스 시안-화이트
    rim_rgb = mix(ac_rgb, (125, 200, 255), 0.35) if sum(ac_rgb) > 640 else ac_rgb
    on_ac = (*h2rgb(hex_contrast(st.get("ui_accent", "#F4F5F7"))), 255)
    dot_c = (145, 151, 164, 255) if s["paused"] else (61, 232, 160, 255)
    seq = s["sequence"]
    prog = max(0, min(100, int(s["progress"])))

    # 투명 배경(알파 0)에서 먼저 모든 레이어 합성 → 마지막에만 크로마키 적용 (검정 번짐 원천 차단!)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def draw_text_center(draw, cx, cy, text, font, fill):
        bb = draw.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        draw.text((cx - tw / 2 - bb[0], cy - th / 2 - bb[1]), text, font=font, fill=fill)

    def make_vgrad(box, c_top, c_bot, rad, alpha=244):
        x1, y1, x2, y2 = [int(v) for v in box]
        gw, gh = max(1, x2 - x1), max(1, y2 - y1)
        g = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        for yy in range(gh):
            t = yy / max(1, gh - 1)
            c = mix(c_top, c_bot, t)
            gd.line((0, yy, gw, yy), fill=(*c, alpha))
        # 상단 28% 대각선 유리 광택
        sheen = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
        ImageDraw.Draw(sheen).polygon([(0, 0), (gw, 0), (gw, int(gh * 0.28)), (0, int(gh * 0.44))],
                                      fill=(255, 255, 255, 22))
        g = Image.alpha_composite(g, sheen)
        mask = Image.new("L", (gw, gh), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, gw - 1, gh - 1), radius=int(rad), fill=255)
        out = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
        out.paste(g, (0, 0), mask)
        return out

    def glass_panel(target, box, rad, c_top, c_bot, border_rgb, alpha=245, bw=2):
        x1, y1, x2, y2 = [int(v) for v in box]
        grad = make_vgrad(box, c_top, c_bot, rad, alpha)
        target.alpha_composite(grad, (x1, y1))
        d = ImageDraw.Draw(target)
        d.rounded_rectangle((x1, y1, x2, y2), radius=int(rad), outline=(*border_rgb, 210), width=bw)
        # 안쪽 1px 밝은 유리 베벨
        inset = bw + 1
        if x2 - x1 > inset * 4 and y2 - y1 > inset * 4:
            d.rounded_rectangle((x1 + inset, y1 + inset, x2 - inset, y2 - inset),
                                radius=max(2, int(rad) - inset),
                                outline=(255, 255, 255, 42), width=max(1, SS // 2))

    if style == "dock":
        # ===== 기본 버전: 사이버 글래스 도크 =====
        box = (4 * sc, 5 * sc, W - 4 * sc, H - 5 * sc)
        glass_panel(canvas, box, 24 * sc, surf_top, surf_bot, rim_rgb, alpha=248, bw=max(2, int(1.3 * sc)))
        d = ImageDraw.Draw(canvas)

        if st.get("overlay_show_progress", True):
            bx1, bx2 = 28 * sc, W - 28 * sc
            by1, by2 = 11 * sc, 15 * sc
            d.rounded_rectangle((bx1, by1, bx2, by2), radius=2 * sc, fill=(255, 255, 255, 34))
            pw = int((bx2 - bx1) * (prog / 100.0))
            if pw > 4 * sc:
                d.rounded_rectangle((bx1, by1, bx1 + pw, by2), radius=2 * sc, fill=(*rim_rgb, 255))

        cy = H // 2 + 2 * sc
        d.ellipse((19 * sc, cy - 4 * sc, 27 * sc, cy + 4 * sc), fill=dot_c)
        if st.get("overlay_show_cycle", True):
            draw_text_center(d, 55 * sc, cy, str(s["cycle"]).zfill(2), load_font(17 * sc, True), (246, 248, 252, 255))

        if st.get("overlay_show_sequence", True):
            sx, gap, tw, th = 86 * sc, 9 * sc, 68 * sc, 46 * sc
            for i in range(4):
                x1 = sx + i * (tw + gap)
                x2, y1, y2 = x1 + tw, cy - th // 2, cy + th // 2
                it = seq[i] if i < len(seq) else {"text": "", "current": False, "next": False}
                txt = it["text"]
                fs = (16 if len(txt) <= 2 else (13 if len(txt) <= 4 else 10)) * sc
                f_k = load_font(fs, True)
                if it["current"]:
                    ac_top = mix(ac_rgb, (255, 255, 255), 0.25)
                    ac_bot = mix(ac_rgb, (0, 0, 0), 0.08)
                    glass_panel(canvas, (x1, y1, x2, y2), 14 * sc, ac_top, ac_bot, (255, 255, 255), alpha=255, bw=max(1, sc))
                    d = ImageDraw.Draw(canvas)
                    draw_text_center(d, (x1 + x2) / 2, cy, txt, f_k, on_ac)
                else:
                    tc = (242, 245, 250, 255) if it["next"] else (152, 160, 178, 240)
                    glass_panel(canvas, (x1, y1, x2, y2), 14 * sc, mix(cd_rgb, (255, 255, 255), 0.14), cd_rgb,
                                (180, 195, 220), alpha=232, bw=max(1, sc // 2))
                    d = ImageDraw.Draw(canvas)
                    draw_text_center(d, (x1 + x2) / 2, cy, txt, f_k, tc)

        f_btn = load_font(14 * sc, True)
        draw_text_center(d, W - 50 * sc, cy, "≡", f_btn, (220, 226, 238, 245))
        draw_text_center(d, W - 22 * sc, cy - 1 * sc, "×", f_btn, (220, 226, 238, 245))

    elif style == "ribbon":
        # ===== 다이나믹: 3D 유리 리본 + 강조 현재 키 =====
        # 연결 리본 먼저 그리기
        rbox = (82 * sc, 42 * sc, W - 6 * sc, 98 * sc)
        glass_panel(canvas, rbox, 16 * sc, surf_top, surf_bot, rim_rgb, alpha=245, bw=max(2, int(1.1 * sc)))
        d = ImageDraw.Draw(canvas)
        if st.get("overlay_show_sequence", True):
            rx = 114 * sc
            for i in range(1, 4):
                it = seq[i] if i < len(seq) else {"text": ""}
                txt = it["text"]
                fs = (14 if len(txt) <= 2 else (12 if len(txt) <= 4 else 10)) * sc
                clr = (246, 248, 252, 255) if i == 1 else (148, 158, 178, 235)
                draw_text_center(d, rx + 36 * sc, 70 * sc, txt, load_font(fs, True), clr)
                if i < 3:
                    draw_text_center(d, rx + 84 * sc, 69 * sc, "›", load_font(18 * sc, True), (*rim_rgb, 235))
                rx += 102 * sc

        # 강조 현재 키 (선명한 3D 그라데이션 + 이중 림, 검정 번짐 ZERO!)
        hbox = (6 * sc, 28 * sc, 100 * sc, 108 * sc)
        ac_top = mix(ac_rgb, (255, 255, 255), 0.22)
        ac_bot = mix(ac_rgb, (165, 190, 230), 0.16)
        glass_panel(canvas, hbox, 22 * sc, ac_top, ac_bot, (255, 255, 255), alpha=255, bw=max(2, int(1.4 * sc)))
        d = ImageDraw.Draw(canvas)
        cur_txt = seq[0]["text"] if seq else "-"
        fs0 = (28 if len(cur_txt) <= 2 else (20 if len(cur_txt) <= 4 else 14)) * sc
        draw_text_center(d, 53 * sc, 68 * sc, cur_txt, load_font(fs0, True), on_ac)

        # 상단 반복 뱃지
        if st.get("overlay_show_cycle", True):
            glass_panel(canvas, (14 * sc, 4 * sc, 74 * sc, 24 * sc), 9 * sc, surf_top, surf_bot, rim_rgb, alpha=245, bw=max(1, sc // 2))
            d = ImageDraw.Draw(canvas)
            d.ellipse((23 * sc, 11 * sc, 30 * sc, 18 * sc), fill=dot_c)
            draw_text_center(d, 50 * sc, 14 * sc, str(s["cycle"]).zfill(2), load_font(10 * sc, True), (246, 248, 252, 255))

        # 우측 상단 버튼
        glass_panel(canvas, (W - 58 * sc, 4 * sc, W - 34 * sc, 26 * sc), 8 * sc, surf_top, surf_bot, rim_rgb, alpha=242, bw=max(1, sc // 2))
        glass_panel(canvas, (W - 28 * sc, 4 * sc, W - 4 * sc, 26 * sc), 8 * sc, surf_top, surf_bot, rim_rgb, alpha=242, bw=max(1, sc // 2))
        d = ImageDraw.Draw(canvas)
        draw_text_center(d, W - 46 * sc, 15 * sc, "≡", load_font(10 * sc, True), (235, 239, 246, 255))
        draw_text_center(d, W - 16 * sc, 14 * sc, "×", load_font(11 * sc, True), (235, 239, 246, 255))

        # 하단 네온 진행률 바
        if st.get("overlay_show_progress", True):
            bx1, bx2 = 110 * sc, W - 12 * sc
            by1, by2 = 107 * sc, 115 * sc
            d.rounded_rectangle((bx1, by1, bx2, by2), radius=4 * sc, fill=(*mix(cd_rgb, (255, 255, 255), 0.14), 230))
            pw = int((bx2 - bx1) * (prog / 100.0))
            if pw > 5 * sc:
                d.rounded_rectangle((bx1, by1, bx1 + pw, by2), radius=4 * sc, fill=(*rim_rgb, 255))

    else:
        # ===== 미니 위젯: 사이버 틱 아크 링 =====
        import math
        cx, cy, r = 90 * sc, 92 * sc, 54 * sc
        bbox = (cx - r, cy - r, cx + r, cy + r)

        # 내부 3D 원형 유리판
        circ = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cg = make_vgrad(bbox, surf_top, surf_bot, r, alpha=248)
        circ.alpha_composite(cg, (int(cx - r), int(cy - r)))
        canvas = Image.alpha_composite(canvas, circ)
        d = ImageDraw.Draw(canvas)

        # 바깥 테크 눈금 링 (12개)
        for deg in range(0, 360, 30):
            ang = math.radians(deg)
            x1 = cx + math.cos(ang) * (r + 3 * sc)
            y1 = cy + math.sin(ang) * (r + 3 * sc)
            x2 = cx + math.cos(ang) * (r + 7 * sc)
            y2 = cy + math.sin(ang) * (r + 7 * sc)
            d.line((x1, y1, x2, y2), fill=(*rim_rgb, 110), width=max(1, sc // 2))

        # 원형 트랙 + 이중 유리 림
        d.ellipse(bbox, outline=(255, 255, 255, 52), width=5 * sc)
        ir = r - 7 * sc
        d.ellipse((cx - ir, cy - ir, cx + ir, cy + ir), outline=(*rim_rgb, 80), width=max(1, sc // 2))

        # 선명한 진행률 아크 링 (안쪽 미세 발광)
        if st.get("overlay_show_progress", True) and prog > 0:
            end_ang = -90 + (359.0 * (prog / 100.0))
            d.arc(bbox, start=-90, end=end_ang, fill=(*rim_rgb, 255), width=6 * sc)

        # 중앙 현재 키
        cur_txt = seq[0]["text"] if seq else "-"
        fs = (30 if len(cur_txt) <= 2 else (20 if len(cur_txt) <= 4 else 14)) * sc
        draw_text_center(d, cx, cy, cur_txt, load_font(fs, True), (248, 250, 255, 255))

        # 상단 반복 뱃지
        if st.get("overlay_show_cycle", True):
            pbox = (cx - 28 * sc, 12 * sc, cx + 28 * sc, 34 * sc)
            glass_panel(canvas, pbox, 10 * sc, surf_top, surf_bot, rim_rgb, alpha=248, bw=max(1, sc // 2))
            d = ImageDraw.Draw(canvas)
            d.ellipse((cx - 19 * sc, 20 * sc, cx - 13 * sc, 26 * sc), fill=dot_c)
            draw_text_center(d, cx + 6 * sc, 23 * sc, str(s["cycle"]).zfill(2), load_font(10 * sc, True), (246, 248, 252, 255))

        # 우측 다음 키 뱃지
        next_txt = seq[1]["text"] if len(seq) > 1 else ""
        if next_txt:
            nbox = (cx + 42 * sc, cy - 18 * sc, W - 6 * sc, cy + 18 * sc)
            glass_panel(canvas, nbox, 12 * sc, surf_top, surf_bot, rim_rgb, alpha=248, bw=max(2, int(1.1 * sc)))
            d = ImageDraw.Draw(canvas)
            nfs = (12 if len(next_txt) <= 2 else (10 if len(next_txt) <= 4 else 9)) * sc
            draw_text_center(d, (nbox[0] + nbox[2]) / 2, cy, next_txt, load_font(nfs, True), (246, 248, 252, 255))

        # 상단 좌/우 버튼 (≡ / ×)
        glass_panel(canvas, (6 * sc, 6 * sc, 30 * sc, 30 * sc), 9 * sc, surf_top, surf_bot, rim_rgb, alpha=242, bw=max(1, sc // 2))
        glass_panel(canvas, (W - 30 * sc, 6 * sc, W - 6 * sc, 30 * sc), 9 * sc, surf_top, surf_bot, rim_rgb, alpha=242, bw=max(1, sc // 2))
        d = ImageDraw.Draw(canvas)
        draw_text_center(d, 18 * sc, 18 * sc, "≡", load_font(11 * sc, True), (235, 239, 246, 255))
        draw_text_center(d, W - 18 * sc, 17 * sc, "×", load_font(12 * sc, True), (235, 239, 246, 255))

    # 다운샘플링 후 알파 기준 깔끔한 크로마키 컷아웃 (검정 번짐 ZERO!)
    small = canvas.resize((int(w), int(h)), Image.Resampling.LANCZOS)
    px = small.load()
    chroma = (1, 2, 3, 255)
    for yy in range(int(h)):
        for xx in range(int(w)):
            r, g, b, a = px[xx, yy]
            if a < 110:
                px[xx, yy] = chroma
            else:
                px[xx, yy] = (r, g, b, 255)
    return small


def _try_run_pyside_overlay(engine):
    """PySide6(Qt6) 기반 32비트 진짜 알파 투명 · 다층 네온 글로우 오버레이를 별도 스레드에서 실행합니다.
    설치되어 있지 않으면 False를 반환해 기존 Tkinter 오버레이로 안전하게 폴백합니다.
    """
    try:
        from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
        from PySide6.QtGui import (
            QColor, QPainter, QPainterPath, QLinearGradient,
            QRadialGradient, QPen, QFont, QBrush,
        )
        from PySide6.QtWidgets import QApplication, QWidget
    except ImportError:
        return False

    import math
    import time

    def qcol(hx, a=255):
        hx = (hx or "#F4F5F7").lstrip("#")
        if len(hx) != 6:
            return QColor(244, 245, 247, a)
        return QColor(int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), a)

    def mix_qcol(c1, c2, t, a=255):
        return QColor(
            int(c1.red() + (c2.red() - c1.red()) * t),
            int(c1.green() + (c2.green() - c1.green()) * t),
            int(c1.blue() + (c2.blue() - c1.blue()) * t),
            a,
        )

    def glow_round_rect(p, rect, rad, color, layers=5):
        for i in range(layers, 0, -1):
            expand = i * 2.6
            alpha = max(6, int(52 / (i * 0.9 + 0.5)))
            c = QColor(color.red(), color.green(), color.blue(), alpha)
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawRoundedRect(rect.adjusted(-expand, -expand, expand, expand), rad + expand * 0.7, rad + expand * 0.7)

    def glass_rect(p, rect, rad, c_top, c_bot, border_col, border_a=175, bw=1.4, shine=True):
        grad = QLinearGradient(rect.left(), rect.top(), rect.left(), rect.bottom())
        grad.setColorAt(0.0, c_top)
        grad.setColorAt(1.0, c_bot)
        p.setPen(Qt.NoPen)
        p.setBrush(grad)
        p.drawRoundedRect(rect, rad, rad)
        if shine:
            path = QPainterPath()
            path.addRoundedRect(rect, rad, rad)
            p.save()
            p.setClipPath(path)
            sgrad = QLinearGradient(rect.left(), rect.top(), rect.left(), rect.top() + rect.height() * 0.5)
            sgrad.setColorAt(0.0, QColor(255, 255, 255, 36))
            sgrad.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(sgrad)
            p.drawRect(QRectF(rect.left(), rect.top(), rect.width(), rect.height() * 0.5))
            p.restore()
        # 외부 네온 림
        bcol = QColor(border_col.red(), border_col.green(), border_col.blue(), border_a)
        p.setPen(QPen(bcol, bw))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(rect, rad, rad)
        # 미세 안쪽 유리 베벨
        p.setPen(QPen(QColor(255, 255, 255, 36), 0.9))
        p.drawRoundedRect(rect.adjusted(bw, bw, -bw, -bw), max(2.0, rad - bw), max(2.0, rad - bw))

    class ProfilePopup(QWidget):
        def __init__(self, parent_ov, global_pos):
            super().__init__(None)
            self.ov = parent_ov
            self.setWindowFlags(
                Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.Popup
            )
            self.setAttribute(Qt.WA_TranslucentBackground, True)
            self.setMouseTracking(True)

            profs = engine.load_profiles()
            favs = set(engine.settings.get("favorites", []))
            items = []
            for g in sorted(profs):
                entries = profs[g]
                if isinstance(entries, dict):
                    for n in sorted(entries):
                        items.append((g, n, profile_key(g, n) in favs))
            items.sort(key=lambda t: (0 if t[2] else 1, t[0], t[1]))
            self.items = items
            self.hover = -1
            self.scroll = 0
            self.scale = max(1, int(engine.settings.get("overlay_scale", 1)))
            self.hdr_h = 44 * self.scale
            self.row_h = 44 * self.scale
            self.max_rows = min(max(len(items), 1), 7)
            self.pw = 272 * self.scale
            self.ph = self.hdr_h + self.max_rows * self.row_h + 24 * self.scale
            self.resize(self.pw, self.ph)

            x = max(8, global_pos.x() - self.pw // 2)
            y = max(8, global_pos.y() + 10)
            screen = QApplication.primaryScreen().availableGeometry()
            x = min(x, screen.right() - self.pw - 8)
            y = min(y, screen.bottom() - self.ph - 8)
            self.move(x, y)

        def paintEvent(self, _ev):
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing, True)
            p.setRenderHint(QPainter.TextAntialiasing, True)
            s = self.scale
            st = engine.settings
            ac = qcol(st.get("ui_accent", "#F4F5F7"))
            bg = qcol(st.get("ui_bg", "#0B0D14"))
            cd = qcol(st.get("ui_card", "#161A26"))
            rim = mix_qcol(ac, QColor(125, 200, 255), 0.35) if (ac.red() + ac.green() + ac.blue()) > 640 else ac
            on_ac = qcol(hex_contrast(st.get("ui_accent", "#F4F5F7")))
            cur = tuple(engine.current_profile) if engine.current_profile else None

            rect = QRectF(10 * s, 10 * s, self.pw - 20 * s, self.ph - 20 * s)
            glow_round_rect(p, rect, 18 * s, rim, layers=4)
            c_top = mix_qcol(cd, QColor(255, 255, 255), 0.12, 238)
            c_bot = mix_qcol(bg, QColor(10, 14, 24), 0.5, 242)
            glass_rect(p, rect, 18 * s, c_top, c_bot, rim, 150, 1.3 * s)

            # 헤더
            f_hdr = QFont("Malgun Gothic", 10 * s, QFont.Bold)
            p.setFont(f_hdr)
            p.setPen(QColor(246, 248, 252, 250))
            p.drawText(QRectF(24 * s, 12 * s, self.pw - 70 * s, self.hdr_h - 4 * s),
                       Qt.AlignVCenter | Qt.AlignLeft, "사이클 선택")
            p.setPen(QColor(180, 188, 204, 240))
            p.setFont(QFont("Malgun Gothic", 12 * s, QFont.Bold))
            p.drawText(QRectF(self.pw - 42 * s, 10 * s, 26 * s, self.hdr_h - 2 * s),
                       Qt.AlignCenter, "×")

            p.setPen(QPen(QColor(255, 255, 255, 28), 1.0))
            p.drawLine(QPointF(22 * s, self.hdr_h + 6 * s), QPointF(self.pw - 22 * s, self.hdr_h + 6 * s))

            if not self.items:
                p.setFont(QFont("Malgun Gothic", 9 * s))
                p.setPen(QColor(148, 156, 174, 230))
                p.drawText(QRectF(0, self.hdr_h + 10 * s, self.pw, self.row_h), Qt.AlignCenter, "저장된 사이클이 없어요")
                return

            visible = self.items[self.scroll:self.scroll + self.max_rows]
            for i, (g, n, is_fav) in enumerate(visible):
                ry = self.hdr_h + 12 * s + i * self.row_h
                rbox = QRectF(18 * s, ry, self.pw - 36 * s, self.row_h - 6 * s)
                is_cur = (cur == (g, n))
                is_hov = (self.hover == i)
                if is_hov:
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(ac.red(), ac.green(), ac.blue(), 240))
                    p.drawRoundedRect(rbox, 11 * s, 11 * s)
                    fg1, fg2 = on_ac, QColor(on_ac.red(), on_ac.green(), on_ac.blue(), 200)
                elif is_cur:
                    p.setPen(QPen(QColor(rim.red(), rim.green(), rim.blue(), 120), 1.0))
                    p.setBrush(QColor(255, 255, 255, 24))
                    p.drawRoundedRect(rbox, 11 * s, 11 * s)
                    fg1, fg2 = QColor(246, 248, 252), QColor(156, 164, 182)
                else:
                    fg1, fg2 = QColor(232, 236, 244), QColor(138, 146, 164)

                dot = "●  " if is_cur else ""
                star = "★ " if is_fav else ""
                p.setPen(fg1)
                p.setFont(QFont("Malgun Gothic", 9 * s, QFont.Bold))
                p.drawText(QRectF(rbox.left() + 12 * s, rbox.top() + 3 * s, rbox.width() - 20 * s, 18 * s),
                           Qt.AlignVCenter | Qt.AlignLeft, f"{dot}{star}{n}")
                p.setPen(fg2)
                p.setFont(QFont("Malgun Gothic", 8 * s))
                p.drawText(QRectF(rbox.left() + 12 * s, rbox.top() + 20 * s, rbox.width() - 20 * s, 14 * s),
                           Qt.AlignVCenter | Qt.AlignLeft, g)

        def mouseMoveEvent(self, ev):
            s = self.scale
            idx = int((ev.position().y() - self.hdr_h - 12 * s) // self.row_h)
            if 0 <= idx < self.max_rows and self.scroll + idx < len(self.items):
                self.hover = idx
            else:
                self.hover = -1
            self.update()

        def mousePressEvent(self, ev):
            s = self.scale
            if ev.position().y() <= self.hdr_h + 6 * s and ev.position().x() >= self.pw - 44 * s:
                self.close()
                return
            idx = int((ev.position().y() - self.hdr_h - 12 * s) // self.row_h)
            real = self.scroll + idx
            if 0 <= idx < self.max_rows and 0 <= real < len(self.items):
                g, n, _ = self.items[real]
                p = engine.load_profiles()
                val = p.get(g, {}).get(n)
                if val:
                    try:
                        engine.apply_combo(parse_combo(val), (g, n))
                    except Exception:
                        pass
                self.close()

        def wheelEvent(self, ev):
            if len(self.items) <= self.max_rows:
                return
            step = -1 if ev.angleDelta().y() > 0 else 1
            self.scroll = max(0, min(len(self.items) - self.max_rows, self.scroll + step))
            self.update()

        def hideEvent(self, ev):
            self.ov.popup_closed_at = time.time()
            super().hideEvent(ev)

    class NeonOverlay(QWidget):
        def __init__(self):
            super().__init__(None)
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
            self.setAttribute(Qt.WA_TranslucentBackground, True)
            self.drag_offset = None
            self.popup = None
            self.last_style = None
            self.last_scale = None
            self.opacity_toast_until = 0.0
            self.popup_closed_at = 0.0
            self.snap = engine.snapshot()
            self.apply_geometry(force=True)

            self.timer = QTimer(self)
            self.timer.timeout.connect(self.tick)
            self.timer.start(50)

        def get_norm_style(self, st):
            m = str(st.get("overlay_style", "dock")).lower()
            if m == "card":
                return "dock"
            if m == "focus":
                return "ring"
            return m if m in ("dock", "ribbon", "ring") else "dock"

        def apply_geometry(self, force=False):
            st = self.snap["settings"]
            sc = max(1, min(3, int(st.get("overlay_scale", 1))))
            mode = self.get_norm_style(st)
            if not force and sc == self.last_scale and mode == self.last_style:
                return
            self.last_scale, self.last_style = sc, mode
            if mode == "ring":
                w, h = 236 * sc, 188 * sc
            elif mode == "ribbon":
                w, h = 456 * sc, 152 * sc
            else:
                w, h = 532 * sc, 118 * sc
            self.resize(w, h)
            self.move(int(st.get("overlay_x", 100)), int(st.get("overlay_y", 100)))

        def tick(self):
            if engine.closing:
                self.close()
                QApplication.quit()
                return
            if not engine.overlay_wanted:
                if self.isVisible():
                    self.hide()
                return
            self.snap = engine.snapshot()
            self.apply_geometry(force=False)
            self.setWindowOpacity(max(0.35, min(1.0, float(self.snap["settings"].get("opacity", 0.94)))))
            if not self.isVisible():
                self.show()
            self.update()

        def paintEvent(self, _ev):
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing, True)
            p.setRenderHint(QPainter.TextAntialiasing, True)
            s = self.snap
            st = s["settings"]
            sc = self.last_scale or 1
            mode = self.last_style or "dock"
            w, h = self.width(), self.height()

            skin = str(st.get("ui_skin", "default") or "default").lower()
            if skin == "scifi":
                ac, bg, cd, rim = QColor("#00E5FF"), QColor("#070D14"), QColor("#0E1A28"), QColor("#00E5FF")
                on_ac = QColor("#051018")
                txt_main = QColor("#E8F8FF")
                surf_top = QColor(18, 34, 52, 226)
                surf_bot = QColor(7, 13, 20, 236)
                dock_r, tile_r = 6, 4
            elif skin == "light":
                ac, bg, cd, rim = QColor("#FF6B94"), QColor("#ECEFF5"), QColor("#FFFFFF"), QColor("#CBD4E3")
                on_ac = QColor("#FFFFFF")
                txt_main = QColor("#1A1E28")
                surf_top = QColor(255, 255, 255, 236)
                surf_bot = QColor(238, 241, 248, 240)
                dock_r, tile_r = 24, 13
            elif skin == "pixel":
                ac, bg, cd, rim = QColor("#FF5D8F"), QColor("#120E1D"), QColor("#241B38"), QColor("#FFD166")
                on_ac = QColor("#120E1D")
                txt_main = QColor("#FFF8E7")
                surf_top = QColor(36, 27, 56, 242)
                surf_bot = QColor(18, 14, 29, 248)
                dock_r, tile_r = 0, 0
            elif skin == "wood":
                ac, bg, cd, rim = QColor("#E5A95C"), QColor("#23160E"), QColor("#432B1B"), QColor("#C88E4A")
                on_ac = QColor("#21130A")
                txt_main = QColor("#F7ECDC")
                surf_top = QColor(74, 48, 30, 238)
                surf_bot = QColor(36, 22, 13, 246)
                dock_r, tile_r = 14, 9
            else:
                ac = qcol(st.get("ui_accent", "#FF7A9E"))
                bg = qcol(st.get("ui_bg", "#120B0E"))
                cd = qcol(st.get("ui_card", "#1F1419"))
                rim = mix_qcol(ac, QColor(125, 205, 255), 0.35) if (ac.red() + ac.green() + ac.blue()) > 640 else ac
                on_ac = qcol(hex_contrast(st.get("ui_accent", "#FF7A9E")))
                txt_main = QColor(246, 248, 252)
                surf_top = mix_qcol(cd, QColor(255, 255, 255), 0.14, 214)
                surf_bot = mix_qcol(bg, QColor(8, 12, 22), 0.48, 224)
                dock_r, tile_r = 24, 13
            dot_c = QColor(145, 151, 164) if s["paused"] else (QColor("#8AD97B") if skin == "wood" else QColor(61, 232, 160))
            seq = s["sequence"]
            prog = max(0, min(100, int(s["progress"])))

            if mode == "dock":
                # ===== 기본 버전: 32비트 진짜 네온 글래스 도크 =====
                box = QRectF(18 * sc, 18 * sc, w - 36 * sc, h - 36 * sc)
                glow_round_rect(p, box, dock_r * sc, rim, layers=5)
                glass_rect(p, box, dock_r * sc, surf_top, surf_bot, rim, 195 if skin == 'pixel' else 165, (2.2 if skin == 'pixel' else 1.4) * sc)

                # 상단 헤어라인 진행률 바
                if st.get("overlay_show_progress", True):
                    pbox = QRectF(box.left() + 26 * sc, box.top() + 5 * sc, box.width() - 52 * sc, 4 * sc)
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(255, 255, 255, 34))
                    p.drawRoundedRect(pbox, 2 * sc, 2 * sc)
                    if prog > 0:
                        fbox = QRectF(pbox.left(), pbox.top(), pbox.width() * (prog / 100.0), pbox.height())
                        glow_round_rect(p, fbox, 2 * sc, rim, layers=3)
                        p.setBrush(rim)
                        p.drawRoundedRect(fbox, 2 * sc, 2 * sc)

                cy = box.center().y() + 2 * sc
                # 상태 점 + 반복 횟수
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(dot_c.red(), dot_c.green(), dot_c.blue(), 80))
                p.drawEllipse(QPointF(box.left() + 22 * sc, cy), 7 * sc, 7 * sc)
                p.setBrush(dot_c)
                p.drawEllipse(QPointF(box.left() + 22 * sc, cy), 4 * sc, 4 * sc)

                if st.get("overlay_show_cycle", True):
                    p.setPen(txt_main)
                    p.setFont(QFont("Malgun Gothic", 16 * sc, QFont.Bold))
                    p.drawText(QRectF(box.left() + 34 * sc, cy - 20 * sc, 46 * sc, 40 * sc),
                               Qt.AlignVCenter | Qt.AlignLeft, str(s["cycle"]).zfill(2))

                # 중앙 키캡 4개
                if st.get("overlay_show_sequence", True):
                    sx = box.left() + 86 * sc
                    gap = 9 * sc
                    tw, th = 68 * sc, 46 * sc
                    for i in range(4):
                        x = sx + i * (tw + gap)
                        tr = QRectF(x, cy - th / 2, tw, th)
                        it = seq[i] if i < len(seq) else {"text": "", "current": False, "next": False}
                        txt = it["text"]
                        fs = (15 if len(txt) <= 2 else (12 if len(txt) <= 4 else 10)) * sc
                        if it["current"]:
                            glow_round_rect(p, tr, 13 * sc, ac, layers=4)
                            ac_top = mix_qcol(ac, QColor(255, 255, 255), 0.25, 255)
                            ac_bot = mix_qcol(ac, QColor(140, 175, 225), 0.14, 255)
                            glass_rect(p, tr, tile_r * sc, ac_top, ac_bot, QColor(255, 255, 255), 210, 1.2 * sc)
                            p.setPen(on_ac)
                        else:
                            t1 = mix_qcol(cd, QColor(255, 255, 255), 0.12, 200)
                            t2 = mix_qcol(cd, QColor(0, 0, 0), 0.18, 210)
                            glass_rect(p, tr, tile_r * sc, t1, t2, QColor(200, 215, 240), 75, 0.9 * sc)
                            p.setPen(QColor(242, 245, 250) if it["next"] else QColor(152, 160, 178))
                        p.setFont(QFont("Malgun Gothic", fs, QFont.Bold))
                        p.drawText(tr, Qt.AlignCenter, txt)

                # 우측 미니멀 ⇄ / ≡ / ×
                p.setPen(txt_main)
                p.setFont(QFont("Malgun Gothic", 12 * sc, QFont.Bold))
                p.drawText(QRectF(box.right() - 88 * sc, cy - 16 * sc, 26 * sc, 32 * sc), Qt.AlignCenter, "⇄")
                p.setFont(QFont("Malgun Gothic", 13 * sc, QFont.Bold))
                p.drawText(QRectF(box.right() - 60 * sc, cy - 16 * sc, 26 * sc, 32 * sc), Qt.AlignCenter, "≡")
                p.drawText(QRectF(box.right() - 33 * sc, cy - 17 * sc, 26 * sc, 32 * sc), Qt.AlignCenter, "×")

            elif mode == "ribbon":
                # ===== 다이나믹: 네온 현재 키 + 연결 리본 =====
                # 리본 본체
                rbox = QRectF(88 * sc, 52 * sc, w - 106 * sc, 58 * sc)
                glow_round_rect(p, rbox, 17 * sc, rim, layers=4)
                glass_rect(p, rbox, 17 * sc, surf_top, surf_bot, rim, 155, 1.3 * sc)

                if st.get("overlay_show_sequence", True):
                    rx = rbox.left() + 34 * sc
                    for i in range(1, 4):
                        it = seq[i] if i < len(seq) else {"text": ""}
                        txt = it["text"]
                        fs = (14 if len(txt) <= 2 else (11 if len(txt) <= 4 else 9)) * sc
                        p.setFont(QFont("Malgun Gothic", fs, QFont.Bold))
                        p.setPen(QColor(246, 248, 252) if i == 1 else QColor(148, 158, 178))
                        p.drawText(QRectF(rx, rbox.top(), 68 * sc, rbox.height()), Qt.AlignCenter, txt)
                        if i < 3:
                            p.setPen(QColor(rim.red(), rim.green(), rim.blue(), 220))
                            p.setFont(QFont("Malgun Gothic", 17 * sc, QFont.Bold))
                            p.drawText(QRectF(rx + 68 * sc, rbox.top() - 2 * sc, 34 * sc, rbox.height()), Qt.AlignCenter, "›")
                        rx += 102 * sc

                # 강조 현재 키 (진짜 다층 네온 글로우!)
                hbox = QRectF(20 * sc, 40 * sc, 94 * sc, 82 * sc)
                glow_round_rect(p, hbox, 22 * sc, ac, layers=5)
                ac_top = mix_qcol(ac, QColor(255, 255, 255), 0.28, 255)
                ac_bot = mix_qcol(ac, QColor(145, 185, 235), 0.16, 255)
                glass_rect(p, hbox, 22 * sc, ac_top, ac_bot, QColor(255, 255, 255), 220, 1.4 * sc)
                cur_txt = seq[0]["text"] if seq else "-"
                fs0 = (26 if len(cur_txt) <= 2 else (18 if len(cur_txt) <= 4 else 13)) * sc
                p.setPen(on_ac)
                p.setFont(QFont("Malgun Gothic", fs0, QFont.Bold))
                p.drawText(hbox, Qt.AlignCenter, cur_txt)

                # 상단 반복 뱃지
                if st.get("overlay_show_cycle", True):
                    cbox = QRectF(34 * sc, 12 * sc, 66 * sc, 22 * sc)
                    glass_rect(p, cbox, 9 * sc, surf_top, surf_bot, rim, 150, 1.0 * sc, shine=False)
                    p.setPen(Qt.NoPen)
                    p.setBrush(dot_c)
                    p.drawEllipse(QPointF(cbox.left() + 13 * sc, cbox.center().y()), 3.5 * sc, 3.5 * sc)
                    p.setPen(txt_main)
                    p.setFont(QFont("Malgun Gothic", 9 * sc, QFont.Bold))
                    p.drawText(QRectF(cbox.left() + 22 * sc, cbox.top(), cbox.width() - 26 * sc, cbox.height()),
                               Qt.AlignVCenter | Qt.AlignLeft, str(s["cycle"]).zfill(2))

                # 우측 상단 버튼 (⇄ / ≡ / ×)
                for (bx, sym) in ((w - 104 * sc, "⇄"), (w - 74 * sc, "≡"), (w - 44 * sc, "×")):
                    br = QRectF(bx, 12 * sc, 24 * sc, 22 * sc)
                    glass_rect(p, br, 8 * sc, surf_top, surf_bot, rim, 130, 0.9 * sc, shine=False)
                    p.setPen(txt_main)
                    p.setFont(QFont("Malgun Gothic", 10 * sc, QFont.Bold))
                    p.drawText(br, Qt.AlignCenter, sym)

                # 하단 네온 진행률 바
                if st.get("overlay_show_progress", True):
                    pbox = QRectF(126 * sc, 120 * sc, w - 150 * sc, 6 * sc)
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(255, 255, 255, 36))
                    p.drawRoundedRect(pbox, 3 * sc, 3 * sc)
                    if prog > 0:
                        fbox = QRectF(pbox.left(), pbox.top(), pbox.width() * (prog / 100.0), pbox.height())
                        glow_round_rect(p, fbox, 3 * sc, rim, layers=3)
                        p.setBrush(rim)
                        p.drawRoundedRect(fbox, 3 * sc, 3 * sc)

            else:
                # ===== 미니 위젯: 네온 아크 링 =====
                cx, cy, r = 98 * sc, 102 * sc, 56 * sc
                ring_rect = QRectF(cx - r, cy - r, r * 2, r * 2)

                # 바깥 다층 네온 글로우 원
                for i in range(5, 0, -1):
                    pw = (6 + i * 3.2) * sc
                    p.setPen(QPen(QColor(rim.red(), rim.green(), rim.blue(), int(46 / i)), pw, Qt.SolidLine, Qt.RoundCap))
                    p.setBrush(Qt.NoBrush)
                    if st.get("overlay_show_progress", True) and prog > 0:
                        p.drawArc(ring_rect, 90 * 16, int(-360 * (prog / 100.0) * 16))
                    else:
                        p.drawEllipse(ring_rect)

                # 내부 유리 원판
                rad_g = QRadialGradient(cx, cy - r * 0.35, r * 1.35)
                rad_g.setColorAt(0.0, mix_qcol(cd, QColor(255, 255, 255), 0.16, 224))
                rad_g.setColorAt(1.0, mix_qcol(bg, QColor(6, 10, 18), 0.55, 236))
                p.setPen(Qt.NoPen)
                p.setBrush(rad_g)
                p.drawEllipse(ring_rect)

                # 테크 눈금 12개
                for deg in range(0, 360, 30):
                    ang = math.radians(deg)
                    x1 = cx + math.cos(ang) * (r + 4 * sc)
                    y1 = cy + math.sin(ang) * (r + 4 * sc)
                    x2 = cx + math.cos(ang) * (r + 8 * sc)
                    y2 = cy + math.sin(ang) * (r + 8 * sc)
                    p.setPen(QPen(QColor(rim.red(), rim.green(), rim.blue(), 130), 1.4 * sc, Qt.SolidLine, Qt.RoundCap))
                    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

                # 원형 트랙 + 네온 진행률 아크
                p.setPen(QPen(QColor(255, 255, 255, 45), 5 * sc, Qt.SolidLine, Qt.RoundCap))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(ring_rect)
                if st.get("overlay_show_progress", True) and prog > 0:
                    p.setPen(QPen(rim, 5.2 * sc, Qt.SolidLine, Qt.RoundCap))
                    p.drawArc(ring_rect, 90 * 16, int(-360 * (prog / 100.0) * 16))

                # 중앙 현재 키
                cur_txt = seq[0]["text"] if seq else "-"
                fs = (28 if len(cur_txt) <= 2 else (19 if len(cur_txt) <= 4 else 14)) * sc
                p.setPen(QColor(248, 250, 255))
                p.setFont(QFont("Malgun Gothic", fs, QFont.Bold))
                p.drawText(ring_rect, Qt.AlignCenter, cur_txt)

                # 상단 반복 횟수 뱃지
                if st.get("overlay_show_cycle", True):
                    cbox = QRectF(cx - 30 * sc, 16 * sc, 60 * sc, 24 * sc)
                    glass_rect(p, cbox, 11 * sc, surf_top, surf_bot, rim, 165, 1.1 * sc, shine=False)
                    p.setPen(Qt.NoPen)
                    p.setBrush(dot_c)
                    p.drawEllipse(QPointF(cbox.left() + 14 * sc, cbox.center().y()), 3.5 * sc, 3.5 * sc)
                    p.setPen(txt_main)
                    p.setFont(QFont("Malgun Gothic", 9 * sc, QFont.Bold))
                    p.drawText(QRectF(cbox.left() + 22 * sc, cbox.top(), cbox.width() - 26 * sc, cbox.height()),
                               Qt.AlignVCenter | Qt.AlignLeft, str(s["cycle"]).zfill(2))

                # 우측 다음 키 뱃지
                next_txt = seq[1]["text"] if len(seq) > 1 else ""
                if next_txt:
                    nbox = QRectF(cx + 42 * sc, cy - 19 * sc, w - 16 * sc - (cx + 42 * sc), 38 * sc)
                    glow_round_rect(p, nbox, 13 * sc, rim, layers=3)
                    glass_rect(p, nbox, 13 * sc, surf_top, surf_bot, rim, 195, 1.2 * sc)
                    nfs = (12 if len(next_txt) <= 2 else (10 if len(next_txt) <= 4 else 9)) * sc
                    p.setPen(txt_main)
                    p.setFont(QFont("Malgun Gothic", nfs, QFont.Bold))
                    p.drawText(nbox, Qt.AlignCenter, next_txt)

                # 모서리 미니 버튼 (좌상 ≡ / 좌하 ⇄ / 우상 ×)
                for (bx, by, sym) in ((14 * sc, 14 * sc, "≡"), (14 * sc, h - 40 * sc, "⇄"), (w - 40 * sc, 14 * sc, "×")):
                    br = QRectF(bx, by, 26 * sc, 26 * sc)
                    glass_rect(p, br, 9 * sc, surf_top, surf_bot, rim, 140, 1.0 * sc, shine=False)
                    p.setPen(txt_main)
                    p.setFont(QFont("Malgun Gothic", 11 * sc, QFont.Bold))
                    p.drawText(br, Qt.AlignCenter, sym)

            if time.time() < self.opacity_toast_until:
                pct = int(round(float(st.get("opacity", 0.92)) * 100))
                tbox = QRectF(w / 2 - 52 * sc, h - 26 * sc, 104 * sc, 22 * sc)
                p.setPen(QPen(QColor(rim.red(), rim.green(), rim.blue(), 190), 1.0))
                p.setBrush(QColor(12, 16, 26, 232))
                p.drawRoundedRect(tbox, 10 * sc, 10 * sc)
                p.setPen(txt_main)
                p.setFont(QFont("Malgun Gothic", 9 * sc, QFont.Bold))
                p.drawText(tbox, Qt.AlignCenter, f"투명도 {pct}%")

        def mousePressEvent(self, ev):
            if ev.button() != Qt.LeftButton:
                return
            sc = self.last_scale or 1
            mode = self.last_style or "dock"
            x, y = ev.position().x(), ev.position().y()
            w = self.width()

            if mode == "dock":
                if x >= w - 52 * sc:
                    engine.overlay_wanted = False
                    return
                if w - 80 * sc <= x < w - 52 * sc:
                    self.open_popup(ev.globalPosition().toPoint())
                    return
                if w - 108 * sc <= x < w - 80 * sc:
                    engine.cycle_overlay_style()
                    return
            elif mode == "ribbon":
                if y <= 40 * sc and x >= w - 46 * sc:
                    engine.overlay_wanted = False
                    return
                if y <= 40 * sc and w - 78 * sc <= x < w - 46 * sc:
                    self.open_popup(ev.globalPosition().toPoint())
                    return
                if y <= 40 * sc and w - 108 * sc <= x < w - 78 * sc:
                    engine.cycle_overlay_style()
                    return
            else:
                if y <= 44 * sc and x >= w - 44 * sc:
                    engine.overlay_wanted = False
                    return
                if y <= 44 * sc and x <= 44 * sc:
                    self.open_popup(ev.globalPosition().toPoint())
                    return
                if y >= self.height() - 44 * sc and x <= 44 * sc:
                    engine.cycle_overlay_style()
                    return

            self.drag_offset = ev.globalPosition().toPoint() - self.frameGeometry().topLeft()

        def mouseMoveEvent(self, ev):
            if self.drag_offset is not None and (ev.buttons() & Qt.LeftButton):
                pos = ev.globalPosition().toPoint() - self.drag_offset
                self.move(pos)
                with engine.lock:
                    engine.settings["overlay_x"], engine.settings["overlay_y"] = int(pos.x()), int(pos.y())

        def mouseReleaseEvent(self, _ev):
            if self.drag_offset is not None:
                self.drag_offset = None
                with engine.lock:
                    engine.persist_settings()

        def wheelEvent(self, ev):
            delta = 0.05 if ev.angleDelta().y() > 0 else -0.05
            with engine.lock:
                cur = float(engine.settings.get("opacity", 0.92))
                nxt = round(max(0.35, min(1.0, cur + delta)), 2)
                engine.settings["opacity"] = nxt
                engine.persist_settings()
            self.setWindowOpacity(nxt)
            self.opacity_toast_until = time.time() + 1.1
            self.update()

        def open_popup(self, gpos):
            if self.popup is not None and self.popup.isVisible():
                self.popup.close()
                self.popup = None
                return
            if time.time() - self.popup_closed_at < 0.3:
                return
            self.popup = ProfilePopup(self, gpos)
            self.popup.show()

    def qt_loop():
        app = QApplication.instance() or QApplication([])
        app.setQuitOnLastWindowClosed(False)
        ov = NeonOverlay()
        ov.tick()
        app.exec()

    threading.Thread(target=qt_loop, daemon=True).start()
    return True


def start_overlay_thread(engine: ComboEngine):
    """PySide6(Qt6)가 설치되어 있으면 32비트 진짜 네온 글로우 오버레이를 띄우고, 없으면 Tkinter로 폴백합니다."""
    if _try_run_pyside_overlay(engine):
        return
    if tk is None:
        return
    CHROMA = "#010203"

    def loop():
        import time
        while not engine.closing:
            if not engine.overlay_wanted:
                time.sleep(0.08)
                continue

            engine.overlay_running = True
            root = tk.Tk()
            root.withdraw()
            root.title("사이클 오버레이")
            root.overrideredirect(True)
            root.attributes("-topmost", True)
            root.configure(bg=CHROMA)
            try:
                root.attributes("-transparentcolor", CHROMA)
            except tk.TclError:
                pass

            scale = int(engine.settings.get("overlay_scale", 1))
            style = str(engine.settings.get("overlay_style", "dock")).lower()
            if style == "card":
                style = "dock"
            elif style == "focus":
                style = "ring"
            if style not in ("dock", "ribbon", "ring"):
                style = "dock"

            if style == "ring":
                w, h = 212 * scale, 168 * scale
            elif style == "ribbon":
                w, h = 420 * scale, 128 * scale
            else:
                w, h = 468 * scale, 88 * scale

            x = int(engine.settings.get("overlay_x", 100))
            y = int(engine.settings.get("overlay_y", 100))
            root.geometry(f"{w}x{h}+{x}+{y}")

            canvas = tk.Canvas(root, width=w, height=h, bg=CHROMA, highlightthickness=0, bd=0)
            canvas.pack(fill="both", expand=True)

            active_popup = {"win": None}

            def close_popup():
                pw = active_popup.get("win")
                if pw is not None:
                    try:
                        pw.destroy()
                    except Exception:
                        pass
                    active_popup["win"] = None

            def open_profile_menu(event):
                if active_popup["win"] is not None:
                    close_popup()
                    return

                profs = engine.load_profiles()
                favs = set(engine.settings.get("favorites", []))
                items = []
                for g in sorted(profs):
                    entries = profs[g]
                    if isinstance(entries, dict):
                        for n in sorted(entries):
                            items.append((g, n, profile_key(g, n) in favs))
                items.sort(key=lambda t: (0 if t[2] else 1, t[0], t[1]))

                st = engine.settings
                p_bg = st.get("ui_bg", "#0E1015")
                p_cd = st.get("ui_card", "#1A1D25")
                p_ac = st.get("ui_accent", "#F4F5F7")
                if p_bg.lower() == CHROMA.lower():
                    p_bg = "#0E1015"
                if p_cd.lower() == CHROMA.lower():
                    p_cd = "#1A1D25"
                on_ac = hex_contrast(p_ac)

                pw_w = 248 * scale
                row_h = 38 * scale
                hdr_h = 40 * scale
                max_rows = min(max(len(items), 1), 8)
                pw_h = hdr_h + max_rows * row_h + 14 * scale

                px = min(max(8, event.x_root - pw_w // 2), root.winfo_screenwidth() - pw_w - 8)
                py = min(max(8, event.y_root + 10), root.winfo_screenheight() - pw_h - 8)

                pop = tk.Toplevel(root)
                active_popup["win"] = pop
                pop.overrideredirect(True)
                pop.attributes("-topmost", True)
                pop.attributes("-alpha", min(0.98, max(0.88, float(st.get("opacity", 0.94)))))
                pop.configure(bg=CHROMA)
                try:
                    pop.attributes("-transparentcolor", CHROMA)
                except tk.TclError:
                    pass
                pop.geometry(f"{pw_w}x{pw_h}+{px}+{py}")

                pc = tk.Canvas(pop, width=pw_w, height=pw_h, bg=CHROMA, highlightthickness=0, bd=0)
                pc.pack(fill="both", expand=True)

                state_ui = {"hover": -1, "scroll": 0}
                cur_prof = tuple(engine.current_profile) if engine.current_profile else None

                def draw_popup():
                    pc.delete("all")
                    _round_rect(pc, 2, 2, pw_w - 2, pw_h - 2, 18 * scale, fill=p_bg, outline=p_cd, width=max(1, 2 * scale))
                    pc.create_text(16 * scale, 21 * scale, text="사이클 선택", fill="#F4F5F7",
                                   font=("Malgun Gothic", 10 * scale, "bold"), anchor="w")
                    pc.create_text(pw_w - 16 * scale, 20 * scale, text="×", fill="#9197A4",
                                   font=("Malgun Gothic", 12 * scale, "bold"), anchor="center")
                    pc.create_line(14 * scale, hdr_h - 2 * scale, pw_w - 14 * scale, hdr_h - 2 * scale,
                                   fill=p_cd, width=1)

                    if not items:
                        pc.create_text(pw_w // 2, hdr_h + row_h // 2, text="저장된 사이클이 없어요",
                                       fill="#9197A4", font=("Malgun Gothic", 9 * scale))
                        return

                    start_idx = state_ui["scroll"]
                    visible = items[start_idx:start_idx + max_rows]
                    for i, (g, n, is_fav) in enumerate(visible):
                        ry1 = hdr_h + 4 * scale + i * row_h
                        ry2 = ry1 + row_h - 4 * scale
                        is_cur = (cur_prof == (g, n))
                        is_hov = (state_ui["hover"] == i)
                        if is_hov:
                            _round_rect(pc, 10 * scale, ry1, pw_w - 10 * scale, ry2, 10 * scale, fill=p_ac, outline="")
                            fg_main, fg_sub = on_ac, on_ac
                        elif is_cur:
                            _round_rect(pc, 10 * scale, ry1, pw_w - 10 * scale, ry2, 10 * scale, fill=p_cd, outline="")
                            fg_main, fg_sub = "#F4F5F7", "#9197A4"
                        else:
                            fg_main, fg_sub = "#E8EAEF", "#8A909E"

                        star = "★ " if is_fav else ""
                        dot = "●  " if is_cur else ""
                        pc.create_text(20 * scale, (ry1 + ry2) // 2 - 6 * scale,
                                       text=f"{dot}{star}{n}", fill=fg_main,
                                       font=("Malgun Gothic", 9 * scale, "bold"), anchor="w")
                        pc.create_text(20 * scale, (ry1 + ry2) // 2 + 8 * scale,
                                       text=g, fill=fg_sub,
                                       font=("Malgun Gothic", 8 * scale), anchor="w")

                def on_motion(ev):
                    idx = (ev.y - hdr_h - 4 * scale) // row_h
                    if 0 <= idx < max_rows and state_ui["scroll"] + idx < len(items):
                        if state_ui["hover"] != idx:
                            state_ui["hover"] = idx
                            draw_popup()
                    elif state_ui["hover"] != -1:
                        state_ui["hover"] = -1
                        draw_popup()

                def on_click(ev):
                    if ev.y <= hdr_h and ev.x >= pw_w - 32 * scale:
                        close_popup()
                        return
                    idx = (ev.y - hdr_h - 4 * scale) // row_h
                    real = state_ui["scroll"] + idx
                    if 0 <= idx < max_rows and 0 <= real < len(items):
                        g, n, _ = items[real]
                        p = engine.load_profiles()
                        val = p.get(g, {}).get(n)
                        if val:
                            try:
                                engine.apply_combo(parse_combo(val), (g, n))
                            except Exception:
                                pass
                        close_popup()

                def on_wheel(ev):
                    if len(items) <= max_rows:
                        return
                    delta = -1 if ev.delta > 0 else 1
                    state_ui["scroll"] = max(0, min(len(items) - max_rows, state_ui["scroll"] + delta))
                    draw_popup()

                pc.bind("<Motion>", on_motion)
                pc.bind("<Button-1>", on_click)
                pc.bind("<MouseWheel>", on_wheel)
                pop.bind("<Escape>", lambda _e: close_popup())
                pop.bind("<FocusOut>", lambda _e: pop.after(60, close_popup))
                draw_popup()
                pop.focus_force()

            drag = {"x": 0, "y": 0}
            def on_press(e):
                if style == "dock":
                    if w - 34 * scale <= e.x <= w:
                        with engine.lock:
                            engine.overlay_wanted = False
                        return
                    if w - 66 * scale <= e.x < w - 34 * scale:
                        open_profile_menu(e)
                        return
                elif style == "ribbon":
                    if e.y <= 34 * scale and e.x >= w - 30 * scale:
                        with engine.lock:
                            engine.overlay_wanted = False
                        return
                    if e.y <= 34 * scale and w - 58 * scale <= e.x < w - 30 * scale:
                        open_profile_menu(e)
                        return
                else:
                    if e.y <= 34 * scale and e.x >= w - 32 * scale:
                        with engine.lock:
                            engine.overlay_wanted = False
                        return
                    if e.y <= 34 * scale and e.x <= 32 * scale:
                        open_profile_menu(e)
                        return
                drag["x"], drag["y"] = e.x_root - root.winfo_x(), e.y_root - root.winfo_y()
            def on_drag(e):
                nx, ny = e.x_root - drag["x"], e.y_root - drag["y"]
                root.geometry(f"+{nx}+{ny}")
                with engine.lock:
                    engine.settings["overlay_x"], engine.settings["overlay_y"] = nx, ny
            def on_release(_e):
                with engine.lock:
                    engine.persist_settings()

            canvas.bind("<Button-1>", on_press)
            canvas.bind("<B1-Motion>", on_drag)
            canvas.bind("<ButtonRelease-1>", on_release)

            root.deiconify()
            last_scale = scale
            last_style = style
            pil_state = {"photo": None, "key": None, "ok": True}
            try:
                from PIL import ImageTk  # noqa: F401
            except ImportError:
                pil_state["ok"] = False

            def refresh():
                if engine.closing or not engine.overlay_wanted:
                    try:
                        root.destroy()
                    except Exception:
                        pass
                    return
                s = engine.snapshot()
                st = s["settings"]
                cur_scale = int(st.get("overlay_scale", 1))
                cur_style = str(st.get("overlay_style", "dock")).lower()
                if cur_style == "card":
                    cur_style = "dock"
                elif cur_style == "focus":
                    cur_style = "ring"
                if cur_style not in ("dock", "ribbon", "ring"):
                    cur_style = "dock"
                if cur_scale != last_scale or cur_style != last_style:
                    try:
                        root.destroy()
                    except Exception:
                        pass
                    return

                ac = st.get("ui_accent", "#F4F5F7")
                bg = st.get("ui_bg", "#0B0C0F")
                cd = st.get("ui_card", "#181B22")
                if bg.lower() == CHROMA.lower():
                    bg = "#0B0C0F"
                if cd.lower() == CHROMA.lower():
                    cd = "#181B22"
                on_ac = hex_contrast(ac)
                dot_color = "#9197A4" if s["paused"] else "#3DD68C"
                seq = s["sequence"]

                root.attributes("-alpha", float(st.get("opacity", 0.92)))
                rkey = (
                    cur_style, cur_scale, s["cycle"], s["progress"], s["paused"],
                    tuple(x["text"] for x in seq[:4]),
                    ac, bg, cd,
                    bool(st.get("overlay_show_cycle", True)),
                    bool(st.get("overlay_show_sequence", True)),
                    bool(st.get("overlay_show_progress", True)),
                )
                if pil_state["ok"]:
                    if rkey != pil_state["key"]:
                        try:
                            from PIL import ImageTk
                            img = _build_pil_overlay_image(cur_style, s, st, w, h, scale)
                            pil_state["photo"] = ImageTk.PhotoImage(img)
                            pil_state["key"] = rkey
                            canvas.delete("all")
                            canvas.create_image(0, 0, anchor="nw", image=pil_state["photo"])
                        except Exception:
                            pil_state["ok"] = False
                    if pil_state["ok"]:
                        root.after(70, refresh)
                        return
                canvas.delete("all")

                if cur_style == "dock":
                    # ===== 기본 버전: 가로 글래스 도크 =====
                    _round_rect(canvas, 2 * scale, 4 * scale, w - 2 * scale, h - 4 * scale,
                                24 * scale, fill=bg, outline=cd, width=max(1, 2 * scale))
                    # 상단 헤어라인 진행률 바
                    if st.get("overlay_show_progress", True):
                        bx1, bx2 = 28 * scale, w - 28 * scale
                        by1, by2 = 8 * scale, 12 * scale
                        _round_rect(canvas, bx1, by1, bx2, by2, 2 * scale, fill=cd, outline="")
                        pw = int((bx2 - bx1) * (s["progress"] / 100.0))
                        if pw > 4:
                            _round_rect(canvas, bx1, by1, bx1 + pw, by2, 2 * scale, fill=ac, outline="")

                    cy = h // 2 + 2 * scale
                    # 좌측 상태 점 + 반복 횟수
                    canvas.create_oval(20 * scale, cy - 4 * scale, 28 * scale, cy + 4 * scale,
                                       fill=dot_color, outline="")
                    if st.get("overlay_show_cycle", True):
                        canvas.create_text(38 * scale, cy, text=str(s["cycle"]).zfill(2),
                                           fill="#F4F5F7", font=("Malgun Gothic", 17 * scale, "bold"), anchor="w")
                    # 중앙 키캡 4개
                    if st.get("overlay_show_sequence", True):
                        sx = 86 * scale
                        gap = 8 * scale
                        tw = 68 * scale
                        th = 46 * scale
                        for i in range(4):
                            x1 = sx + i * (tw + gap)
                            x2 = x1 + tw
                            y1, y2 = cy - th // 2, cy + th // 2
                            it = seq[i] if i < len(seq) else {"text": "", "current": False, "next": False}
                            if it["current"]:
                                fc, tc = ac, on_ac
                            elif it["next"]:
                                fc, tc = cd, "#F4F5F7"
                            else:
                                fc, tc = cd, "#9197A4"
                            _round_rect(canvas, x1, y1, x2, y2, 14 * scale, fill=fc, outline="")
                            txt = it["text"]
                            fs = (16 if len(txt) <= 2 else (13 if len(txt) <= 4 else 10)) * scale
                            canvas.create_text((x1 + x2) // 2, cy, text=txt, fill=tc,
                                               font=("Malgun Gothic", fs, "bold"))
                    # 우측 미니멀 ≡ / ×
                    canvas.create_text(w - 50 * scale, cy, text="≡", fill="#C9CDD6",
                                       font=("Malgun Gothic", 14 * scale, "bold"))
                    canvas.create_text(w - 22 * scale, cy, text="×", fill="#C9CDD6",
                                       font=("Malgun Gothic", 15 * scale, "bold"))

                elif cur_style == "ribbon":
                    # ===== 다이나믹: 현재 키 강조 + 화살표 리본 =====
                    # 상단 반복 뱃지 (현재 키 위)
                    if st.get("overlay_show_cycle", True):
                        _round_rect(canvas, 16 * scale, 6 * scale, 74 * scale, 26 * scale, 9 * scale,
                                    fill=bg, outline=cd, width=max(1, scale))
                        canvas.create_oval(25 * scale, 13 * scale, 31 * scale, 19 * scale,
                                           fill=dot_color, outline="")
                        canvas.create_text(50 * scale, 16 * scale, text=str(s["cycle"]).zfill(2),
                                           fill="#F4F5F7", font=("Malgun Gothic", 9 * scale, "bold"))
                    # 우측 상단 미니 ≡ / ×
                    _round_rect(canvas, w - 58 * scale, 6 * scale, w - 34 * scale, 28 * scale, 8 * scale,
                                fill=bg, outline=cd, width=max(1, scale))
                    canvas.create_text(w - 46 * scale, 17 * scale, text="≡", fill="#E4E6EB",
                                       font=("Malgun Gothic", 10 * scale, "bold"))
                    _round_rect(canvas, w - 28 * scale, 6 * scale, w - 4 * scale, 28 * scale, 8 * scale,
                                fill=bg, outline=cd, width=max(1, scale))
                    canvas.create_text(w - 16 * scale, 16 * scale, text="×", fill="#E4E6EB",
                                       font=("Malgun Gothic", 11 * scale, "bold"))

                    # 연결 리본 바 (다음 3개 키)
                    ry1, ry2 = 42 * scale, 98 * scale
                    _round_rect(canvas, 84 * scale, ry1, w - 6 * scale, ry2, 16 * scale,
                                fill=bg, outline=cd, width=max(1, scale))
                    if st.get("overlay_show_sequence", True):
                        rx = 114 * scale
                        for i in range(1, 4):
                            it = seq[i] if i < len(seq) else {"text": ""}
                            txt = it["text"]
                            fs = (14 if len(txt) <= 2 else (12 if len(txt) <= 4 else 10)) * scale
                            clr = "#F4F5F7" if i == 1 else "#8A909E"
                            canvas.create_text(rx + 36 * scale, (ry1 + ry2) // 2, text=txt,
                                               fill=clr, font=("Malgun Gothic", fs, "bold"))
                            if i < 3:
                                canvas.create_text(rx + 84 * scale, (ry1 + ry2) // 2, text="›",
                                                   fill="#5C6270", font=("Malgun Gothic", 16 * scale, "bold"))
                            rx += 102 * scale

                    # 왼쪽 크게 튀어나온 현재 키
                    cur_txt = seq[0]["text"] if seq else "-"
                    _round_rect(canvas, 8 * scale, 30 * scale, 102 * scale, 110 * scale, 22 * scale,
                                fill=ac, outline=ac, width=max(1, scale))
                    fs0 = (28 if len(cur_txt) <= 2 else (20 if len(cur_txt) <= 4 else 14)) * scale
                    canvas.create_text(55 * scale, 70 * scale, text=cur_txt, fill=on_ac,
                                       font=("Malgun Gothic", fs0, "bold"))

                    # 하단 슬림 진행률 바
                    if st.get("overlay_show_progress", True):
                        bx1, bx2 = 110 * scale, w - 16 * scale
                        by1, by2 = 108 * scale, 115 * scale
                        _round_rect(canvas, bx1, by1, bx2, by2, 3 * scale, fill=cd, outline="")
                        pw = int((bx2 - bx1) * (s["progress"] / 100.0))
                        if pw > 5:
                            _round_rect(canvas, bx1, by1, bx1 + pw, by2, 3 * scale, fill=ac, outline="")

                else:
                    # ===== 미니 위젯: 원형 진행률 아크 링 =====
                    # 상단 좌/우 버튼 (≡ / ×)
                    _round_rect(canvas, 8 * scale, 8 * scale, 32 * scale, 32 * scale, 10 * scale,
                                fill=bg, outline=cd, width=max(1, scale))
                    canvas.create_text(20 * scale, 20 * scale, text="≡", fill="#E4E6EB",
                                       font=("Malgun Gothic", 11 * scale, "bold"))
                    _round_rect(canvas, w - 32 * scale, 8 * scale, w - 8 * scale, 32 * scale, 10 * scale,
                                fill=bg, outline=cd, width=max(1, scale))
                    canvas.create_text(w - 20 * scale, 19 * scale, text="×", fill="#E4E6EB",
                                       font=("Malgun Gothic", 12 * scale, "bold"))

                    cx, cy = 86 * scale, 92 * scale
                    r = 56 * scale
                    # 원형 배경 트랙
                    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=bg, outline=cd, width=max(3, 6 * scale))
                    # 진행률 아크 링
                    if st.get("overlay_show_progress", True) and s["progress"] > 0:
                        extent = -(359.0 * (s["progress"] / 100.0))
                        canvas.create_arc(cx - r, cy - r, cx + r, cy + r,
                                          start=90, extent=extent, style="arc",
                                          outline=ac, width=max(3, 6 * scale))

                    # 중앙 현재 키
                    cur_txt = seq[0]["text"] if seq else "-"
                    fs = (30 if len(cur_txt) <= 2 else (20 if len(cur_txt) <= 4 else 14)) * scale
                    canvas.create_text(cx, cy, text=cur_txt, fill="#F4F5F7",
                                       font=("Malgun Gothic", fs, "bold"))

                    # 상단 반복 횟수 뱃지
                    if st.get("overlay_show_cycle", True):
                        _round_rect(canvas, cx - 28 * scale, 14 * scale, cx + 28 * scale, 36 * scale, 10 * scale,
                                    fill=bg, outline=cd, width=max(1, scale))
                        canvas.create_oval(cx - 19 * scale, 22 * scale, cx - 13 * scale, 28 * scale,
                                           fill=dot_color, outline="")
                        canvas.create_text(cx + 6 * scale, 25 * scale, text=str(s["cycle"]).zfill(2),
                                           fill="#F4F5F7", font=("Malgun Gothic", 9 * scale, "bold"))

                    # 오른쪽 다음 키 뱃지
                    next_txt = seq[1]["text"] if len(seq) > 1 else ""
                    if next_txt:
                        _round_rect(canvas, cx + 44 * scale, cy - 18 * scale, w - 8 * scale, cy + 18 * scale,
                                    13 * scale, fill=cd, outline=ac, width=max(1, scale))
                        nfs = (12 if len(next_txt) <= 2 else (10 if len(next_txt) <= 4 else 9)) * scale
                        canvas.create_text((cx + 44 * scale + w - 8 * scale) // 2, cy, text=next_txt,
                                           fill="#F4F5F7", font=("Malgun Gothic", nfs, "bold"))

                root.after(70, refresh)

            root.after(30, refresh)
            try:
                root.mainloop()
            except Exception:
                pass
            engine.overlay_running = False

    threading.Thread(target=loop, daemon=True).start()


class JsApi:
    def __init__(self, engine: ComboEngine):
        self._engine = engine

    def get_state(self):
        return self._engine.snapshot()

    def toggle_pause(self):
        self._engine.toggle_pause()
        return self._engine.snapshot()

    def reset_progress(self):
        self._engine.reset_progress()
        return self._engine.snapshot()

    def toggle_overlay(self):
        self._engine.toggle_overlay()
        return self._engine.snapshot()

    def apply_editor_combo(self, items):
        cleaned = []
        for it in items:
            k = str(it.get("key", "")).strip()
            c = max(1, min(100, int(it.get("count", 1))))
            n = str(it.get("name", k.upper())).strip()
            if k:
                cleaned.append({"key": k, "count": c, "name": n})
        if not cleaned:
            return {"ok": False, "error": "단계를 하나 이상 추가해주세요."}
        self._engine.apply_combo(cleaned, None)
        return {"ok": True, "state": self._engine.snapshot()}

    def get_profiles_data(self):
        profs = self._engine.load_profiles()
        items = []
        for g in sorted(profs):
            entries = profs[g]
            if isinstance(entries, dict):
                for n in sorted(entries):
                    items.append({
                        "game": g,
                        "name": n,
                        "key": profile_key(g, n),
                        "text": entries[n],
                        "favorite": profile_key(g, n) in self._engine.settings.get("favorites", []),
                    })
        return {"games": sorted(profs), "items": items}

    def save_profile(self, game, name):
        g = str(game).strip()
        n = str(name).strip()
        if not g or not n:
            return {"ok": False, "error": "게임과 콤보 이름을 입력해주세요."}
        with self._engine.lock:
            p = self._engine.load_profiles()
            p.setdefault(g, {})
            p[g][n] = combo_to_text(self._engine.combo)
            self._engine.save_profiles(p)
            self._engine.current_profile = (g, n)
            self._engine.settings["last_game"], self._engine.settings["last_combo"] = g, n
            self._engine.persist_settings()
        return {"ok": True, "data": self.get_profiles_data(), "state": self._engine.snapshot()}

    def load_profile(self, game, name):
        p = self._engine.load_profiles()
        val = p.get(game, {}).get(name)
        if not val:
            return {"ok": False, "error": "프로필을 찾을 수 없습니다."}
        try:
            self._engine.apply_combo(parse_combo(val), (game, name))
            return {"ok": True, "state": self._engine.snapshot()}
        except Exception as ex:
            return {"ok": False, "error": str(ex)}

    def delete_profile(self, game, name):
        with self._engine.lock:
            p = self._engine.load_profiles()
            if game in p:
                p[game].pop(name, None)
                if not p[game]:
                    p.pop(game, None)
                self._engine.save_profiles(p)
            key = profile_key(game, name)
            self._engine.settings["favorites"] = [
                x for x in self._engine.settings.get("favorites", []) if x != key
            ]
            self._engine.persist_settings()
        return {"ok": True, "data": self.get_profiles_data(), "state": self._engine.snapshot()}

    def export_profile(self, game=None, name=None):
        win = getattr(self._engine, "_main_win", None)
        if win is None:
            return {"ok": False, "error": "창 정보를 찾을 수 없어요."}
        profs = self._engine.load_profiles()
        if game and name:
            val = profs.get(game, {}).get(name)
            if not val:
                return {"ok": False, "error": "프로필을 찾을 수 없어요."}
            payload = {"app": "cycle-combo-assist", "version": 1, "profiles": {game: {name: val}}}
            safe = re.sub(r'[\\/:*?"<>|]+', "_", f"{game}_{name}").strip("_") or "combo"
            default_name = f"{safe}.json"
        else:
            if not profs:
                return {"ok": False, "error": "내보낼 프로필이 없어요."}
            payload = {"app": "cycle-combo-assist", "version": 1, "profiles": profs}
            default_name = "사이클_전체_공유.json"

        try:
            res = win.create_file_dialog(
                webview.SAVE_DIALOG,
                save_filename=default_name,
                file_types=("JSON 파일 (*.json)",),
            )
        except Exception as ex:
            return {"ok": False, "error": f"저장 창을 열 수 없어요: {ex}"}
        if not res:
            return {"ok": False, "canceled": True}
        path = res[0] if isinstance(res, (list, tuple)) else str(res)
        if not path.lower().endswith(".json"):
            path += ".json"
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            return {"ok": True, "path": path}
        except Exception as ex:
            return {"ok": False, "error": f"파일 저장 실패: {ex}"}

    def import_profiles(self):
        win = getattr(self._engine, "_main_win", None)
        if win is None:
            return {"ok": False, "error": "창 정보를 찾을 수 없어요."}
        try:
            res = win.create_file_dialog(
                webview.OPEN_DIALOG,
                allow_multiple=False,
                file_types=("JSON 파일 (*.json)",),
            )
        except Exception as ex:
            return {"ok": False, "error": f"열기 창을 열 수 없어요: {ex}"}
        if not res:
            return {"ok": False, "canceled": True}
        path = res[0] if isinstance(res, (list, tuple)) else str(res)
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except Exception:
            return {"ok": False, "error": "올바른 JSON 파일이 아니에요."}

        # 공유 포맷({app, profiles}) 및 기존 combo_profiles.json 포맷 모두 지원
        incoming = raw.get("profiles") if isinstance(raw, dict) and isinstance(raw.get("profiles"), dict) else raw
        if not isinstance(incoming, dict):
            return {"ok": False, "error": "사이클 데이터를 찾을 수 없어요."}

        added = 0
        skipped = 0
        with self._engine.lock:
            current = self._engine.load_profiles()
            for g, entries in incoming.items():
                if not isinstance(entries, dict):
                    continue
                g_str = str(g).strip()
                if not g_str:
                    continue
                for n, combo_str in entries.items():
                    n_str = str(n).strip()
                    if not n_str or not isinstance(combo_str, str):
                        skipped += 1
                        continue
                    try:
                        parse_combo(combo_str)
                    except Exception:
                        skipped += 1
                        continue
                    current.setdefault(g_str, {})[n_str] = combo_str.strip()
                    added += 1
            if added == 0:
                return {"ok": False, "error": "유효한 사이클이 없어요."}
            self._engine.save_profiles(current)

        return {"ok": True, "added": added, "skipped": skipped, "data": self.get_profiles_data()}

    def toggle_favorite(self, game=None, name=None):
        with self._engine.lock:
            if not game or not name:
                if not self._engine.current_profile:
                    return {"ok": False, "error": "현재 콤보를 먼저 프로필로 저장해주세요."}
                game, name = self._engine.current_profile
            key = profile_key(game, name)
            favs = self._engine.settings.setdefault("favorites", [])
            if key in favs:
                favs.remove(key)
            else:
                favs.append(key)
            self._engine.persist_settings()
        return {"ok": True, "data": self.get_profiles_data(), "state": self._engine.snapshot()}

    def get_stats(self):
        with self._engine.lock:
            by_combo = sorted(self._engine.stats.get("by_combo", {}).items(), key=lambda x: x[1], reverse=True)
            by_game = sorted(self._engine.stats.get("by_game", {}).items(), key=lambda x: x[1], reverse=True)
            recent = list(self._engine.stats.get("recent", []))[:40]
            return {
                "total_cycles": int(self._engine.settings.get("total_cycles", 0)),
                "by_combo": [{"name": k, "count": v} for k, v in by_combo],
                "by_game": [{"name": k, "count": v} for k, v in by_game],
                "recent": recent,
            }

    def check_update(self):
        import urllib.request
        try:
            req = urllib.request.Request(UPDATE_VERSION_URL, headers={"User-Agent": "CycleComboAssist-Updater"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                info = json.loads(resp.read().decode("utf-8"))
            remote_ver = str(info.get("version", "")).strip()
            notes = str(info.get("notes", "")).strip()
            if not remote_ver:
                return {"ok": False, "error": "버전 정보를 읽을 수 없어요."}
            has_update = _parse_ver(remote_ver) > _parse_ver(APP_VERSION)
            return {
                "ok": True,
                "current": APP_VERSION,
                "latest": remote_ver,
                "notes": notes,
                "has_update": has_update,
            }
        except Exception:
            return {"ok": False, "current": APP_VERSION, "error": "업데이트 서버에 연결하지 못했어요. (version.json 업로드 여부 확인)"}

    def apply_update(self):
        if getattr(sys, "frozen", False):
            return {"ok": False, "error": "exe 버전은 GitHub에서 직접 내려받아 주세요."}
        import subprocess
        import urllib.request
        target = os.path.abspath(__file__)
        tmp_path = target + ".update.tmp"
        bak_path = target + ".bak"
        try:
            req = urllib.request.Request(UPDATE_SCRIPT_URL, headers={"User-Agent": "CycleComboAssist-Updater"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                new_bytes = resp.read()
            new_text = new_bytes.decode("utf-8")
            compile(new_text, target, "exec")
            with open(tmp_path, "wb") as f:
                f.write(new_bytes)
            if os.path.exists(target):
                try:
                    with open(target, "rb") as src, open(bak_path, "wb") as dst:
                        dst.write(src.read())
                except Exception:
                    pass
            os.replace(tmp_path, target)
            # 새 버전으로 자동 재실행 (세이브/ 폴더는 그대로 유지!)
            subprocess.Popen([sys.executable, target], cwd=os.path.dirname(target))
            win = getattr(self._engine, "_main_win", None)
            if win is not None:
                threading.Timer(0.25, win.destroy).start()
            return {"ok": True}
        except Exception as ex:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass
            return {"ok": False, "error": f"업데이트 실패: {ex}"}

    def copy_text(self, text):
        import subprocess
        try:
            subprocess.run(
                ["clip"],
                input=str(text).encode("utf-16-le"),
                check=True,
                creationflags=0x08000000 if os.name == "nt" else 0,
            )
            return {"ok": True}
        except Exception:
            return {"ok": False}

    def encode_profile_code(self, game, name):
        import base64, zlib
        profs = self._engine.load_profiles()
        val = profs.get(game, {}).get(name)
        if not val:
            return {"ok": False, "error": "프로필을 찾을 수 없어요."}
        payload = json.dumps({"g": game, "n": name, "c": val}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        packed = base64.urlsafe_b64encode(zlib.compress(payload, 9)).decode("ascii").rstrip("=")
        return {"ok": True, "code": f"CCA1:{packed}"}

    def import_profile_code(self, raw_code):
        import base64, zlib
        s = str(raw_code or "").strip()
        if not s.startswith("CCA1:"):
            return {"ok": False, "error": "CCA1: 로 시작하는 올바른 공유 코드가 아니에요."}
        body = s[5:].strip()
        body += "=" * ((4 - len(body) % 4) % 4)
        try:
            raw = zlib.decompress(base64.urlsafe_b64decode(body.encode("ascii")))
            obj = json.loads(raw.decode("utf-8"))
            g = str(obj["g"]).strip()
            n = str(obj["n"]).strip()
            c = str(obj["c"]).strip()
            if not g or not n or not c:
                raise ValueError("empty")
            parse_combo(c)
        except Exception:
            return {"ok": False, "error": "코드가 손상됐거나 형식이 맞지 않아요."}
        with self._engine.lock:
            profs = self._engine.load_profiles()
            profs.setdefault(g, {})[n] = c
            self._engine.save_profiles(profs)
        return {"ok": True, "game": g, "name": n, "data": self.get_profiles_data()}

    def clear_recent_stats(self):
        with self._engine.lock:
            self._engine.stats["recent"] = []
            self._engine.persist_stats()
        return {"ok": True}

    def save_settings(self, new_settings):
        with self._engine.lock:
            ov = str(new_settings.get("hotkey_overlay", "f8")).lower()
            rs = str(new_settings.get("hotkey_reset", "f9")).lower()
            if ov == rs:
                return {"ok": False, "error": "오버레이와 초기화 단축키는 서로 다르게 지정해주세요."}
            self._engine.settings["hotkey_overlay"] = ov
            self._engine.settings["hotkey_reset"] = rs
            self._engine.settings["opacity"] = max(0.35, min(1.0, float(new_settings.get("opacity", 0.92))))
            self._engine.settings["overlay_scale"] = max(1, min(3, int(new_settings.get("overlay_scale", 1))))
            self._engine.settings["overlay_show_cycle"] = bool(new_settings.get("overlay_show_cycle", True))
            self._engine.settings["overlay_show_sequence"] = bool(new_settings.get("overlay_show_sequence", True))
            self._engine.settings["overlay_show_progress"] = bool(new_settings.get("overlay_show_progress", True))
            st_mode = str(new_settings.get("overlay_style", "dock")).lower()
            if st_mode == "card":
                st_mode = "dock"
            elif st_mode == "focus":
                st_mode = "ring"
            if st_mode in ("dock", "ribbon", "ring"):
                self._engine.settings["overlay_style"] = st_mode
            sk = str(new_settings.get("ui_skin", "default")).lower()
            if sk in ("default", "scifi", "light", "pixel", "wood"):
                self._engine.settings["ui_skin"] = sk
            for k in ("ui_accent", "ui_bg", "ui_card"):
                v = str(new_settings.get(k, "")).strip()
                if re.fullmatch(r"#[0-9a-fA-F]{6}", v):
                    self._engine.settings[k] = v.upper()
            self._engine.persist_settings()
        return {"ok": True, "state": self._engine.snapshot()}


MAIN_HTML = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>사이클 콤보 어시스트</title>
<style>
  :root {
    --ground: #120B0E;
    --card: #1F1419;
    --fill: #2B1D23;
    --rim: rgba(255, 122, 158, 0.36);
    --glow: rgba(255, 122, 158, 0.25);
    --line: rgba(255, 255, 255, 0.09);
    --text: #F8F4F6;
    --quiet: #B09AA3;
    --faint: #756069;
    --key: #FF7A9E;
    --on-key: #101114;
    --green: #3DE8A0;
    --green-bg: rgba(61, 232, 160, 0.15);
    --red: #FF6B74;
    --red-bg: rgba(255, 107, 116, 0.15);
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    min-height: 100vh;
    background:
      radial-gradient(circle at 86% 8%, var(--glow), transparent 42%),
      radial-gradient(circle at 10% 88%, rgba(61, 232, 160, 0.07), transparent 40%),
      var(--ground);
    color: var(--text);
    font-family: "Pretendard", "Wanted Sans", "Malgun Gothic", system-ui, sans-serif;
    font-variant-numeric: tabular-nums;
    -webkit-font-smoothing: antialiased;
    user-select: none;
    overflow-x: hidden;
  }
  /* 깔끔한 다크 스크롤바 (하얀 기본 스크롤바 제거) */
  ::-webkit-scrollbar { width: 6px; height: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: rgba(255, 255, 255, 0.14); border-radius: 999px; }
  ::-webkit-scrollbar-thumb:hover { background: rgba(255, 255, 255, 0.28); }
  .shell {
    max-width: 980px;
    margin: 0 auto;
    padding: 16px 22px 20px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }
  .brand {
    display: flex;
    align-items: baseline;
    gap: 10px;
  }
  .brand h1 {
    margin: 0;
    font-size: 21px;
    font-weight: 700;
    letter-spacing: -0.02em;
  }
  .brand span {
    font-size: 12px;
    color: var(--faint);
    font-weight: 500;
  }
  .status-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 7px 14px;
    border-radius: 999px;
    background: var(--green-bg);
    color: var(--green);
    font-size: 12px;
    font-weight: 700;
    border: 1px solid rgba(61, 232, 160, 0.34);
    box-shadow: 0 0 18px rgba(61, 232, 160, 0.18);
  }
  .status-pill .dot { box-shadow: 0 0 8px currentColor; }
  .status-pill.paused {
    background: var(--fill);
    color: var(--quiet);
  }
  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: currentColor;
  }
  .nav {
    display: inline-flex;
    gap: 4px;
    background: linear-gradient(160deg, rgba(255,255,255,0.06), rgba(255,255,255,0.015)), var(--card);
    padding: 5px;
    border-radius: 15px;
    border: 1px solid var(--rim);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.08), 0 8px 24px rgba(0,0,0,0.28);
    width: fit-content;
  }
  .nav button {
    appearance: none;
    border: 0;
    background: transparent;
    color: var(--quiet);
    font-family: inherit;
    font-size: 13.5px;
    font-weight: 600;
    padding: 9px 16px;
    border-radius: 11px;
    cursor: pointer;
    transition: all 150ms ease;
  }
  .nav button.active {
    background: linear-gradient(180deg, rgba(255,255,255,0.2), transparent), var(--key);
    color: var(--on-key);
    box-shadow: 0 0 16px var(--glow), inset 0 1px 0 rgba(255,255,255,0.45);
  }
  .nav button:hover:not(.active) { color: var(--text); background: var(--fill); }

  .hero {
    border-radius: 24px;
    padding: 24px 26px;
    background:
      linear-gradient(160deg, rgba(255,255,255,0.085) 0%, rgba(255,255,255,0.015) 45%, transparent 100%),
      radial-gradient(circle at 88% 18%, var(--glow), transparent 48%),
      radial-gradient(circle at 12% 90%, rgba(61, 232, 160, 0.09), transparent 42%),
      var(--card);
    border: 1px solid var(--rim);
    box-shadow: 0 0 28px var(--glow), inset 0 1px 0 rgba(255,255,255,0.14), 0 16px 36px rgba(0,0,0,0.34);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 20px;
  }
  .hero-kicker {
    font-size: 12.5px;
    color: var(--quiet);
    margin: 0 0 6px;
  }
  .hero-title {
    font-size: 22px;
    font-weight: 700;
    margin: 0 0 12px;
    letter-spacing: -0.02em;
  }
  .hero-meta {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }
  .pill {
    padding: 6px 11px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.07);
    color: rgba(255, 255, 255, 0.85);
    font-size: 12px;
    font-weight: 500;
  }
  .cycle-box {
    text-align: right;
  }
  .cycle-num {
    font-size: 48px;
    font-weight: 800;
    line-height: 1;
    letter-spacing: -0.04em;
  }
  .cycle-label {
    font-size: 12px;
    color: var(--quiet);
    margin-top: 6px;
  }

  .grid-2 {
    display: grid;
    grid-template-columns: 1.55fr 1fr;
    gap: 14px;
  }
  .card {
    background: linear-gradient(165deg, rgba(255,255,255,0.065) 0%, rgba(255,255,255,0.012) 48%, transparent 100%), var(--card);
    border-radius: 22px;
    padding: 20px;
    border: 1px solid var(--rim);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.10), 0 12px 30px rgba(0,0,0,0.28);
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  .card-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
  }
  .card-title {
    margin: 0;
    font-size: 14.5px;
    font-weight: 700;
  }
  .card-sub {
    font-size: 12.5px;
    color: var(--quiet);
  }
  .progress-track {
    height: 8px;
    background: var(--fill);
    border-radius: 999px;
    overflow: hidden;
  }
  .progress-fill {
    height: 100%;
    width: 0%;
    background: var(--key);
    border-radius: 999px;
    box-shadow: 0 0 14px var(--glow), 0 0 4px var(--key);
    transition: width 160ms ease-out;
  }
  .seq {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin-top: 4px;
  }
  .tile {
    background: linear-gradient(180deg, rgba(255,255,255,0.065), rgba(255,255,255,0.015)), var(--fill);
    border-radius: 17px;
    padding: 26px 8px;
    text-align: center;
    font-size: 17px;
    font-weight: 700;
    color: var(--quiet);
    transition: transform 140ms ease, background 140ms ease, color 140ms ease, box-shadow 140ms ease;
    border: 1px solid rgba(255,255,255,0.08);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.08);
  }
  .tile.next {
    color: var(--text);
    border-color: var(--rim);
  }
  .tile.current {
    background: linear-gradient(180deg, rgba(255,255,255,0.28), transparent), var(--key);
    color: var(--on-key);
    border-color: rgba(255,255,255,0.75);
    transform: translateY(-3px) scale(1.04);
    box-shadow: 0 0 26px var(--glow), 0 0 10px var(--key), inset 0 1px 0 rgba(255,255,255,0.6);
  }
  .btn-stack {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }
  .btn {
    appearance: none;
    border: 0;
    border-radius: 12px;
    padding: 12px 14px;
    font-family: inherit;
    font-size: 13.5px;
    font-weight: 600;
    background: var(--fill);
    color: var(--text);
    cursor: pointer;
    transition: transform 100ms ease, background 140ms ease;
  }
  .btn:hover { background: #292D37; }
  .btn:active { transform: scale(0.97); }
  .btn.primary {
    background: linear-gradient(180deg, rgba(255,255,255,0.24), transparent), var(--key);
    color: var(--on-key);
    box-shadow: 0 0 16px var(--glow), inset 0 1px 0 rgba(255,255,255,0.5);
  }
  .btn.primary:hover { filter: brightness(1.08); }
  .btn.danger { background: var(--red-bg); color: var(--red); }
  .btn.full { grid-column: 1 / -1; }
  .btn.sm { padding: 8px 12px; font-size: 12.5px; border-radius: 10px; }

  .list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    max-height: 310px;
    overflow-y: auto;
  }
  .row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 11px 13px;
    background: var(--fill);
    border-radius: 13px;
  }
  .row-main { min-width: 0; flex: 1; }
  .row-title { font-size: 13.5px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .row-sub { font-size: 12px; color: var(--quiet); margin-top: 2px; }
  .row-actions { display: flex; gap: 6px; flex-shrink: 0; }

  .input, select {
    width: 100%;
    border: 1px solid var(--line);
    border-radius: 12px;
    background: var(--fill);
    color: var(--text);
    font-family: inherit;
    font-size: 13.5px;
    padding: 11px 13px;
    outline: none;
  }
  .input:focus, select:focus { border-color: rgba(255,255,255,0.28); }
  .form-row { display: flex; gap: 8px; align-items: center; }
  .toggle-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 14px;
    background: var(--fill);
    border-radius: 13px;
    font-size: 13.5px;
  }
  input[type="checkbox"] {
    width: 18px;
    height: 18px;
    accent-color: #F4F5F7;
    cursor: pointer;
  }
  input[type="range"] {
    width: 100%;
    accent-color: #F4F5F7;
  }
  .toast {
    position: fixed;
    bottom: 20px;
    left: 50%;
    transform: translateX(-50%) translateY(16px);
    background: #F4F5F7;
    color: #101114;
    padding: 10px 18px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 600;
    opacity: 0;
    pointer-events: none;
    transition: all 180ms ease;
    box-shadow: 0 8px 24px rgba(0,0,0,0.35);
  }
  .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
  .hidden { display: none !important; }
  .empty { color: var(--faint); font-size: 13px; padding: 14px 4px; text-align: center; }
  .swatches { display: flex; gap: 8px; flex-wrap: wrap; }
  .swatch {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 7px 12px; border-radius: 999px;
    border: 1px solid var(--line); background: var(--fill);
    color: var(--text); font-family: inherit; font-size: 12.5px; font-weight: 600;
    cursor: pointer; transition: transform 110ms ease, border-color 140ms ease;
  }
  .swatch:hover { transform: translateY(-1px); border-color: rgba(255,255,255,0.28); }
  .swatch-dot { width: 12px; height: 12px; border-radius: 50%; border: 1px solid rgba(255,255,255,0.22); }
  .color-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  .color-item {
    background: var(--fill); border-radius: 13px; padding: 11px 13px;
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
  }
  .color-item label { font-size: 13px; color: var(--text); font-weight: 600; }
  .color-item input[type="color"] {
    width: 36px; height: 28px; padding: 0; border: 0; border-radius: 8px;
    background: transparent; cursor: pointer;
  }

  /* ===================== UI SKIN SYSTEM (v1.2.0) ===================== */

  /* 1) SF 택티컬 HUD (chamfered corners + blueprint grid + cyan neon rim) */
  body[data-skin="scifi"] {
    --ground: #070B10;
    --card: #0D1622;
    --fill: #132133;
    --rim: rgba(0, 229, 255, 0.52);
    --glow: rgba(0, 229, 255, 0.24);
    --text: #E8F8FF;
    --quiet: #7BA6BF;
    --faint: #4B6E85;
    --key: #00E5FF;
    --on-key: #051018;
    background-image:
      linear-gradient(rgba(0, 229, 255, 0.045) 1px, transparent 1px),
      linear-gradient(90deg, rgba(0, 229, 255, 0.045) 1px, transparent 1px),
      radial-gradient(circle at 86% 10%, rgba(0, 229, 255, 0.20), transparent 46%);
    background-size: 28px 28px, 28px 28px, 100% 100%;
    font-family: "Consolas", "Pretendard", "Malgun Gothic", monospace;
  }
  body[data-skin="scifi"] .card,
  body[data-skin="scifi"] .hero,
  body[data-skin="scifi"] .tile,
  body[data-skin="scifi"] .btn {
    border-radius: 4px;
    clip-path: polygon(12px 0, 100% 0, 100% calc(100% - 12px), calc(100% - 12px) 100%, 0 100%, 0 12px);
  }
  body[data-skin="scifi"] .nav { border-radius: 4px; }
  body[data-skin="scifi"] .nav button { border-radius: 2px; }
  body[data-skin="scifi"] .cycle-num { letter-spacing: 0.06em; color: #00E5FF; text-shadow: 0 0 16px rgba(0,229,255,0.45); }

  /* 2) 미니멀 화이트 (pearl daylight frosted glass + airy shadows) */
  body[data-skin="light"] {
    --ground: #F2F4F8;
    --card: #FFFFFF;
    --fill: #ECEFF5;
    --rim: rgba(20, 24, 38, 0.09);
    --glow: rgba(255, 122, 158, 0.18);
    --line: rgba(20, 24, 38, 0.08);
    --text: #1A1E28;
    --quiet: #646D82;
    --faint: #9AA3B8;
    --key: #FF6B94;
    --on-key: #FFFFFF;
    --green: #12A368;
    --green-bg: rgba(18, 163, 104, 0.12);
    --red: #DF3E4C;
    --red-bg: rgba(223, 62, 76, 0.12);
    background:
      radial-gradient(circle at 86% 8%, rgba(255, 122, 158, 0.16), transparent 44%),
      radial-gradient(circle at 12% 88%, rgba(120, 150, 255, 0.12), transparent 42%),
      #F2F4F8;
  }
  body[data-skin="light"] .card,
  body[data-skin="light"] .hero,
  body[data-skin="light"] .nav {
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(20, 24, 38, 0.08);
    box-shadow: 0 10px 28px rgba(20, 24, 38, 0.06);
  }
  body[data-skin="light"] .pill { background: rgba(20, 24, 38, 0.06); color: #363C4A; }
  body[data-skin="light"] .tile { background: #F0F2F7; border-color: rgba(20, 24, 38, 0.06); color: #646D82; }
  body[data-skin="light"] .tile.next { color: #1A1E28; }
  body[data-skin="light"] .tile.current { background: var(--key); color: #FFFFFF; border-color: transparent; box-shadow: 0 10px 22px rgba(255, 107, 148, 0.34); }
  body[data-skin="light"] .btn { background: #ECEFF5; color: #1A1E28; }
  body[data-skin="light"] .btn.primary { background: var(--key); color: #FFFFFF; box-shadow: 0 6px 16px rgba(255, 107, 148, 0.28); }
  body[data-skin="light"] .input,
  body[data-skin="light"] select { background: #F5F7FB; color: #1A1E28; border-color: rgba(20, 24, 38, 0.12); }

  /* 3) 레트로 픽셀 (stepped pixel borders + hard arcade shadows + CRT scanlines) */
  body[data-skin="pixel"] {
    --ground: #120E1D;
    --card: #1F1830;
    --fill: #2E2447;
    --rim: #FFD166;
    --glow: rgba(255, 209, 102, 0.22);
    --text: #FFF8E7;
    --quiet: #C2B5DC;
    --faint: #7E70A0;
    --key: #FF5D8F;
    --on-key: #120E1D;
    background-image:
      repeating-linear-gradient(0deg, rgba(255,255,255,0.03) 0px, rgba(255,255,255,0.03) 2px, transparent 2px, transparent 4px);
    background-color: #120E1D;
    font-family: "Malgun Gothic", "Consolas", monospace;
  }
  body[data-skin="pixel"] .card,
  body[data-skin="pixel"] .hero,
  body[data-skin="pixel"] .nav,
  body[data-skin="pixel"] .tile,
  body[data-skin="pixel"] .row,
  body[data-skin="pixel"] .btn,
  body[data-skin="pixel"] .input,
  body[data-skin="pixel"] select,
  body[data-skin="pixel"] .pill,
  body[data-skin="pixel"] .status-pill,
  body[data-skin="pixel"] .progress-track,
  body[data-skin="pixel"] .progress-fill {
    border-radius: 0px !important;
  }
  body[data-skin="pixel"] .card,
  body[data-skin="pixel"] .hero {
    border: 3px solid #FFD166;
    box-shadow: 5px 5px 0px #0A0712;
  }
  body[data-skin="pixel"] .tile {
    border: 2px solid #594680;
    box-shadow: 3px 3px 0px #0A0712;
  }
  body[data-skin="pixel"] .tile.current {
    background: #FF5D8F;
    color: #120E1D;
    border: 3px solid #FFD166;
    box-shadow: 4px 4px 0px #0A0712;
    transform: translate(-1px, -2px);
  }
  body[data-skin="pixel"] .btn {
    border: 2px solid #6F59A0;
    box-shadow: 3px 3px 0px #0A0712;
  }
  body[data-skin="pixel"] .btn.primary {
    background: #FFD166;
    color: #120E1D;
    border: 2px solid #FFF8E7;
  }

  /* 4) 우드 크래프트 (나무 토막 느낌 · carved oak/walnut woodgrain) */
  body[data-skin="wood"] {
    --ground: #1F140D;
    --card: #332115;
    --fill: #452D1D;
    --rim: rgba(232, 180, 108, 0.55);
    --glow: rgba(232, 180, 108, 0.20);
    --line: rgba(245, 224, 190, 0.14);
    --text: #F7ECDC;
    --quiet: #C9AF8E;
    --faint: #8F7558;
    --key: #E5A95C;
    --on-key: #22140B;
    --green: #8AD97B;
    --green-bg: rgba(138, 217, 123, 0.16);
    background-image:
      repeating-linear-gradient(92deg, rgba(255, 218, 168, 0.025) 0px, rgba(255, 218, 168, 0.025) 3px, transparent 3px, transparent 14px),
      repeating-linear-gradient(88deg, rgba(0, 0, 0, 0.18) 0px, rgba(0, 0, 0, 0.18) 2px, transparent 2px, transparent 22px),
      radial-gradient(circle at 80% 10%, rgba(229, 169, 92, 0.16), transparent 48%);
    background-color: #1F140D;
  }
  body[data-skin="wood"] .card,
  body[data-skin="wood"] .hero {
    background-image:
      repeating-linear-gradient(2deg, rgba(255, 224, 178, 0.035) 0px, rgba(255, 224, 178, 0.035) 2px, transparent 2px, transparent 10px),
      linear-gradient(170deg, #3F291A 0%, #2C1B11 100%);
    border: 2px solid #6E4B30;
    box-shadow: inset 0 2px 0 rgba(255, 224, 178, 0.16), inset 0 -3px 0 rgba(0, 0, 0, 0.35), 0 10px 22px rgba(0,0,0,0.42);
    border-radius: 18px;
  }
  body[data-skin="wood"] .nav {
    background: #281910;
    border: 2px solid #6E4B30;
    box-shadow: inset 0 2px 4px rgba(0,0,0,0.38);
  }
  body[data-skin="wood"] .nav button.active {
    background: linear-gradient(180deg, #F0BC73 0%, #CC8F42 100%);
    color: #21130A;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.45), 0 3px 0 #7E5120;
  }
  body[data-skin="wood"] .tile {
    background: linear-gradient(180deg, #563824 0%, #3E2718 100%);
    border: 2px solid #7C5537;
    box-shadow: inset 0 2px 0 rgba(255, 228, 186, 0.16), 0 4px 0 #1B1008;
    color: #E5CFAF;
    border-radius: 13px;
  }
  body[data-skin="wood"] .tile.current {
    background: linear-gradient(180deg, #F6C97E 0%, #D4933E 100%);
    color: #21130A;
    border: 2px solid #FFE2A8;
    box-shadow: inset 0 2px 0 rgba(255,255,255,0.55), 0 5px 0 #82521D, 0 0 20px rgba(229, 169, 92, 0.35);
    transform: translateY(-2px);
  }
  body[data-skin="wood"] .btn {
    background: linear-gradient(180deg, #563824 0%, #3F2819 100%);
    border: 1.5px solid #7C5537;
    box-shadow: 0 3px 0 #1B1008, inset 0 1px 0 rgba(255, 228, 186, 0.14);
    color: #F7ECDC;
  }
  body[data-skin="wood"] .btn.primary {
    background: linear-gradient(180deg, #F0BC73 0%, #CC8F42 100%);
    color: #21130A;
    border: 1.5px solid #FFE2A8;
    box-shadow: 0 3px 0 #7E5120, inset 0 1px 0 rgba(255,255,255,0.5);
  }
  body[data-skin="wood"] .row {
    background: #3D2719;
    border: 1px solid #634229;
  }
  body[data-skin="wood"] .progress-track {
    background: #22140B;
    border: 1px solid #6E4B30;
  }
  body[data-skin="wood"] .progress-fill {
    background: linear-gradient(90deg, #D4933E, #F6C97E);
    box-shadow: 0 0 10px rgba(229, 169, 92, 0.45);
  }
  body[data-skin="wood"] .cycle-num {
    color: #F6C97E;
    text-shadow: 0 3px 0 #1B1008;
  }
  .skin-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; }
  @media (max-width: 780px) { .skin-grid { grid-template-columns: repeat(3, 1fr); } }
  .skin-card {
    appearance: none;
    border: 1.5px solid var(--line);
    background: var(--fill);
    color: var(--text);
    border-radius: 13px;
    padding: 11px 8px;
    cursor: pointer;
    font-family: inherit;
    font-size: 12.5px;
    font-weight: 700;
    text-align: center;
    transition: transform 120ms ease, border-color 140ms ease;
    display: flex; flex-direction: column; align-items: center; gap: 6px;
  }
  .skin-card:hover { transform: translateY(-2px); border-color: var(--rim); }
  .skin-card.active { border-color: var(--key); box-shadow: 0 0 14px var(--glow); }
  .skin-swatch { width: 28px; height: 28px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.22); }
</style>
</head>
<body>
<div class="shell">
  <header class="topbar">
    <div class="brand">
      <h1>사이클</h1>
      <span>콤보 어시스트 v1.3</span>
    </div>
    <div style="display:flex;gap:8px;align-items:center;">
      <div id="padPill" class="status-pill hidden" style="background:rgba(124,140,255,0.16);color:#A8B4FF;border-color:rgba(124,140,255,0.38);">🎮 패드</div>
      <div id="statusPill" class="status-pill"><span class="dot"></span><span id="statusText">실시간 감지 중</span></div>
    </div>
  </header>

  <nav class="nav" role="tablist">
    <button class="active" data-tab="dashboard">대시보드</button>
    <button data-tab="editor">콤보 편집</button>
    <button data-tab="profiles">프로필</button>
    <button data-tab="stats">통계</button>
    <button data-tab="settings">설정</button>
  </nav>

  <!-- 업데이트 알림 배너 (새 버전 있을 때만 표시) -->
  <div id="updateBanner" class="hidden" style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 16px;border-radius:15px;background:rgba(61,232,160,0.12);border:1px solid rgba(61,232,160,0.4);">
    <div style="min-width:0;">
      <div id="updateBannerTitle" style="font-size:13.5px;font-weight:700;color:#3DE8A0;">새 버전이 있어요!</div>
      <div id="updateBannerNotes" style="font-size:12px;color:var(--quiet);margin-top:2px;"></div>
    </div>
    <button class="btn sm primary" onclick="doApplyUpdate()" style="white-space:nowrap;">지금 업데이트</button>
  </div>

  <!-- 대시보드 -->
  <section id="tab-dashboard" style="display:flex;flex-direction:column;gap:14px;">
    <div class="hero">
      <div>
        <p class="hero-kicker" id="heroProfile">기본 콤보</p>
        <h2 class="hero-title" id="heroCombo">E, Q, 평타x4, R</h2>
        <div class="hero-meta">
          <span class="pill" id="pillTotal">누적 0회</span>
          <span class="pill" id="pillSteps">4단계</span>
          <span class="pill" id="pillHotkeys">F8 오버레이 · F9 초기화</span>
        </div>
      </div>
      <div class="cycle-box">
        <div class="cycle-num" id="cycleNum">01</div>
        <div class="cycle-label">현재 반복</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <h3 class="card-title">입력 순서</h3>
          <span class="card-sub" id="progressSub">단계 1 / 4 · 0%</span>
        </div>
        <div class="progress-track"><div id="progressFill" class="progress-fill"></div></div>
        <div class="seq" id="seqTiles"></div>
        <div class="btn-stack" style="margin-top:6px;">
          <button class="btn primary" id="btnOverlay">오버레이 켜기</button>
          <button class="btn" id="btnPause">일시정지</button>
          <button class="btn" id="btnReset">진행 초기화</button>
          <button class="btn" id="btnFavCurrent">즐겨찾기 토글</button>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <h3 class="card-title">즐겨찾기</h3>
          <span class="card-sub" id="favCount">0개</span>
        </div>
        <div class="list" id="favList"></div>
      </div>
    </div>
  </section>

  <!-- 콤보 편집 -->
  <section id="tab-editor" class="hidden">
    <div class="card">
      <div class="card-head">
        <h3 class="card-title">콤보 단계 편집</h3>
        <span class="card-sub">순서를 자유롭게 조정하고 바로 적용하세요</span>
      </div>
      <div class="form-row">
        <input class="input" id="edKey" placeholder="영문 키 또는 숫자 한 글자 (예: E, Q, R, 1)" maxlength="1" style="max-width:260px;">
        <button class="btn primary" onclick="edAddKey(false)">키 추가</button>
        <button class="btn" onclick="edAddKey(true)">키 꾹</button>
        <button class="btn" onclick="edAddMouse()">평타</button>
        <button class="btn" onclick="edAddHold()">평꾹</button>
      </div>
      <div style="display:flex;flex-direction:column;gap:8px;padding:12px;border-radius:14px;background:var(--fill);border:1px solid var(--line);">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
          <span style="font-size:12.5px;font-weight:700;color:var(--quiet);">🎮 패드 버튼 빠른 추가</span>
          <div style="display:flex;gap:6px;align-items:center;">
            <button class="btn sm primary" id="padTabXbox" onclick="switchPadPalette('xbox')">Xbox</button>
            <button class="btn sm" id="padTabPs" onclick="switchPadPalette('ps')">PlayStation</button>
            <label style="display:inline-flex;align-items:center;gap:4px;font-size:12px;color:var(--quiet);margin-left:4px;cursor:pointer;">
              <input type="checkbox" id="padHoldToggle"> 꾹
            </label>
          </div>
        </div>
        <div id="padBtnGrid" style="display:flex;flex-wrap:wrap;gap:6px;"></div>
      </div>
      <div class="list" id="edList"></div>
      <div class="form-row" style="justify-content:flex-end;">
        <button class="btn danger" onclick="edClear()">전체 비우기</button>
        <button class="btn primary" onclick="edApply()">변경 사항 적용</button>
      </div>
    </div>
  </section>

  <!-- 프로필 -->
  <section id="tab-profiles" class="hidden">
    <div class="card">
      <div class="card-head">
        <h3 class="card-title">현재 콤보 저장</h3>
      </div>
      <div class="form-row">
        <input class="input" id="profGame" placeholder="게임 이름 (예: 엔드필드)">
        <input class="input" id="profName" placeholder="콤보 이름 (예: 보스 딜사이클)">
        <button class="btn primary" style="white-space:nowrap;" onclick="profSave()">저장</button>
      </div>
    </div>
    <div class="card" style="margin-top:14px;">
      <div class="card-head" style="flex-wrap:wrap;gap:8px;">
        <h3 class="card-title">저장된 프로필</h3>
        <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
          <input class="input" id="profSearch" placeholder="검색..." style="max-width:165px;padding:7px 11px;">
          <button class="btn sm primary" onclick="toggleCodeImport()">코드 입력</button>
          <button class="btn sm" onclick="profImport()">파일 불러오기</button>
          <button class="btn sm" onclick="profExportAll()">전체 내보내기</button>
        </div>
      </div>
      <div id="codeImportBar" class="hidden" style="display:flex;gap:8px;align-items:center;padding:10px;border-radius:13px;background:var(--fill);border:1px solid var(--rim);">
        <input class="input" id="codeImportInput" placeholder="CCA1:... 공유 코드를 여기에 붙여넣으세요" style="flex:1;padding:8px 11px;">
        <button class="btn sm primary" onclick="submitImportCode()">저장</button>
        <button class="btn sm" onclick="toggleCodeImport()">닫기</button>
      </div>
      <div class="list" id="profList"></div>
    </div>
  </section>

  <!-- 통계 -->
  <section id="tab-stats" class="hidden">
    <div class="grid-2">
      <div class="card">
        <div class="card-head"><h3 class="card-title">콤보별 완료</h3><span class="card-sub" id="statTotalLbl">누적 0회</span></div>
        <div class="list" id="statComboList"></div>
      </div>
      <div class="card">
        <div class="card-head">
          <h3 class="card-title">최근 기록</h3>
          <button class="btn sm danger" onclick="clearRecentStats()">기록 초기화</button>
        </div>
        <div class="list" id="statRecentList"></div>
      </div>
    </div>
  </section>

  <!-- 설정 -->
  <section id="tab-settings" class="hidden" style="display:flex;flex-direction:column;gap:14px;">
    <div class="card">
      <div class="card-head">
        <h3 class="card-title">UI 스킨 선택</h3>
        <div style="display:flex;gap:8px;">
          <button class="btn sm" onclick="resetThemeColors()">기본값 복원</button>
          <button class="btn sm primary" onclick="saveSettings()">설정 저장</button>
        </div>
      </div>
      <div class="skin-grid" id="skinGrid">
        <button class="skin-card" data-skin-btn="default" onclick="pickSkin('default')">
          <span class="skin-swatch" style="background:linear-gradient(135deg,#FF7A9E,#1F1419);"></span>기본 (네온)
        </button>
        <button class="skin-card" data-skin-btn="scifi" onclick="pickSkin('scifi')">
          <span class="skin-swatch" style="background:linear-gradient(135deg,#00E5FF,#0D1622);border-radius:2px;"></span>SF HUD
        </button>
        <button class="skin-card" data-skin-btn="light" onclick="pickSkin('light')">
          <span class="skin-swatch" style="background:linear-gradient(135deg,#FFFFFF,#FF6B94);"></span>미니멀 화이트
        </button>
        <button class="skin-card" data-skin-btn="pixel" onclick="pickSkin('pixel')">
          <span class="skin-swatch" style="background:linear-gradient(135deg,#FFD166,#FF5D8F);border-radius:0;"></span>레트로 픽셀
        </button>
        <button class="skin-card" data-skin-btn="wood" onclick="pickSkin('wood')">
          <span class="skin-swatch" style="background:linear-gradient(135deg,#E5A95C,#3F291A);"></span>우드 크래프트
        </button>
      </div>
      <div style="height:1px;background:var(--line);margin:4px 0;"></div>
      <div style="font-size:13px;font-weight:700;color:var(--text);">세부 색상 커스터마이징</div>
      <div>
        <div style="font-size:12.5px;color:var(--quiet);margin-bottom:8px;">빠른 프리셋</div>
        <div class="swatches">
          <button class="swatch" onclick="applyPreset('#F4F5F7','#0B0C0F','#15171C')"><span class="swatch-dot" style="background:#F4F5F7"></span>모노</button>
          <button class="swatch" onclick="applyPreset('#8B9BFF','#0B0D14','#141724')"><span class="swatch-dot" style="background:#8B9BFF"></span>인디고</button>
          <button class="swatch" onclick="applyPreset('#3DD68C','#09110E','#121D18')"><span class="swatch-dot" style="background:#3DD68C"></span>민트</button>
          <button class="swatch" onclick="applyPreset('#FFB547','#110E09','#1D1811')"><span class="swatch-dot" style="background:#FFB547"></span>앰버</button>
          <button class="swatch" onclick="applyPreset('#FF7A9E','#120B0E','#1F1419')"><span class="swatch-dot" style="background:#FF7A9E"></span>로즈</button>
          <button class="swatch" onclick="applyPreset('#58C4FF','#091015','#121C24')"><span class="swatch-dot" style="background:#58C4FF"></span>스카이</button>
        </div>
      </div>
      <div class="color-grid">
        <div class="color-item"><label for="setColorAccent">포인트</label><input type="color" id="setColorAccent" oninput="previewTheme()"></div>
        <div class="color-item"><label for="setColorBg">배경</label><input type="color" id="setColorBg" oninput="previewTheme()"></div>
        <div class="color-item"><label for="setColorCard">카드</label><input type="color" id="setColorCard" oninput="previewTheme()"></div>
      </div>
    </div>

    <div class="card">
      <div class="card-head"><h3 class="card-title">오버레이 & 단축키</h3></div>
      <div>
        <div style="font-size:12.5px;color:var(--quiet);margin-bottom:6px;">오버레이 스타일</div>
        <select id="setOverlayStyle">
          <option value="dock">기본 버전 (가로 글래스 도크 · 진행률·키캡 4칸·버튼 정렬)</option>
          <option value="ribbon">다이나믹 (현재 키 강조 + 다음 키 화살표 리본)</option>
          <option value="ring">미니 위젯 (원형 진행률 아크 링 + 다음 키 뱃지)</option>
        </select>
      </div>
      <div>
        <div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:6px;">
          <span>오버레이 투명도</span><span id="setOpacityLbl">92%</span>
        </div>
        <input type="range" id="setOpacity" min="0.35" max="1" step="0.05" oninput="document.getElementById('setOpacityLbl').textContent=Math.round(this.value*100)+'%'">
      </div>
      <div class="form-row">
        <div style="flex:1;">
          <div style="font-size:12.5px;color:var(--quiet);margin-bottom:5px;">오버레이 크기</div>
          <select id="setScale"><option value="1">1배 (기본)</option><option value="2">2배</option><option value="3">3배</option></select>
        </div>
        <div style="flex:1;">
          <div style="font-size:12.5px;color:var(--quiet);margin-bottom:5px;">오버레이 켜기/끄기</div>
          <select id="setHkOv"><option>F6</option><option>F7</option><option>F8</option><option>F9</option><option>F10</option><option>F11</option><option>F12</option></select>
        </div>
        <div style="flex:1;">
          <div style="font-size:12.5px;color:var(--quiet);margin-bottom:5px;">진행 초기화</div>
          <select id="setHkRs"><option>F6</option><option>F7</option><option>F8</option><option>F9</option><option>F10</option><option>F11</option><option>F12</option></select>
        </div>
      </div>
      <div class="toggle-row"><span>반복 횟수 표시</span><input type="checkbox" id="setShowCycle"></div>
      <div class="toggle-row"><span>콤보 순서 표시</span><input type="checkbox" id="setShowSeq"></div>
      <div class="toggle-row"><span>진행률 바 표시</span><input type="checkbox" id="setShowProg"></div>
    </div>

    <div class="card">
      <div class="card-head">
        <div>
          <h3 class="card-title">프로그램 업데이트</h3>
          <div class="card-sub" id="updStatusText">현재 버전 v1.3.1 · GitHub 자동 확인 지원</div>
        </div>
        <div style="display:flex;gap:8px;">
          <button class="btn sm" onclick="checkUpdateUI(false)">업데이트 확인</button>
          <button class="btn sm primary hidden" id="btnDoUpdate" onclick="doApplyUpdate()">지금 업데이트</button>
        </div>
      </div>
    </div>
  </section>
</div>

<div style="text-align:center;padding:0 0 18px;font-size:12.5px;color:var(--faint);letter-spacing:0.01em;">
  개발자 <span style="color:var(--quiet);font-weight:600;margin-left:4px;">이라보리, 밸뱀이</span>
</div>

<div id="toast" class="toast"></div>

<script>
let state = null;
let editorWork = [];
let profilesCache = { games: [], items: [] };
let activeTab = "dashboard";

function toast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window._t);
  window._t = setTimeout(() => el.classList.remove("show"), 1800);
}

function api() { return window.pywebview && window.pywebview.api; }

function hexToRgb(hex) {
  const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex || "");
  return m ? [parseInt(m[1], 16), parseInt(m[2], 16), parseInt(m[3], 16)] : [244, 245, 247];
}
function mixHex(hex, targetHex, t) {
  const a = hexToRgb(hex), b = hexToRgb(targetHex);
  const c = a.map((v, i) => Math.round(v + (b[i] - v) * t));
  return `#${c.map(x => x.toString(16).padStart(2, "0")).join("")}`;
}
function contrastText(hex) {
  const [r, g, b] = hexToRgb(hex);
  const lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return lum > 0.6 ? "#101114" : "#F8F9FB";
}
let currentSkin = "default";
function setSkinUI(skin) {
  const valid = ["default", "scifi", "light", "pixel", "wood"];
  currentSkin = valid.includes(skin) ? skin : "default";
  if (currentSkin === "default") document.body.removeAttribute("data-skin");
  else document.body.setAttribute("data-skin", currentSkin);
  document.querySelectorAll("[data-skin-btn]").forEach(b => {
    b.classList.toggle("active", b.dataset.skinBtn === currentSkin);
  });
}
function pickSkin(skin) {
  setSkinUI(skin);
  // 스킨 전용 스타일이 깔끔하게 드러나도록 inline 오버라이드 초기화 (기본 스킨만 커스텀 컬러 적용)
  const hero = document.querySelector(".hero");
  const root = document.documentElement.style;
  if (skin === "default") {
    applyTheme(
      document.getElementById("setColorAccent").value,
      document.getElementById("setColorBg").value,
      document.getElementById("setColorCard").value
    );
  } else {
    ["--key","--on-key","--ground","--card","--fill","--rim","--glow"].forEach(k => root.removeProperty(k));
    if (hero) hero.style.background = "";
  }
  toast("스킨 미리보기 중! 설정 저장을 눌러 확정하세요");
}

function applyTheme(accent, bg, card) {
  if (currentSkin !== "default") return;
  const a = /^#[0-9a-f]{6}$/i.test(accent || "") ? accent : "#F4F5F7";
  const b = /^#[0-9a-f]{6}$/i.test(bg || "") ? bg : "#0B0C0F";
  const c = /^#[0-9a-f]{6}$/i.test(card || "") ? card : "#15171C";
  const root = document.documentElement.style;
  root.setProperty("--key", a);
  root.setProperty("--on-key", contrastText(a));
  root.setProperty("--ground", b);
  root.setProperty("--card", c);
  root.setProperty("--fill", mixHex(c, "#FFFFFF", 0.065));
  const [r, g, bl] = hexToRgb(a);
  const isWhite = (r + g + bl) > 640;
  const rr = isWhite ? 130 : r, rg = isWhite ? 195 : g, rb = isWhite ? 255 : bl;
  root.setProperty("--rim", `rgba(${rr},${rg},${rb},0.36)`);
  root.setProperty("--glow", `rgba(${rr},${rg},${rb},0.25)`);
  const hero = document.querySelector(".hero");
  if (hero) {
    hero.style.background = `linear-gradient(160deg, rgba(255,255,255,0.085) 0%, rgba(255,255,255,0.015) 45%, transparent 100%), radial-gradient(circle at 88% 18%, rgba(${rr},${rg},${rb},0.26), transparent 48%), radial-gradient(circle at 12% 90%, rgba(61,232,160,0.09), transparent 42%), ${c}`;
  }
}
function previewTheme() {
  applyTheme(
    document.getElementById("setColorAccent").value,
    document.getElementById("setColorBg").value,
    document.getElementById("setColorCard").value
  );
}
function applyPreset(accent, bg, card) {
  document.getElementById("setColorAccent").value = accent;
  document.getElementById("setColorBg").value = bg;
  document.getElementById("setColorCard").value = card;
  applyTheme(accent, bg, card);
}
function resetThemeColors() {
  setSkinUI("default");
  applyPreset("#FF7A9E", "#120B0E", "#1F1419");
  toast("기본 스킨(로즈 네온)으로 복원됐어요 (저장 버튼을 눌러 적용하세요)");
}

let lastThemeKey = "";
function renderState(s) {
  if (!s) return;
  state = s;
  const tKey = `${s.settings.ui_skin || "default"}|${s.settings.ui_accent}|${s.settings.ui_bg}|${s.settings.ui_card}`;
  if (activeTab !== "settings" && tKey !== lastThemeKey) {
    lastThemeKey = tKey;
    setSkinUI(s.settings.ui_skin || "default");
    if (currentSkin === "default") {
      applyTheme(s.settings.ui_accent, s.settings.ui_bg, s.settings.ui_card);
    } else {
      const root = document.documentElement.style;
      ["--key","--on-key","--ground","--card","--fill","--rim","--glow"].forEach(k => root.removeProperty(k));
      const hero = document.querySelector(".hero");
      if (hero) hero.style.background = "";
    }
  }
  const pp = document.getElementById("padPill");
  if (pp) {
    if (s.gamepad_name) {
      pp.classList.remove("hidden");
      const sn = s.gamepad_name.length > 16 ? s.gamepad_name.slice(0, 16) + "…" : s.gamepad_name;
      pp.textContent = `🎮 ${sn}`;
    } else {
      pp.classList.add("hidden");
    }
  }
  document.getElementById("statusPill").classList.toggle("paused", s.paused);
  document.getElementById("statusText").textContent = s.paused ? "일시정지" : "실시간 감지 중";
  document.getElementById("heroProfile").textContent = s.profile ? `${s.profile[0]}  /  ${s.profile[1]}` : "기본 콤보";
  document.getElementById("heroCombo").textContent = s.combo_text;
  document.getElementById("pillTotal").textContent = `누적 ${Number(s.total_cycles).toLocaleString()}회`;
  document.getElementById("pillSteps").textContent = `${s.steps_total}단계`;
  const ovk = (s.settings.hotkey_overlay || "f8").toUpperCase();
  const rsk = (s.settings.hotkey_reset || "f9").toUpperCase();
  document.getElementById("pillHotkeys").textContent = `${ovk} 오버레이 · ${rsk} 초기화`;
  document.getElementById("cycleNum").textContent = String(s.cycle).padStart(2, "0");
  document.getElementById("progressSub").textContent = `단계 ${s.step} / ${s.steps_total} · ${s.progress}%`;
  document.getElementById("progressFill").style.width = s.progress + "%";
  document.getElementById("btnPause").textContent = s.paused ? "이어하기" : "일시정지";
  document.getElementById("btnOverlay").textContent = s.overlay_open ? "오버레이 끄기" : "오버레이 켜기";

  const seq = document.getElementById("seqTiles");
  seq.innerHTML = "";
  (s.sequence || []).forEach(item => {
    const d = document.createElement("div");
    d.className = "tile" + (item.current ? " current" : (item.next ? " next" : ""));
    d.textContent = item.text;
    seq.appendChild(d);
  });
}

async function poll() {
  if (!api()) return;
  try {
    const s = await api().get_state();
    renderState(s);
  } catch (e) {}
}

function renderFavorites() {
  const el = document.getElementById("favList");
  const favs = (profilesCache.items || []).filter(i => i.favorite);
  document.getElementById("favCount").textContent = `${favs.length}개`;
  if (!favs.length) {
    el.innerHTML = `<div class="empty">아직 즐겨찾기한 콤보가 없어요.</div>`;
    return;
  }
  el.innerHTML = "";
  favs.forEach(item => {
    const r = document.createElement("div");
    r.className = "row";
    r.innerHTML = `<div class="row-main"><div class="row-title">${item.name}</div><div class="row-sub">${item.game}</div></div>`;
    const b = document.createElement("button");
    b.className = "btn sm primary";
    b.textContent = "적용";
    b.onclick = async () => {
      const res = await api().load_profile(item.game, item.name);
      if (res.ok) { renderState(res.state); toast(`${item.name} 적용됨`); }
    };
    const act = document.createElement("div");
    act.className = "row-actions";
    act.appendChild(b);
    r.appendChild(act);
    el.appendChild(r);
  });
}

function renderEditor() {
  const el = document.getElementById("edList");
  if (!editorWork.length) {
    el.innerHTML = `<div class="empty">위 버튼으로 콤보 단계를 추가해 보세요.</div>`;
    return;
  }
  el.innerHTML = "";
  editorWork.forEach((it, idx) => {
    const label = it.key === "mouse" ? (it.count === 1 ? "평타" : `평타 × ${it.count}`) : it.name;
    const r = document.createElement("div");
    r.className = "row";
    r.innerHTML = `<div class="row-main"><div class="row-title">${String(idx+1).padStart(2,"0")}  ·  ${label}</div></div>`;
    const act = document.createElement("div");
    act.className = "row-actions";
    const up = document.createElement("button"); up.className = "btn sm"; up.textContent = "▲";
    up.onclick = () => { if (idx > 0) { [editorWork[idx-1], editorWork[idx]] = [editorWork[idx], editorWork[idx-1]]; renderEditor(); } };
    const dn = document.createElement("button"); dn.className = "btn sm"; dn.textContent = "▼";
    dn.onclick = () => { if (idx < editorWork.length-1) { [editorWork[idx+1], editorWork[idx]] = [editorWork[idx], editorWork[idx+1]]; renderEditor(); } };
    const del = document.createElement("button"); del.className = "btn sm danger"; del.textContent = "삭제";
    del.onclick = () => { editorWork.splice(idx, 1); renderEditor(); };
    act.append(up, dn, del);
    r.appendChild(act);
    el.appendChild(r);
  });
}

function edAddKey(hold) {
  const inp = document.getElementById("edKey");
  const v = inp.value.trim();
  if (!/^[a-zA-Z0-9]$/.test(v)) { toast("영문 한 글자 또는 숫자를 입력해 주세요"); return; }
  editorWork.push({ key: hold ? `hold:${v.toLowerCase()}` : v.toLowerCase(), count: 1, name: hold ? `${v.toUpperCase()} 꾹` : v.toUpperCase() });
  inp.value = "";
  renderEditor();
}
function edAddMouse() {
  if (editorWork.length && editorWork[editorWork.length - 1].key === "mouse") {
    editorWork[editorWork.length - 1].count = Math.min(100, editorWork[editorWork.length - 1].count + 1);
  } else {
    editorWork.push({ key: "mouse", count: 1, name: "평타" });
  }
  renderEditor();
}
function edAddHold() { editorWork.push({ key: "hold", count: 1, name: "평꾹" }); renderEditor(); }

const PAD_PALETTES = {
  xbox: [
    ["a","A"],["b","B"],["x","X"],["y","Y"],
    ["lb","LB"],["rb","RB"],["lt","LT"],["rt","RT"],
    ["ls","LS"],["rs","RS"],["view","VIEW"],["menu","MENU"],
    ["up","↑"],["down","↓"],["left","←"],["right","→"]
  ],
  ps: [
    ["cross","✕"],["circle","○"],["square","□"],["triangle","△"],
    ["l1","L1"],["r1","R1"],["l2","L2"],["r2","R2"],
    ["l3","L3"],["r3","R3"],["share","SHARE"],["opt","OPT"],
    ["up","↑"],["down","↓"],["left","←"],["right","→"]
  ],
};
let curPadPalette = "xbox";
function switchPadPalette(mode) {
  curPadPalette = mode === "ps" ? "ps" : "xbox";
  document.getElementById("padTabXbox").classList.toggle("primary", curPadPalette === "xbox");
  document.getElementById("padTabPs").classList.toggle("primary", curPadPalette === "ps");
  const grid = document.getElementById("padBtnGrid");
  if (!grid) return;
  grid.innerHTML = "";
  const labelMap = { up:"UP", down:"DOWN", left:"LEFT", right:"RIGHT" };
  PAD_PALETTES[curPadPalette].forEach(([keyId, label]) => {
    const b = document.createElement("button");
    b.className = "btn sm";
    b.textContent = label;
    b.style.minWidth = "44px";
    b.onclick = () => {
      const hold = document.getElementById("padHoldToggle").checked;
      const disp = labelMap[keyId] || label;
      editorWork.push({
        key: hold ? `hold:${keyId}` : keyId,
        count: 1,
        name: hold ? `${disp} 꾹` : disp,
      });
      renderEditor();
    };
    grid.appendChild(b);
  });
}
setTimeout(() => switchPadPalette("xbox"), 80);
function edClear() { editorWork = []; renderEditor(); }
async function edApply() {
  const res = await api().apply_editor_combo(editorWork);
  if (!res.ok) { toast(res.error); return; }
  renderState(res.state);
  toast("콤보가 적용됐어요!");
}

async function loadProfilesUI() {
  profilesCache = await api().get_profiles_data();
  renderFavorites();
  const q = (document.getElementById("profSearch").value || "").trim().toLowerCase();
  const el = document.getElementById("profList");
  const filtered = (profilesCache.items || []).filter(i => !q || (i.game + " " + i.name).toLowerCase().includes(q));
  if (!filtered.length) {
    el.innerHTML = `<div class="empty">저장된 프로필이 없어요.</div>`;
    return;
  }
  el.innerHTML = "";
  filtered.forEach(item => {
    const r = document.createElement("div");
    r.className = "row";
    r.innerHTML = `<div class="row-main"><div class="row-title">${item.favorite ? "★ " : ""}${item.game}  /  ${item.name}</div><div class="row-sub">${item.text}</div></div>`;
    const act = document.createElement("div"); act.className = "row-actions";
    const applyBtn = document.createElement("button"); applyBtn.className = "btn sm primary"; applyBtn.textContent = "적용";
    applyBtn.onclick = async () => { const res = await api().load_profile(item.game, item.name); if (res.ok) { renderState(res.state); toast("적용됐어요"); } };
    const codeBtn = document.createElement("button"); codeBtn.className = "btn sm"; codeBtn.textContent = "코드";
    codeBtn.onclick = async () => {
      const res = await api().encode_profile_code(item.game, item.name);
      if (!res.ok) { toast(res.error || "코드 생성 실패"); return; }
      const cp = await api().copy_text(res.code);
      if (cp && cp.ok) {
        toast("공유 코드 복사됨! 그대로 붙여넣어 공유하세요");
      } else {
        try {
          await navigator.clipboard.writeText(res.code);
          toast("공유 코드 복사됨! 그대로 붙여넣어 공유하세요");
        } catch (e) {
          const bar = document.getElementById("codeImportBar");
          const inp = document.getElementById("codeImportInput");
          bar.classList.remove("hidden");
          inp.value = res.code;
          inp.select();
          toast("Ctrl+C로 복사하세요");
        }
      }
    };
    const shareBtn = document.createElement("button"); shareBtn.className = "btn sm"; shareBtn.textContent = "파일";
    shareBtn.onclick = async () => {
      const res = await api().export_profile(item.game, item.name);
      if (res.canceled) return;
      if (res.ok) toast("공유 파일이 저장됐어요!");
      else toast(res.error || "저장 실패");
    };
    const favBtn = document.createElement("button"); favBtn.className = "btn sm"; favBtn.textContent = item.favorite ? "해제" : "별표";
    favBtn.onclick = async () => { const res = await api().toggle_favorite(item.game, item.name); if (res.ok) { profilesCache = res.data; loadProfilesUI(); } };
    const delBtn = document.createElement("button"); delBtn.className = "btn sm danger"; delBtn.textContent = "삭제";
    delBtn.onclick = async () => { const res = await api().delete_profile(item.game, item.name); if (res.ok) { profilesCache = res.data; loadProfilesUI(); toast("삭제됨"); } };
    act.append(applyBtn, codeBtn, shareBtn, favBtn, delBtn);
    r.appendChild(act);
    el.appendChild(r);
  });
}

async function profSave() {
  const g = document.getElementById("profGame").value.trim();
  const n = document.getElementById("profName").value.trim();
  const res = await api().save_profile(g, n);
  if (!res.ok) { toast(res.error); return; }
  profilesCache = res.data;
  renderState(res.state);
  loadProfilesUI();
  toast("프로필이 저장됐어요!");
}

function toggleCodeImport() {
  const bar = document.getElementById("codeImportBar");
  const inp = document.getElementById("codeImportInput");
  bar.classList.toggle("hidden");
  if (!bar.classList.contains("hidden")) inp.focus();
}

async function submitImportCode() {
  const inp = document.getElementById("codeImportInput");
  const val = inp.value.trim();
  if (!val) { toast("공유 코드를 붙여넣어 주세요"); return; }
  const res = await api().import_profile_code(val);
  if (!res.ok) { toast(res.error || "불러오기 실패"); return; }
  profilesCache = res.data;
  inp.value = "";
  document.getElementById("codeImportBar").classList.add("hidden");
  loadProfilesUI();
  toast(`[${res.game}] ${res.name} 저장 완료!`);
}

async function profExportAll() {
  const res = await api().export_profile(null, null);
  if (res.canceled) return;
  if (res.ok) toast("전체 공유 파일이 저장됐어요!");
  else toast(res.error || "저장 실패");
}

async function profImport() {
  const res = await api().import_profiles();
  if (res.canceled) return;
  if (!res.ok) { toast(res.error || "불러오기 실패"); return; }
  profilesCache = res.data;
  loadProfilesUI();
  const msg = res.skipped ? `${res.added}개 불러옴 (${res.skipped}개 건너뜀)` : `${res.added}개 사이클을 불러왔어요!`;
  toast(msg);
}

async function clearRecentStats() {
  if (!confirm("최근 기록을 모두 지울까요?\n(누적 완료 횟수와 콤보별 통계는 유지돼요)")) return;
  await api().clear_recent_stats();
  await loadStatsUI();
  toast("최근 기록이 초기화됐어요!");
}

async function loadStatsUI() {
  const data = await api().get_stats();
  document.getElementById("statTotalLbl").textContent = `누적 ${Number(data.total_cycles).toLocaleString()}회`;
  const cEl = document.getElementById("statComboList");
  cEl.innerHTML = data.by_combo.length ? "" : `<div class="empty">아직 완료 기록이 없어요.</div>`;
  data.by_combo.forEach(item => {
    const r = document.createElement("div"); r.className = "row";
    r.innerHTML = `<div class="row-main"><div class="row-title">${item.name}</div></div><div style="font-weight:700;">${item.count}회</div>`;
    cEl.appendChild(r);
  });
  const rEl = document.getElementById("statRecentList");
  rEl.innerHTML = data.recent.length ? "" : `<div class="empty">최근 기록이 없어요.</div>`;
  data.recent.forEach(item => {
    const r = document.createElement("div"); r.className = "row";
    r.innerHTML = `<div class="row-main"><div class="row-title">${item.profile}</div><div class="row-sub">${item.time}</div></div>`;
    rEl.appendChild(r);
  });
}

function loadSettingsUI() {
  if (!state) return;
  const st = state.settings;
  document.getElementById("setOpacity").value = st.opacity;
  document.getElementById("setOpacityLbl").textContent = Math.round(st.opacity * 100) + "%";
  document.getElementById("setScale").value = String(st.overlay_scale || 1);
  document.getElementById("setHkOv").value = (st.hotkey_overlay || "f8").toUpperCase();
  document.getElementById("setHkRs").value = (st.hotkey_reset || "f9").toUpperCase();
  document.getElementById("setShowCycle").checked = !!st.overlay_show_cycle;
  document.getElementById("setShowSeq").checked = !!st.overlay_show_sequence;
  document.getElementById("setShowProg").checked = !!st.overlay_show_progress;
  const normStyle = st.overlay_style === "ribbon" ? "ribbon" : ((st.overlay_style === "ring" || st.overlay_style === "focus") ? "ring" : "dock");
  document.getElementById("setOverlayStyle").value = normStyle;
  setSkinUI(st.ui_skin || "default");
  document.getElementById("setColorAccent").value = st.ui_accent || "#FF7A9E";
  document.getElementById("setColorBg").value = st.ui_bg || "#0B0C0F";
  document.getElementById("setColorCard").value = st.ui_card || "#15171C";
  applyTheme(st.ui_accent, st.ui_bg, st.ui_card);
}

async function saveSettings() {
  const payload = {
    opacity: parseFloat(document.getElementById("setOpacity").value),
    overlay_scale: parseInt(document.getElementById("setScale").value, 10),
    hotkey_overlay: document.getElementById("setHkOv").value.toLowerCase(),
    hotkey_reset: document.getElementById("setHkRs").value.toLowerCase(),
    overlay_show_cycle: document.getElementById("setShowCycle").checked,
    overlay_show_sequence: document.getElementById("setShowSeq").checked,
    overlay_show_progress: document.getElementById("setShowProg").checked,
    overlay_style: document.getElementById("setOverlayStyle").value,
    ui_skin: currentSkin,
    ui_accent: document.getElementById("setColorAccent").value,
    ui_bg: document.getElementById("setColorBg").value,
    ui_card: document.getElementById("setColorCard").value,
  };
  const res = await api().save_settings(payload);
  if (!res.ok) { toast(res.error); return; }
  lastThemeKey = `${payload.ui_skin}|${payload.ui_accent}|${payload.ui_bg}|${payload.ui_card}`;
  applyTheme(payload.ui_accent, payload.ui_bg, payload.ui_card);
  renderState(res.state);
  toast("설정 저장됨! 색상도 오버레이에 바로 반영됐어요");
}

document.querySelectorAll(".nav button").forEach(btn => {
  btn.onclick = () => {
    activeTab = btn.dataset.tab;
    document.querySelectorAll(".nav button").forEach(b => b.classList.toggle("active", b === btn));
    document.querySelectorAll("section[id^='tab-']").forEach(sec => sec.classList.toggle("hidden", sec.id !== "tab-" + activeTab));
    if (activeTab === "editor" && state) { editorWork = state.combo.map(x => ({ ...x })); renderEditor(); }
    if (activeTab === "profiles") loadProfilesUI();
    if (activeTab === "stats") loadStatsUI();
    if (activeTab === "settings") loadSettingsUI();
  };
});

document.getElementById("profSearch").oninput = loadProfilesUI;
document.getElementById("btnOverlay").onclick = async () => renderState(await api().toggle_overlay());
document.getElementById("btnPause").onclick = async () => renderState(await api().toggle_pause());
document.getElementById("btnReset").onclick = async () => { renderState(await api().reset_progress()); toast("진행 초기화됨"); };
document.getElementById("btnFavCurrent").onclick = async () => {
  const res = await api().toggle_favorite();
  if (!res.ok) { toast(res.error); return; }
  profilesCache = res.data;
  renderFavorites();
  toast("즐겨찾기 업데이트됨");
};

async function checkUpdateUI(silent) {
  if (!api()) return;
  const stEl = document.getElementById("updStatusText");
  if (!silent && stEl) stEl.textContent = "확인 중...";
  const res = await api().check_update();
  if (!res.ok) {
    if (!silent) {
      if (stEl) stEl.textContent = res.error;
      toast("업데이트 확인 실패");
    }
    return;
  }
  if (res.has_update) {
    document.getElementById("updateBanner").classList.remove("hidden");
    document.getElementById("updateBannerTitle").textContent = `새 버전 v${res.latest} 업데이트가 있어요! (현재 v${res.current})`;
    document.getElementById("updateBannerNotes").textContent = res.notes || "클릭하면 자동으로 업데이트 후 재실행됩니다.";
    document.getElementById("btnDoUpdate").classList.remove("hidden");
    if (stEl) stEl.textContent = `새 버전 v${res.latest} 사용 가능!`;
    if (!silent) toast(`새 버전 v${res.latest} 발견!`);
  } else {
    document.getElementById("updateBanner").classList.add("hidden");
    document.getElementById("btnDoUpdate").classList.add("hidden");
    if (stEl) stEl.textContent = `현재 최신 버전이에요 (v${res.current})`;
    if (!silent) toast("이미 최신 버전이에요!");
  }
}

async function doApplyUpdate() {
  if (!confirm("GitHub에서 최신 버전을 받아 자동으로 재실행할까요?\n(세이브/ 폴더의 콤보·설정은 그대로 유지돼요)")) return;
  toast("업데이트 파일 내려받는 중...");
  const res = await api().apply_update();
  if (!res.ok) toast(res.error || "업데이트 실패");
}

window.addEventListener("pywebviewready", async () => {
  await poll();
  profilesCache = await api().get_profiles_data();
  renderFavorites();
  setInterval(poll, 100);
  setTimeout(() => checkUpdateUI(true), 2000);
});
</script>
</body>
</html>
"""

OVERLAY_HTML = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<style>
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0;
    background: #111317;
    color: #F4F5F7;
    font-family: "Pretendard", "Malgun Gothic", system-ui, sans-serif;
    font-variant-numeric: tabular-nums;
    overflow: hidden;
    user-select: none;
  }
  .wrap {
    height: 100vh;
    padding: 14px 16px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    border: 1px solid rgba(255,255,255,0.10);
    background: radial-gradient(circle at 90% 10%, rgba(124,140,255,0.18), transparent 45%), #111317;
  }
  .top { display: flex; justify-content: space-between; align-items: center; }
  .cycle { font-size: 22px; font-weight: 800; letter-spacing: -0.03em; }
  .name { font-size: 12px; color: #9197A4; margin-left: 8px; }
  .status { font-size: 11px; color: #3DD68C; font-weight: 600; }
  .status.paused { color: #9197A4; }
  .seq { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 10px 0; }
  .tile {
    background: #1E2128;
    color: #9197A4;
    border-radius: 12px;
    padding: 14px 4px;
    text-align: center;
    font-size: 15px;
    font-weight: 700;
    transition: all 120ms ease;
  }
  .tile.next { color: #F4F5F7; }
  .tile.current { background: #F4F5F7; color: #101114; transform: scale(1.04); }
  .track { height: 6px; background: #1E2128; border-radius: 999px; overflow: hidden; }
  .fill { height: 100%; width: 0%; background: #F4F5F7; transition: width 120ms ease; }
  .close-btn {
    border: 0; background: transparent; color: #9197A4; font-size: 16px;
    cursor: pointer; padding: 0 4px; margin-left: 8px;
  }
  .close-btn:hover { color: #fff; }
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <div style="display:flex;align-items:baseline;">
      <span class="cycle" id="cy">01</span>
      <span class="name" id="nm">기본 콤보</span>
    </div>
    <div style="display:flex;align-items:center;">
      <span class="status" id="st">● 감지 중</span>
      <button class="close-btn" onclick="window.pywebview.api.toggle_overlay()">×</button>
    </div>
  </div>
  <div class="seq" id="sq"></div>
  <div class="track" id="tr"><div class="fill" id="fl"></div></div>
</div>
<script>
function ovRgb(hex) {
  const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex || "");
  return m ? [parseInt(m[1], 16), parseInt(m[2], 16), parseInt(m[3], 16)] : [244, 245, 247];
}
function ovContrast(hex) {
  const [r, g, b] = ovRgb(hex);
  return ((0.299 * r + 0.587 * g + 0.114 * b) / 255) > 0.6 ? "#101114" : "#F8F9FB";
}
async function tick() {
  if (!window.pywebview || !window.pywebview.api) return;
  try {
    const s = await window.pywebview.api.get_state();
    const ac = s.settings.ui_accent || "#F4F5F7";
    const bg = s.settings.ui_bg || "#111317";
    const cd = s.settings.ui_card || "#1E2128";
    const [r, g, b] = ovRgb(ac);
    document.body.style.opacity = String(s.settings.opacity || 0.92);
    document.body.style.background = bg;
    document.querySelector(".wrap").style.background = `radial-gradient(circle at 90% 10%, rgba(${r},${g},${b},0.22), transparent 45%), ${bg}`;
    document.getElementById("fl").style.background = ac;
    document.getElementById("cy").style.display = s.settings.overlay_show_cycle ? "inline" : "none";
    document.getElementById("cy").textContent = String(s.cycle).padStart(2, "0");
    document.getElementById("nm").textContent = s.profile_name;
    const st = document.getElementById("st");
    st.textContent = s.paused ? "● 일시정지" : "● 감지 중";
    st.classList.toggle("paused", s.paused);
    const sq = document.getElementById("sq");
    sq.style.display = s.settings.overlay_show_sequence ? "grid" : "none";
    sq.innerHTML = "";
    (s.sequence || []).forEach(it => {
      const d = document.createElement("div");
      d.className = "tile" + (it.current ? " current" : (it.next ? " next" : ""));
      if (it.current) {
        d.style.background = ac;
        d.style.color = ovContrast(ac);
      } else {
        d.style.background = cd;
      }
      d.textContent = it.text;
      sq.appendChild(d);
    });
    document.getElementById("tr").style.display = s.settings.overlay_show_progress ? "block" : "none";
    document.getElementById("fl").style.width = s.progress + "%";
  } catch (e) {}
}
window.addEventListener("pywebviewready", () => { tick(); setInterval(tick, 70); });
</script>
</body>
</html>
"""


def _is_ps_pad(name):
    n = str(name or "").lower()
    return any(k in n for k in ("dualsense", "dualshock", "ps4", "ps5", "playstation", "wireless controller"))


def start_gamepad_thread(engine: ComboEngine):
    """Xbox(XInput) & PlayStation(DualShock 4 / DualSense) 패드 입력을 실시간 감지합니다."""
    def gp_loop():
        import time
        try:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            import pygame  # type: ignore
        except ImportError:
            return
        try:
            pygame.init()
            pygame.joystick.init()
        except Exception:
            return

        active_joy = None
        prev_btns = set()
        prev_hat = (0, 0)
        prev_trig = {"lt": False, "rt": False}

        xbox_map = {
            0: "a", 1: "b", 2: "x", 3: "y",
            4: "lb", 5: "rb", 6: "view", 7: "menu",
            8: "ls", 9: "rs",
            11: "up", 12: "down", 13: "left", 14: "right",
        }
        ps_map = {
            0: "cross", 1: "circle", 2: "square", 3: "triangle",
            4: "share", 6: "opt", 7: "l3", 8: "r3",
            9: "l1", 10: "r1",
            11: "up", 12: "down", 13: "left", 14: "right",
        }

        while not engine.closing:
            try:
                pygame.event.pump()
                cnt = pygame.joystick.get_count()
                if cnt == 0:
                    if active_joy is not None:
                        active_joy = None
                        prev_btns.clear()
                        prev_hat = (0, 0)
                        prev_trig = {"lt": False, "rt": False}
                        engine.gamepad_name = ""
                    time.sleep(0.5)
                    continue

                if active_joy is None:
                    active_joy = pygame.joystick.Joystick(0)
                    active_joy.init()
                    engine.gamepad_name = active_joy.get_name() or "Gamepad"

                is_ps = _is_ps_pad(engine.gamepad_name)
                bmap = ps_map if is_ps else xbox_map
                l_trig_key = "l2" if is_ps else "lt"
                r_trig_key = "r2" if is_ps else "rt"

                cur_btns = set()
                for bi in range(active_joy.get_numbuttons()):
                    if active_joy.get_button(bi):
                        cur_btns.add(bi)
                for bi in cur_btns - prev_btns:
                    tok = bmap.get(bi)
                    if tok:
                        engine.input_queue.put(("key_press", tok))
                for bi in prev_btns - cur_btns:
                    tok = bmap.get(bi)
                    if tok:
                        engine.input_queue.put(("key_release", tok))
                prev_btns = cur_btns

                if active_joy.get_numhats() > 0:
                    hx, hy = active_joy.get_hat(0)
                    phx, phy = prev_hat
                    for cond, kind, tok in (
                        (hy == 1 and phy != 1, "key_press", "up"),
                        (hy != 1 and phy == 1, "key_release", "up"),
                        (hy == -1 and phy != -1, "key_press", "down"),
                        (hy != -1 and phy == -1, "key_release", "down"),
                        (hx == -1 and phx != -1, "key_press", "left"),
                        (hx != -1 and phx == -1, "key_release", "left"),
                        (hx == 1 and phx != 1, "key_press", "right"),
                        (hx != 1 and phx == 1, "key_release", "right"),
                    ):
                        if cond:
                            engine.input_queue.put((kind, tok))
                    prev_hat = (hx, hy)

                if active_joy.get_numaxes() >= 6:
                    l_ax = 4 if is_ps else 2
                    r_ax = 5
                    lv = active_joy.get_axis(l_ax)
                    rv = active_joy.get_axis(r_ax)
                    l_down = lv > 0.35 if not prev_trig["lt"] else lv > 0.15
                    r_down = rv > 0.35 if not prev_trig["rt"] else rv > 0.15
                    if l_down and not prev_trig["lt"]:
                        engine.input_queue.put(("key_press", l_trig_key))
                    elif not l_down and prev_trig["lt"]:
                        engine.input_queue.put(("key_release", l_trig_key))
                    if r_down and not prev_trig["rt"]:
                        engine.input_queue.put(("key_press", r_trig_key))
                    elif not r_down and prev_trig["rt"]:
                        engine.input_queue.put(("key_release", r_trig_key))
                    prev_trig["lt"] = l_down
                    prev_trig["rt"] = r_down
            except Exception:
                active_joy = None
                engine.gamepad_name = ""
                time.sleep(0.5)
                continue
            time.sleep(0.016)

    threading.Thread(target=gp_loop, daemon=True).start()


def start_listeners(engine: ComboEngine):
    def key_name(k):
        try:
            return k.char.lower() if k.char else None
        except AttributeError:
            return None

    def on_key_press(k):
        if engine.closing:
            return
        name = key_name(k)
        if name:
            engine.input_queue.put(("key_press", name))
        else:
            try:
                s = k.name.lower()
                if s.startswith("f") and s[1:].isdigit():
                    engine.input_queue.put(("special_press", s))
            except AttributeError:
                pass

    def on_key_release(k):
        if engine.closing:
            return
        name = key_name(k)
        if name:
            engine.input_queue.put(("key_release", name))

    def on_click(_x, _y, b, pressed):
        if not engine.closing and b == mouse.Button.left:
            engine.input_queue.put(("mouse_press" if pressed else "mouse_release",))

    def worker():
        while not engine.closing:
            try:
                ev = engine.input_queue.get(timeout=0.05)
                engine.process_event(ev)
            except queue.Empty:
                continue

    threading.Thread(target=worker, daemon=True).start()
    start_gamepad_thread(engine)
    ml = mouse.Listener(on_click=on_click, daemon=True)
    kl = keyboard.Listener(on_press=on_key_press, on_release=on_key_release, daemon=True)
    ml.start()
    kl.start()
    return ml, kl


def apply_windows_dark_titlebar(title, icon_path=None):
    """Windows 10/11 기본 타이틀바를 다크 톤으로 맞추고 앱 아이콘을 적용합니다."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        import time
        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi
        for _ in range(30):
            hwnd = user32.FindWindowW(None, title)
            if hwnd:
                dark = ctypes.c_int(1)
                dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
                dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(dark), ctypes.sizeof(dark))
                cap_color = ctypes.c_int(0x000E0B12)
                dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(cap_color), ctypes.sizeof(cap_color))
                txt_color = ctypes.c_int(0x00F7F5F4)
                dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(txt_color), ctypes.sizeof(txt_color))
                if icon_path and os.path.exists(icon_path):
                    IMAGE_ICON = 1
                    LR_LOADFROMFILE = 0x0010
                    WM_SETICON = 0x0080
                    h_small = user32.LoadImageW(None, icon_path, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
                    h_big = user32.LoadImageW(None, icon_path, IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
                    if h_small:
                        user32.SendMessageW(hwnd, WM_SETICON, 0, h_small)
                    if h_big:
                        user32.SendMessageW(hwnd, WM_SETICON, 1, h_big)
                return
            time.sleep(0.1)
    except Exception:
        pass


def main():
    engine = ComboEngine()
    api = JsApi(engine)
    engine._api = api
    ml, kl = start_listeners(engine)
    start_overlay_thread(engine)

    win_title = "사이클 콤보 어시스트 v1.3"
    main_win = webview.create_window(
        win_title,
        html=MAIN_HTML,
        js_api=api,
        width=1020,
        height=800,
        min_size=(760, 560),
        frameless=False,
        resizable=True,
        background_color="#120B0E",
    )
    engine._main_win = main_win
    icon_path = ensure_app_icon()
    threading.Thread(target=apply_windows_dark_titlebar, args=(win_title, icon_path), daemon=True).start()

    def on_main_closed():
        engine.closing = True
        engine.overlay_wanted = False
        for obj in (ml, kl):
            try:
                obj.stop()
            except Exception:
                pass

    main_win.events.closed += on_main_closed
    try:
        webview.start(debug=False, icon=icon_path)
    except TypeError:
        webview.start(debug=False)


if __name__ == "__main__":
    main()
