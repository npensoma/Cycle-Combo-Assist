import tkinter as tk
from tkinter import ttk, messagebox, colorchooser, filedialog
from pynput import mouse, keyboard
import json, os, re, sys, threading, queue, time, shutil
from datetime import datetime

# 사이클 콤보 어시스트 v0.5
DEFAULT_COMBO = [
    {"key":"e","count":1,"name":"E"}, {"key":"q","count":1,"name":"Q"},
    {"key":"mouse","count":4,"name":"평타"}, {"key":"r","count":1,"name":"R"}
]
BG="#090E18"; PANEL="#111B2B"; PANEL2="#18263A"; TEXT="#EAF6FF"
MUTED="#8195AC"; ACCENT="#55DDF5"; GREEN="#64F0C0"; BORDER="#263B52"
FONT="맑은 고딕"
BASE_DIR=os.path.dirname(sys.executable) if getattr(sys,"frozen",False) else os.path.dirname(os.path.abspath(__file__))
SAVE_DIR=os.path.join(BASE_DIR,"세이브"); os.makedirs(SAVE_DIR,exist_ok=True)
PROFILE_FILE=os.path.join(SAVE_DIR,"combo_profiles.json")
SETTINGS_FILE=os.path.join(SAVE_DIR,"app_settings.json")
STATS_FILE=os.path.join(SAVE_DIR,"combo_stats.json")
combo=[x.copy() for x in DEFAULT_COMBO]
step=0; click_count=0; cycle_number=1; paused=False; closing=False
mouse_press_target=None; key_hold_target=None
input_queue=queue.Queue(); overlay_window=None; overlay_labels=[]; overlay_arrows=[]
overlay_cycle=None; overlay_bar=None; overlay_pct=None; overlay_status=None; overlay_row_widgets=[]
overlay_scale=1; current_profile=None; editor_clipboard=[]
settings_data={"accent":ACCENT,"opacity":0.90,"overlay_scale":1,"hotkey_overlay":"f8","hotkey_reset":"f9","favorites":[],"total_cycles":0,"overlay_x":100,"overlay_y":100,"overlay_show_cycle":True,"overlay_show_sequence":True,"overlay_show_progress":True,"last_game":"","last_combo":""}
stats_data={"by_combo":{},"by_game":{},"recent":[]}

# 저장 및 자료 호환
def load_json(path, default):
    try:
        with open(path,"r",encoding="utf-8") as f: return json.load(f)
    except (OSError,json.JSONDecodeError): return default.copy() if isinstance(default,dict) else default

def save_json(path,data):
    tmp=path+".tmp"
    with open(tmp,"w",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=2)
    os.replace(tmp,path)

def load_profiles():
    d=load_json(PROFILE_FILE,{})
    if not isinstance(d,dict): raise ValueError("저장 파일 형식이 올바르지 않습니다.")
    return d

def save_profiles(d): save_json(PROFILE_FILE,d)
def persist_settings(): save_json(SETTINGS_FILE,settings_data)
def persist_stats(): save_json(STATS_FILE,stats_data)

def load_persistent():
    settings_data.update(load_json(SETTINGS_FILE,{}))
    stats_data.update(load_json(STATS_FILE,{}))
    settings_data["favorites"]=list(settings_data.get("favorites",[]))
    settings_data["opacity"]=max(.35,min(1.0,float(settings_data.get("opacity",.9))))
    settings_data["overlay_scale"]=max(1,min(3,int(settings_data.get("overlay_scale",1))))
    stats_data.setdefault("by_combo",{}); stats_data.setdefault("by_game",{}); stats_data.setdefault("recent",[])

def combo_to_text(items=None):
    out=[]
    for it in (combo if items is None else items):
        k=it["key"]
        if k=="mouse": out.append("평타" if it["count"]==1 else f"평타x{it['count']}")
        elif k=="hold": out.append("평꾹")
        elif k.startswith("hold:"): out.append(f"{k.split(':',1)[1].upper()} 꾹")
        else: out.append(it["name"])
    return ", ".join(out)

def parse_combo(value):
    if not isinstance(value,str) or not value.strip(): raise ValueError("콤보 내용이 비어 있습니다.")
    result=[]
    for part in value.split(","):
        part=part.strip()
        m=re.fullmatch(r"(?:평타|좌클릭|좌)(?:x(\d+))?",part,re.I)
        h=re.fullmatch(r"([a-zA-Z0-9])(?:\s*(?:꾹|홀드))+",part,re.I)
        if m:
            n=int(m.group(1) or 1)
            if not 1<=n<=100: raise ValueError("평타 횟수는 1~100회로 설정해주세요.")
            result.append({"key":"mouse","count":n,"name":"평타"})
        elif part=="평꾹": result.append({"key":"hold","count":1,"name":"평꾹"})
        elif h:
            k=h.group(1).lower(); result.append({"key":f"hold:{k}","count":1,"name":f"{k.upper()} 꾹"})
        elif re.fullmatch(r"[a-zA-Z0-9]",part): result.append({"key":part.lower(),"count":1,"name":part.upper()})
        else: raise ValueError(f"'{part}' 항목을 이해할 수 없습니다.")
    return result

def profile_key(game,name): return f"{game} / {name}"
def get_all_profiles():
    found=[]
    for g,entries in load_profiles().items():
        if isinstance(entries,dict):
            for n,v in entries.items(): found.append((g,n,v))
    return found

def apply_combo(items, profile=None):
    global combo,step,click_count,cycle_number,mouse_press_target,key_hold_target,current_profile,paused
    if not items: raise ValueError("콤보가 비어 있습니다.")
    combo=[x.copy() for x in items]; step=0; click_count=0; cycle_number=1
    mouse_press_target=None; key_hold_target=None; current_profile=profile; paused=False
    if profile:
        settings_data["last_game"],settings_data["last_combo"]=profile
        stats_data.setdefault("recent",[]).insert(0,{"time":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"profile":profile_key(*profile)})
        stats_data["recent"]=stats_data["recent"][:100]
        persist_settings(); persist_stats()
    refresh()

def get_progress():
    if not combo:return 0
    amount=float(step)
    if combo[step]["key"]=="mouse": amount+=click_count/max(1,combo[step]["count"])
    return max(0,min(100,amount/len(combo)*100))

def item_text(it,current=False):
    if it["key"]=="mouse":
        n=it["count"]-(click_count if current else 0)
        return "평타" if n==1 else f"평타 × {n}"
    return it["name"]

def update_sequence(labels,arrows):
    if not combo:return
    for i in range(4):
        it=combo[(step+i)%len(combo)]
        labels[i].config(text=item_text(it,i==0),fg=settings_data["accent"] if i==0 else TEXT,
                         bg="#3B285A" if i==0 else PANEL2)
        if i<3: arrows[i].config(text="›",fg=MUTED)

def update_overlay():
    if not overlay_window or closing:return
    try:
        if settings_data.get("overlay_show_cycle",True): overlay_cycle.config(text=f"반복 {cycle_number:02d}")
        else: overlay_cycle.config(text="")
        if settings_data.get("overlay_show_sequence",True):
            for w in overlay_row_widgets:
                if isinstance(w,tk.Frame): w.pack(side="left",fill="x",expand=True,padx=3*overlay_scale)
                else: w.pack(side="left")
            update_sequence(overlay_labels,overlay_arrows)
        else:
            for w in overlay_row_widgets: w.pack_forget()
        if settings_data.get("overlay_show_progress",True):
            overlay_bar.pack(fill="x",pady=(10,2)); overlay_pct.config(text=f"{get_progress():.0f}%")
            overlay_bar["value"]=get_progress()
        else:
            overlay_bar.pack_forget(); overlay_pct.config(text="")
        if overlay_status: overlay_status.config(text="일시정지" if paused else "실시간 입력 감지")
        if globals().get("overlay_name"):
            overlay_name.config(text=(current_profile[1] if current_profile else "기본 콤보"))
    except (tk.TclError,AttributeError): pass

def refresh_favorites():
    fav_list.delete(0,tk.END)
    try: allp=get_all_profiles()
    except Exception: allp=[]
    valid={profile_key(g,n) for g,n,_ in allp}
    for key in settings_data["favorites"]:
        if key in valid: fav_list.insert(tk.END,key)

def refresh():
    if closing:return
    cycle_label.config(text=f"{cycle_number:02d}")
    stats_value.config(text=f"{int(settings_data.get('total_cycles',0)):,}")
    if 'profile_metric' in globals(): profile_metric.config(text=(current_profile[1] if current_profile else "기본 콤보"))
    if 'steps_metric' in globals(): steps_metric.config(text=str(len(combo)))
    update_sequence(main_labels,main_arrows)
    pct=get_progress(); progress_bar["value"]=pct; progress_text.config(text=f"{pct:.0f}%")
    progress_detail.config(text=f"현재 단계  {step+1} / {len(combo)}")
    pause_button.config(text="▶  이어하기" if paused else "Ⅱ  일시정지")
    status_label.config(text="일시정지 상태입니다." if paused else "키보드와 마우스 입력을 기다리고 있습니다.")
    update_overlay()

def record_cycle():
    settings_data["total_cycles"]=int(settings_data.get("total_cycles",0))+1
    ident=profile_key(*current_profile) if current_profile else "현재 콤보"
    stats_data["by_combo"][ident]=int(stats_data["by_combo"].get(ident,0))+1
    if current_profile:
        g=current_profile[0]; stats_data["by_game"][g]=int(stats_data["by_game"].get(g,0))+1
    stats_data["recent"].insert(0,{"time":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"profile":ident})
    stats_data["recent"]=stats_data["recent"][:100]
    persist_settings(); persist_stats()

def advance():
    global step,click_count,mouse_press_target,key_hold_target,cycle_number
    if closing or paused or not combo:return
    step+=1; click_count=0; mouse_press_target=None; key_hold_target=None
    if step>=len(combo): step=0; cycle_number+=1; record_cycle()
    refresh()

def reset_progress():
    global step,click_count,cycle_number,mouse_press_target,key_hold_target
    step=0; click_count=0; cycle_number=1; mouse_press_target=None; key_hold_target=None; refresh()

def toggle_pause():
    global paused,mouse_press_target,key_hold_target
    paused=not paused; mouse_press_target=None; key_hold_target=None; refresh()

def key_press_input(k):
    global key_hold_target
    if closing or paused or not combo:return
    current=combo[step]["key"]
    if current==k: advance()
    elif current==f"hold:{k}": key_hold_target=(k,step)

def key_release_input(k):
    global key_hold_target
    if paused or not key_hold_target:return
    target,idx=key_hold_target
    if target!=k:return
    key_hold_target=None
    if idx==step and combo[step]["key"]==f"hold:{k}": advance()

def mouse_press_input(x,y):
    global mouse_press_target
    if closing or paused or not combo:return
    if overlay_window:
        try:
            if overlay_window.winfo_exists() and overlay_window.winfo_rootx()<=x<=overlay_window.winfo_rootx()+overlay_window.winfo_width() and overlay_window.winfo_rooty()<=y<=overlay_window.winfo_rooty()+overlay_window.winfo_height():
                mouse_press_target=None; return
        except tk.TclError: pass
    k=combo[step]["key"]; mouse_press_target=(k,step) if k in ("mouse","hold") else None

def mouse_release_input(x,y):
    global mouse_press_target,click_count
    target=mouse_press_target; mouse_press_target=None
    if paused or not target or target[1]!=step:return
    if target[0]=="hold" and combo[step]["key"]=="hold": advance()
    elif target[0]=="mouse" and combo[step]["key"]=="mouse":
        click_count+=1
        if click_count>=combo[step]["count"]: advance()
        else: refresh()

def key_name(k):
    try:return k.char.lower() if k.char else None
    except AttributeError:return None

def on_key_press(k):
    if closing:return
    name=key_name(k)
    if name: input_queue.put(("key_press",name))
    else:
        try:
            s=k.name.lower()
            if s.startswith("f") and s[1:].isdigit(): input_queue.put(("special_press",s))
        except AttributeError: pass

def on_key_release(k):
    if closing:return
    name=key_name(k)
    if name: input_queue.put(("key_release",name))

def on_click(x,y,b,pressed):
    if not closing and b==mouse.Button.left: input_queue.put(("mouse_press" if pressed else "mouse_release",x,y))

def process_queue():
    if closing:return
    try:
        for _ in range(250):
            try:e=input_queue.get_nowait()
            except queue.Empty:break
            if e[0]=="key_press":key_press_input(e[1])
            elif e[0]=="key_release":key_release_input(e[1])
            elif e[0]=="mouse_press":mouse_press_input(e[1],e[2])
            elif e[0]=="mouse_release":mouse_release_input(e[1],e[2])
            elif e[0]=="special_press":
                if e[1]==settings_data.get("hotkey_overlay","f8"):toggle_overlay()
                elif e[1]==settings_data.get("hotkey_reset","f9"):reset_progress()
    except tk.TclError:return
    if not closing:root.after(10,process_queue)

# 사용자 테마: 원본 색상을 기준으로 관련 UI 색상을 함께 변경합니다.
THEME_DEFAULTS = {
    "background": "#080A16", "panel": "#12152A", "secondary": "#24213B",
    "text": "#F4F1FF", "muted": "#9290B0", "accent": "#A879FF",
    "success": "#5CE6C2", "border": "#302B4D", "pink": "#F06BB8",
    "titlebar": "#0D0D20", "overlay": "#0D1725"
}
THEME_LABELS = {"background":"전체 배경", "panel":"패널 배경", "secondary":"버튼·보조 배경",
    "text":"기본 글자", "muted":"보조 글자", "accent":"강조·진행률", "success":"완료·상태",
    "border":"테두리", "pink":"보조 강조", "titlebar":"제목 표시줄·메뉴", "overlay":"오버레이 배경"}
# 색상별 기본 팔레트와 연동되는 보조 색상
THEME_GROUPS = {
    "background":["#080A16", "#090E18"],
    "panel":["#12152A", "#111B2B", "#15152A", "#17152C"],
    "secondary":["#24213B", "#18263A", "#28223F", "#3B285A", "#211638", "#211A37", "#60428B"],
    "text":["#F4F1FF", "#EAF6FF", "#FFFFFF", "#E5C9FF", "#D0B7FF", "#FF9BCB"],
    "muted":["#9290B0", "#8195AC", "#B7AECF", "#75678E"],
    "accent":["#A879FF", "#55DDF5", "#65449A"],
    "success":["#5CE6C2", "#64F0C0"],
    "border":["#302B4D", "#263B52", "#51406F", "#30264A"],
    "pink":["#F06BB8", "#702B50", "#65333B", "#93434D"],
    "titlebar":["#0D0D20", "#0D0E20"], "overlay":["#0D1725"]
}
def valid_hex(value):
    return isinstance(value,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",value) is not None

def theme_color(original):
    for key, shades in THEME_GROUPS.items():
        if original not in shades: continue
        chosen=active_theme.get(key, THEME_DEFAULTS[key])
        if not valid_hex(chosen) or chosen.upper()==THEME_DEFAULTS[key]: return original
        if original==THEME_DEFAULTS[key]: return chosen
        # 원래 색상의 명암 차이를 새 색상에 반영
        base=THEME_DEFAULTS[key]
        rgb=[int(chosen[i:i+2],16) for i in (1,3,5)]
        old=[int(original[i:i+2],16) for i in (1,3,5)]
        ref=[int(base[i:i+2],16) for i in (1,3,5)]
        return "#%02X%02X%02X" % tuple(max(0,min(255,r+o-b)) for r,o,b in zip(rgb,old,ref))
    return original

settings_data.update(load_json(SETTINGS_FILE,{}))
active_theme = dict(settings_data.get("ui_theme", {})) if isinstance(settings_data.get("ui_theme", {}),dict) else {}
# 이전 버전의 강조 색상 설정도 유지
if "accent" not in active_theme and settings_data.get("accent") != "#55DDF5":
    active_theme["accent"] = settings_data.get("accent")

# 화면 기본 구성 - v0.5 Cyber Arena 스타일
root=tk.Tk(); root.title("사이클 콤보 어시스트 v0.5"); root.geometry("1180x820"); root.minsize(1000,720); root.configure(bg=BG)
# 딥 네이비 + 퍼플/핑크 네온 테마
BG=theme_color('#080A16'); PANEL=theme_color('#12152A'); PANEL2=theme_color('#24213B'); TEXT=theme_color('#F4F1FF')
MUTED=theme_color('#9290B0'); ACCENT=theme_color('#A879FF'); GREEN=theme_color('#5CE6C2'); BORDER=theme_color('#302B4D')
PINK=theme_color('#F06BB8')
window_state={"max":False,"geo":"1180x820"}
titlebar=tk.Frame(root,bg=theme_color('#0D0D20'),height=38,highlightthickness=1,highlightbackground=BORDER); titlebar.pack(fill="x"); titlebar.pack_propagate(False)
tk.Label(titlebar,text="◈  사이클 콤보 어시스트",font=("Segoe UI",9,"bold"),fg=ACCENT,bg=theme_color('#0D0D20')).pack(side="left",padx=16)
controls=tk.Frame(titlebar,bg=theme_color('#0D0D20')); controls.pack(side="right",fill="y")
def title_btn(t,cmd,hover=theme_color('#30264A'),fg=TEXT):
    b=tk.Button(controls,text=t,command=cmd,font=("Segoe UI Symbol",10),fg=fg,bg=theme_color('#0D0D20'),activebackground=hover,relief="flat",bd=0,width=5); b.pack(side="left",fill="y")
    b.bind("<Enter>",lambda e:b.config(bg=hover)); b.bind("<Leave>",lambda e:b.config(bg=theme_color('#0D0D20'))); return b
def minimize():
    # 기본 Windows 창 상태를 유지해 작업 표시줄과 Alt+Tab에 표시되도록 한다.
    root.iconify()
def maximize():
    if not window_state["max"]:
        window_state["geo"]=root.geometry(); root.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0"); window_state["max"]=True; maxbtn.config(text="❐")
    else: root.geometry(window_state["geo"]); window_state["max"]=False; maxbtn.config(text="□")
title_btn("—",minimize); maxbtn=title_btn("□",maximize); title_btn("×",lambda:close_app(),theme_color('#702B50'),theme_color('#FF9BCB'))
drag={"x":0,"y":0}
def drag_start(e):
    if not window_state["max"]: drag.update(x=e.x_root-root.winfo_x(),y=e.y_root-root.winfo_y())
def drag_move(e):
    if not window_state["max"]: root.geometry(f"+{e.x_root-drag['x']}+{e.y_root-drag['y']}")
for w in (titlebar,titlebar.winfo_children()[0]): w.bind("<ButtonPress-1>",drag_start); w.bind("<B1-Motion>",drag_move)
style=ttk.Style(); style.theme_use("clam")
style.configure("Dark.TCombobox",fieldbackground=PANEL2,background=PANEL2,foreground=TEXT,arrowcolor=TEXT,bordercolor=BORDER,padding=7)
# 읽기 전용 콤보박스는 Windows/ttk 상태별 기본색을 덮어쓴다.
style.map("Dark.TCombobox",
    fieldbackground=[("readonly", PANEL2), ("disabled", PANEL)],
    foreground=[("disabled", MUTED), ("readonly", TEXT)],
    background=[("active", PANEL), ("readonly", PANEL2)],
    arrowcolor=[("disabled", MUTED), ("readonly", TEXT)],
    selectbackground=[("readonly", PANEL2)],
    selectforeground=[("readonly", TEXT)])
# 펼쳐지는 목록에도 테마 색상을 적용한다.
root.option_add("*TCombobox*Listbox.background", PANEL2)
root.option_add("*TCombobox*Listbox.foreground", TEXT)
root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
root.option_add("*TCombobox*Listbox.selectForeground", theme_color('#FFFFFF'))

style.configure("Accent.Horizontal.TProgressbar",troughcolor=theme_color('#28223F'),background=ACCENT,bordercolor=theme_color('#28223F'),thickness=12)
def label(parent,text,size=10,color=TEXT,bold=False,bg=None,**kw): return tk.Label(parent,text=text,font=(FONT,size,"bold" if bold else "normal"),fg=color,bg=bg or parent.cget("bg"),**kw)
def lighten(color):
    """밝은 hover 색상을 계산한다."""
    try:
        r, g, b = (int(color[i:i+2], 16) for i in (1, 3, 5))
        return "#%02x%02x%02x" % (min(255, r+20), min(255, g+20), min(255, b+20))
    except (ValueError, TypeError, IndexError):
        return color

def button(parent,text,cmd,primary=False,**kw):
    c=ACCENT if primary else PANEL2
    b=tk.Button(parent,text=text,command=cmd,font=(FONT,9,"bold" if primary else "normal"),fg=theme_color('#FFFFFF') if primary else TEXT,bg=c,activebackground=lighten(c),activeforeground=theme_color('#FFFFFF'),relief="flat",bd=0,cursor="hand2",padx=12,pady=9,**kw)
    b.bind("<Enter>",lambda e:b.config(bg=lighten(c))); b.bind("<Leave>",lambda e:b.config(bg=c)); return b
def card(p,bg=PANEL): return tk.Frame(p,bg=bg,highlightthickness=1,highlightbackground=BORDER)

app=tk.Frame(root,bg=BG); app.pack(fill="both",expand=True)
sidebar=tk.Frame(app,bg=theme_color('#0D0E20'),width=218,highlightthickness=1,highlightbackground=BORDER); sidebar.pack(side="left",fill="y"); sidebar.pack_propagate(False)
brand=tk.Frame(sidebar,bg=theme_color('#0D0E20')); brand.pack(fill="x",padx=19,pady=(24,28))
label(brand,"◈  사이클",18,ACCENT,True,bg=theme_color('#0D0E20')).pack(anchor="w")
label(brand,"콤보 도우미",9,TEXT,True,bg=theme_color('#0D0E20')).pack(anchor="w",pady=(2,0))
label(brand,"입력 추적 시스템",7,MUTED,True,bg=theme_color('#0D0E20')).pack(anchor="w",pady=(8,0))
label(sidebar,"주요 메뉴",8,MUTED,True,bg=theme_color('#0D0E20')).pack(anchor="w",padx=20,pady=(0,8))
def nav_item(text,cmd,active=False):
    b=tk.Button(sidebar,text=("▰   " if active else "›    ")+text,command=cmd,anchor="w",font=(FONT,10,"bold" if active else "normal"),fg=ACCENT if active else MUTED,bg=theme_color('#211A37') if active else theme_color('#0D0E20'),activebackground=theme_color('#211A37'),activeforeground=TEXT,relief="flat",bd=0,cursor="hand2",padx=18,pady=12)
    b.pack(fill="x",padx=10,pady=2)
    b.bind("<Enter>",lambda e:b.config(bg=theme_color('#211A37'),fg=TEXT)); b.bind("<Leave>",lambda e:b.config(bg=theme_color('#211A37') if active else theme_color('#0D0E20'),fg=ACCENT if active else MUTED))
    return b
nav_item("대시보드",lambda:None,True)
nav_item("콤보 편집",lambda:open_combo_editor())
nav_item("게임 프로필",lambda:open_profile_manager())
nav_item("통계 분석",lambda:open_stats())
nav_item("환경 설정",lambda:open_preferences())
side_spacer=tk.Frame(sidebar,bg=theme_color('#0D0E20')); side_spacer.pack(fill="both",expand=True)
side_status=card(sidebar,theme_color('#17152C')); side_status.pack(fill="x",padx=13,pady=15)
label(side_status,"시스템 상태",8,MUTED,True,bg=theme_color('#17152C')).pack(anchor="w",padx=12,pady=(10,3))
label(side_status,"●  입력 감지 준비 완료",8,GREEN,True,bg=theme_color('#17152C')).pack(anchor="w",padx=12,pady=(0,10))

content=tk.Frame(app,bg=BG); content.pack(side="left",fill="both",expand=True)
top=tk.Frame(content,bg=BG); top.pack(fill="x",padx=28,pady=(20,13))
top_left=tk.Frame(top,bg=BG); top_left.pack(side="left")
label(top_left,"통합 제어실",9,ACCENT,True,bg=BG).pack(anchor="w")
label(top_left,"콤보 대시보드",22,TEXT,True,bg=BG).pack(anchor="w",pady=(3,0))
top_right=tk.Frame(top,bg=BG); top_right.pack(side="right")
label(top_right,"● 실시간 추적 중",8,GREEN,True,bg=BG).pack(anchor="e")
label(top_right,"실시간 입력 감지 시스템",9,MUTED,bg=BG).pack(anchor="e",pady=(4,0))

hero=tk.Frame(content,bg=theme_color('#211638'),highlightthickness=1,highlightbackground=theme_color('#65449A')); hero.pack(fill="x",padx=28,pady=(0,13))
hero_inner=tk.Frame(hero,bg=theme_color('#211638')); hero_inner.pack(fill="x",padx=22,pady=16)
hero_left=tk.Frame(hero_inner,bg=theme_color('#211638')); hero_left.pack(side="left",fill="both",expand=True)
label(hero_left,"현재 작업   /   사용 중인 콤보",8,theme_color('#D0B7FF'),True,bg=theme_color('#211638')).pack(anchor="w")
label(hero_left,"전투 흐름을 놓치지 마세요",18,TEXT,True,bg=theme_color('#211638')).pack(anchor="w",pady=(6,4))
label(hero_left,"키보드와 마우스 입력을 감지해 콤보 진행 상황을 실시간으로 추적합니다.",9,theme_color('#B7AECF'),bg=theme_color('#211638')).pack(anchor="w")
hero_right=tk.Frame(hero_inner,bg=theme_color('#211638')); hero_right.pack(side="right",padx=(12,0))
cycle_label=label(hero_right,"01",32,theme_color('#E5C9FF'),True,bg=theme_color('#211638')); cycle_label.pack(anchor="e")
label(hero_right,"현재 반복 횟수",8,theme_color('#D0B7FF'),True,bg=theme_color('#211638')).pack(anchor="e")

stats_row=tk.Frame(content,bg=BG); stats_row.pack(fill="x",padx=28,pady=(0,13))
def metric(parent,kicker,value,color,sub):
    box=card(parent); box.pack(side="left",fill="both",expand=True,padx=(0,9))
    inner=tk.Frame(box,bg=PANEL); inner.pack(fill="both",expand=True,padx=13,pady=10)
    label(inner,kicker,8,MUTED,True,bg=PANEL).pack(anchor="w")
    val=label(inner,value,20,color,True,bg=PANEL); val.pack(anchor="w",pady=(4,1))
    label(inner,sub,8,MUTED,bg=PANEL).pack(anchor="w")
    return val
stats_value=metric(stats_row,"누적 완료 횟수","0",GREEN,"누적 완료 횟수")
profile_metric=metric(stats_row,"현재 프로필","기본 콤보",ACCENT,"현재 적용 중인 콤보")
steps_metric=metric(stats_row,"콤보 단계 수",str(len(combo)),PINK,"등록된 입력 단계")

main_area=tk.Frame(content,bg=BG); main_area.pack(fill="both",expand=True,padx=28,pady=(0,12))
main_left=tk.Frame(main_area,bg=BG); main_left.pack(side="left",fill="both",expand=True,padx=(0,11))
main_right=tk.Frame(main_area,bg=BG,width=260); main_right.pack(side="right",fill="y"); main_right.pack_propagate(False)
progress_card=card(main_left); progress_card.pack(fill="x",pady=(0,11))
pi=tk.Frame(progress_card,bg=PANEL,padx=17,pady=13); pi.pack(fill="x")
pt=tk.Frame(pi,bg=PANEL); pt.pack(fill="x")
label(pt,"콤보 진행 상황",9,TEXT,True,bg=PANEL).pack(side="left")
progress_text=label(pt,"0%",11,ACCENT,True,bg=PANEL); progress_text.pack(side="right")
progress_bar=ttk.Progressbar(pi,style="Accent.Horizontal.TProgressbar",maximum=100); progress_bar.pack(fill="x",pady=10)
progress_detail=label(pi,"현재 단계  1 / 4",9,MUTED,bg=PANEL); progress_detail.pack(anchor="w")
sc=card(main_left); sc.pack(fill="both",expand=True)
si=tk.Frame(sc,bg=PANEL,padx=17,pady=13); si.pack(fill="both",expand=True)
label(si,"입력 순서",9,TEXT,True,bg=PANEL).pack(anchor="w")
label(si,"현재 수행할 단계가 보라색으로 강조됩니다.",8,MUTED,bg=PANEL).pack(anchor="w",pady=(4,10))
seq=tk.Frame(si,bg=PANEL); seq.pack(fill="x"); main_labels=[]; main_arrows=[]
for i in range(4):
    tile=tk.Frame(seq,bg=PANEL2,padx=5,pady=15,highlightthickness=1,highlightbackground=theme_color('#51406F')); tile.pack(side="left",fill="x",expand=True,padx=3)
    lab=label(tile,"—",13,TEXT,True,bg=PANEL2); lab.pack(); main_labels.append(lab)
    if i<3:
        ar=label(seq,"›",16,theme_color('#75678E'),True,bg=PANEL); ar.pack(side="left"); main_arrows.append(ar)
status_card=card(main_left,theme_color('#15152A')); status_card.pack(fill="x",pady=(11,0))
status_inner=tk.Frame(status_card,bg=theme_color('#15152A'),padx=13,pady=9); status_inner.pack(fill="x")
status_label=label(status_inner,"●  키보드와 마우스 입력을 기다리고 있습니다.",9,MUTED,bg=theme_color('#15152A')); status_label.pack(side="left")
quick=card(main_right); quick.pack(fill="x",pady=(0,11))
qi=tk.Frame(quick,bg=PANEL,padx=13,pady=12); qi.pack(fill="x")
label(qi,"빠른 실행",9,ACCENT,True,bg=PANEL).pack(anchor="w",pady=(0,8))
button(qi,"✦  콤보 편집",lambda:open_combo_editor(),True).pack(fill="x",pady=3)
button(qi,"▤  저장 콤보 관리",lambda:open_profile_manager()).pack(fill="x",pady=3)
pause_button=button(qi,"Ⅱ  일시정지",toggle_pause); pause_button.pack(fill="x",pady=3)
button(qi,"↻  진행 초기화",reset_progress).pack(fill="x",pady=3)
button(qi,"◉  오버레이 켜기 / 끄기",lambda:toggle_overlay()).pack(fill="x",pady=3)
favcard=card(main_right); favcard.pack(fill="both",expand=True)
fi=tk.Frame(favcard,bg=PANEL,padx=12,pady=12); fi.pack(fill="both",expand=True)
label(fi,"즐겨찾기 콤보",9,ACCENT,True,bg=PANEL).pack(anchor="w")
fav_list=tk.Listbox(fi,font=(FONT,9),bg=PANEL2,fg=TEXT,selectbackground=ACCENT,relief="flat",highlightthickness=0,height=5); fav_list.pack(fill="both",expand=True,pady=8)
button(fi,"선택 콤보 불러오기",lambda:load_favorite(),True).pack(fill="x",pady=2)
button(fi,"현재 콤보 즐겨찾기",lambda:toggle_current_favorite()).pack(fill="x",pady=2)
footer=tk.Frame(content,bg=BG); footer.pack(fill="x",padx=28,pady=(0,9))
label(footer,"사이클 콤보 어시스트  •  v0.5 ",8,MUTED).pack(side="left")
label(footer,"오버레이는 끌어서 이동할 수 있습니다.",8,MUTED).pack(side="right")

# 오버레이에서 저장된 콤보를 순서대로 변경

def next_overlay_combo():
    # 저장 콤보를 검색하고 직접 선택하는 작은 목록 창
    global overlay_picker
    if overlay_picker is not None:
        try:
            if overlay_picker.winfo_exists():
                overlay_picker.lift(); overlay_picker.focus_force(); return
        except tk.TclError: pass
    try:
        profiles = sorted(get_all_profiles(), key=lambda p: (p[0].casefold(), p[1].casefold()))
    except Exception as ex:
        messagebox.showerror("목록 읽기 오류", str(ex), parent=root); return
    if not profiles:
        messagebox.showinfo("콤보 선택", "저장된 콤보가 없습니다.", parent=root); return
    win = tk.Toplevel(root); overlay_picker = win
    win.title("콤보 선택"); win.configure(bg=BG); win.attributes("-topmost", True)
    win.geometry("440x420"); win.minsize(340, 280)
    def close():
        global overlay_picker
        overlay_picker = None
        win.destroy()
    win.protocol("WM_DELETE_WINDOW", close)
    win.bind("<Escape>", lambda e: close())
    label(win,"저장 콤보 선택",16,TEXT,True).pack(anchor="w",padx=16,pady=(14,3))
    label(win,"게임 이름 또는 콤보 이름으로 검색하세요.",9,MUTED).pack(anchor="w",padx=16,pady=(0,8))
    query = tk.StringVar()
    entry = tk.Entry(win,textvariable=query,bg=PANEL2,fg=TEXT,insertbackground=TEXT,relief="flat",font=(FONT,10))
    entry.pack(fill="x",padx=16,ipady=6,pady=(0,8))
    area = tk.Frame(win,bg=BG); area.pack(fill="both",expand=True,padx=16)
    sb = ttk.Scrollbar(area,orient="vertical"); sb.pack(side="right",fill="y")
    lb = tk.Listbox(area,bg=PANEL,fg=TEXT,selectbackground=ACCENT,relief="flat",highlightthickness=0,font=(FONT,10),exportselection=False,yscrollcommand=sb.set)
    lb.pack(side="left",fill="both",expand=True); sb.config(command=lb.yview)
    visible = []
    def refill(*_):
        q=query.get().strip().casefold(); lb.delete(0,tk.END); visible.clear()
        for item in profiles:
            g,n,_value=item
            if q and q not in (g+" "+n).casefold(): continue
            visible.append(item)
            lb.insert(tk.END, f"{g}  /  {n}")
            if current_profile == (g,n): lb.selection_set(len(visible)-1); lb.see(len(visible)-1)
    def choose(_=None):
        sel=lb.curselection()
        if not sel or sel[0]>=len(visible): return
        g,n,value=visible[sel[0]]
        try:
            apply_combo(parse_combo(value),(g,n)); close()
        except Exception as ex: messagebox.showerror("콤보 변경 오류",str(ex),parent=win)
    query.trace_add("write",refill)
    lb.bind("<Double-Button-1>",choose); lb.bind("<Return>",choose)
    row=tk.Frame(win,bg=BG); row.pack(fill="x",padx=16,pady=12)
    button(row,"선택 적용",choose,True).pack(side="left",fill="x",expand=True,padx=(0,4))
    button(row,"닫기",close).pack(side="left",fill="x",expand=True)
    refill(); entry.focus_set()

overlay_picker = None

# 오버레이
def toggle_overlay():
    global overlay_window,overlay_labels,overlay_arrows,overlay_cycle,overlay_bar,overlay_pct,overlay_status,overlay_row_widgets
    if overlay_window:
        try:
            settings_data["overlay_x"]=overlay_window.winfo_x(); settings_data["overlay_y"]=overlay_window.winfo_y(); persist_settings(); overlay_window.destroy()
        except tk.TclError: pass
        overlay_window=None; overlay_labels=[]; overlay_arrows=[]; return
    s=overlay_scale; x=int(settings_data.get("overlay_x",100)); y=int(settings_data.get("overlay_y",100))
    overlay_window=tk.Toplevel(root); overlay_window.overrideredirect(True); overlay_window.attributes("-topmost",True); overlay_window.attributes("-alpha",settings_data["opacity"]); overlay_window.configure(bg=settings_data["accent"])
    overlay_window.geometry(f"{500*s}x{260*s}+{x}+{y}")
    shell=tk.Frame(overlay_window,bg=settings_data["accent"],padx=s,pady=s); shell.pack(fill="both",expand=True)
    inner=tk.Frame(shell,bg=theme_color('#0D1725'),padx=15*s,pady=10*s); inner.pack(fill="both",expand=True)
    footer_overlay=tk.Frame(inner,bg=theme_color('#0D1725')); footer_overlay.pack(side="bottom",fill="x")
    top=tk.Frame(inner,bg=theme_color('#0D1725')); top.pack(fill="x")
    label(top,"◈  사이클 콤보 어시스트",9*s,settings_data["accent"],True,bg=theme_color('#0D1725')).pack(side="left")
    switch_button=tk.Button(footer_overlay,text="콤보 변경 ›",command=next_overlay_combo,
        font=(FONT,9*s,"bold"),fg=TEXT,bg=theme_color('#3B285A'),activebackground=theme_color('#60428B'),
        activeforeground=TEXT,relief="flat",bd=0,cursor="hand2",takefocus=False,padx=8*s,pady=2*s)
    close_button=tk.Button(top,text="×",command=toggle_overlay,
        font=(FONT,12*s,"bold"),fg=TEXT,bg=theme_color('#65333B'),activebackground=theme_color('#93434D'),
        activeforeground=TEXT,relief="flat",bd=0,cursor="hand2",takefocus=False,padx=7*s,pady=0)
    close_button.pack(side="right",padx=(5*s,0))
    overlay_status=label(top,"실시간 입력 감지",8*s,GREEN,True,bg=theme_color('#0D1725')); overlay_status.pack(side="right")
    mid=tk.Frame(inner,bg=theme_color('#0D1725')); mid.pack(fill="x",pady=7)
    overlay_cycle=label(mid,"반복 01",22*s,TEXT,True,bg=theme_color('#0D1725')); overlay_cycle.pack(side="left")
    overlay_name=label(mid,"",9*s,MUTED,True,bg=theme_color('#0D1725')); overlay_name.pack(side="left",padx=8*s)
    globals()["overlay_name"]=overlay_name
    overlay_pct=label(mid,"0%",10*s,settings_data["accent"],True,bg=theme_color('#0D1725')); overlay_pct.pack(side="right")
    row=tk.Frame(inner,bg=theme_color('#0D1725')); row.pack(fill="x"); overlay_labels=[]; overlay_arrows=[]; overlay_row_widgets=[]
    for i in range(4):
        tile=tk.Frame(row,bg=PANEL2,padx=6*s,pady=11*s,highlightthickness=1,highlightbackground=BORDER); tile.pack(side="left",fill="x",expand=True,padx=3*s)
        l=label(tile,"—",12*s,TEXT,True,bg=PANEL2); l.pack(); overlay_labels.append(l); overlay_row_widgets.append(tile)
        if i<3:
            a=label(row,"›",14*s,MUTED,True,bg=theme_color('#0D1725')); a.pack(side="left"); overlay_arrows.append(a); overlay_row_widgets.append(a)
    overlay_bar=ttk.Progressbar(inner,style="Accent.Horizontal.TProgressbar",maximum=100); overlay_bar.pack(fill="x",pady=(9,2))
    d={"x":0,"y":0}
    def start(e): d.update(x=e.x_root-overlay_window.winfo_x(),y=e.y_root-overlay_window.winfo_y())
    def move(e):
        if overlay_window: overlay_window.geometry(f"+{e.x_root-d['x']}+{e.y_root-d['y']}")
    for w in (overlay_window,shell,inner,top,mid,row): w.bind("<Button-1>",start); w.bind("<B1-Motion>",move)
    switch_button.pack(side="right",padx=(0,2*s),pady=(4*s,0))
    update_overlay()

def open_theme_editor(parent):
    win=tk.Toplevel(parent); win.title("UI 색상 커스텀"); win.geometry("480x650"); win.minsize(400,450); win.configure(bg=BG)
    label(win,"UI 색상 커스텀",17,TEXT,True).pack(pady=(12,4))
    label(win,"색상을 선택한 뒤 저장하고 프로그램을 다시 실행하세요.",9,MUTED).pack(pady=(0,8))
    holder=tk.Frame(win,bg=BG); holder.pack(fill="both",expand=True,padx=14)
    canvas=tk.Canvas(holder,bg=BG,highlightthickness=0); scroll=ttk.Scrollbar(holder,orient="vertical",command=canvas.yview)
    scroll.pack(side="right",fill="y"); canvas.pack(side="left",fill="both",expand=True); canvas.configure(yscrollcommand=scroll.set)
    body=tk.Frame(canvas,bg=BG); item=canvas.create_window((0,0),window=body,anchor="nw")
    body.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>",lambda e:canvas.itemconfigure(item,width=e.width))
    saved=settings_data.get("ui_theme",{}); saved=saved if isinstance(saved,dict) else {}
    values={k:(saved.get(k,active_theme.get(k,v)) if valid_hex(saved.get(k,active_theme.get(k,v))) else v) for k,v in THEME_DEFAULTS.items()}
    swatches={}
    def pick(k):
        col=colorchooser.askcolor(color=values[k],parent=win)[1]
        if col:
            values[k]=col.upper(); swatches[k].config(bg=col,text=col.upper())
    for k in THEME_DEFAULTS:
        row=tk.Frame(body,bg=PANEL,padx=10,pady=5); row.pack(fill="x",pady=2)
        label(row,THEME_LABELS[k],10,TEXT,True,bg=PANEL).pack(side="left")
        b=tk.Button(row,text=values[k],bg=values[k],fg="#FFFFFF",width=12,command=lambda key=k:pick(key)); b.pack(side="right"); swatches[k]=b
    def reset():
        for k,v in THEME_DEFAULTS.items(): values[k]=v; swatches[k].config(bg=v,text=v)
    def save():
        settings_data["ui_theme"]=dict(values); settings_data["accent"]=values["accent"]; persist_settings()
        messagebox.showinfo("색상 저장 완료","색상 설정을 저장했습니다. 프로그램을 종료한 뒤 다시 실행하면 적용됩니다.",parent=win); win.destroy()
    foot=tk.Frame(win,bg=BG); foot.pack(fill="x",padx=14,pady=10)
    button(foot,"기본 색상 복원",reset).pack(side="left")
    button(foot,"색상 저장",save,True).pack(side="right")

def open_preferences():
    win=tk.Toplevel(root); win.title("환경 설정"); win.geometry("500x650"); win.configure(bg=BG); win.resizable(True,True)
    label(win,"환경 설정",18,TEXT,True).pack(pady=(18,10))
    footer=tk.Frame(win,bg=BG); footer.pack(side="bottom",fill="x",padx=22,pady=12)
    holder=tk.Frame(win,bg=BG); holder.pack(fill="both",expand=True,padx=22)
    canvas=tk.Canvas(holder,bg=BG,highlightthickness=0)
    scrollbar=ttk.Scrollbar(holder,orient="vertical",command=canvas.yview)
    scrollbar.pack(side="right",fill="y"); canvas.pack(side="left",fill="both",expand=True)
    canvas.configure(yscrollcommand=scrollbar.set)
    area=tk.Frame(canvas,bg=BG); area_id=canvas.create_window((0,0),window=area,anchor="nw")
    area.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>",lambda e:canvas.itemconfigure(area_id,width=e.width))
    c=card(area); c.pack(fill="x",pady=5); f=tk.Frame(c,bg=PANEL,padx=13,pady=12); f.pack(fill="x")
    label(f,"UI 전체 색상",10,TEXT,True,bg=PANEL).pack(anchor="w")
    button(f,"UI 색상 커스텀",lambda:open_theme_editor(win)).pack(anchor="w",pady=5)
    c=card(area); c.pack(fill="x",pady=5); f=tk.Frame(c,bg=PANEL,padx=13,pady=12); f.pack(fill="x")
    op=label(f,f"오버레이 투명도 {int(settings_data['opacity']*100)}%",10,TEXT,True,bg=PANEL); op.pack(anchor="w")
    def opacity(v):
        settings_data["opacity"]=float(v); op.config(text=f"오버레이 투명도 {int(float(v)*100)}%")
        if overlay_window: overlay_window.attributes("-alpha",float(v))
    tk.Scale(f,from_=.35,to=1,resolution=.05,orient="horizontal",showvalue=False,command=opacity,bg=PANEL,fg=TEXT,troughcolor=PANEL2,highlightthickness=0).pack(fill="x")
    c=card(area); c.pack(fill="x",pady=5); f=tk.Frame(c,bg=PANEL,padx=13,pady=12); f.pack(fill="x")
    label(f,"오버레이 크기",10,TEXT,True,bg=PANEL).pack(anchor="w")
    size=tk.StringVar(value=f"{overlay_scale}배"); ttk.Combobox(f,textvariable=size,values=["1배","2배","3배"],state="readonly",style="Dark.TCombobox",width=8).pack(anchor="w",pady=5)
    c=card(area); c.pack(fill="x",pady=5); f=tk.Frame(c,bg=PANEL,padx=13,pady=12); f.pack(fill="x")
    label(f,"오버레이 표시 항목",10,TEXT,True,bg=PANEL).pack(anchor="w")
    show_cycle=tk.BooleanVar(value=settings_data.get("overlay_show_cycle",True)); show_seq=tk.BooleanVar(value=settings_data.get("overlay_show_sequence",True)); show_prog=tk.BooleanVar(value=settings_data.get("overlay_show_progress",True))
    for txt,var in [("반복 횟수",show_cycle),("콤보 순서",show_seq),("진행률",show_prog)]: tk.Checkbutton(f,text=txt,variable=var,bg=PANEL,fg=TEXT,selectcolor=PANEL2,activebackground=PANEL,activeforeground=TEXT).pack(anchor="w")
    c=card(area); c.pack(fill="x",pady=5); f=tk.Frame(c,bg=PANEL,padx=13,pady=12); f.pack(fill="x")
    label(f,"단축키",10,TEXT,True,bg=PANEL).pack(anchor="w")
    ov=tk.StringVar(value=settings_data.get("hotkey_overlay","f8").upper()); rs=tk.StringVar(value=settings_data.get("hotkey_reset","f9").upper())
    r=tk.Frame(f,bg=PANEL); r.pack(fill="x",pady=3); label(r,"오버레이 켜기/끄기",9,MUTED,bg=PANEL).pack(side="left"); ttk.Combobox(r,style="Dark.TCombobox",textvariable=ov,values=[f"F{i}" for i in range(6,13)],state="readonly",width=7).pack(side="right")
    r=tk.Frame(f,bg=PANEL); r.pack(fill="x",pady=3); label(r,"진행 초기화",9,MUTED,bg=PANEL).pack(side="left"); ttk.Combobox(r,style="Dark.TCombobox",textvariable=rs,values=[f"F{i}" for i in range(6,13)],state="readonly",width=7).pack(side="right")
    def export_settings():
        path=filedialog.asksaveasfilename(parent=win,defaultextension=".json",filetypes=[("JSON 파일","*.json")],initialfile="사이클콤보_설정백업.json")
        if not path:return
        try: save_json(path,{"settings":settings_data,"profiles":load_profiles(),"stats":stats_data}); messagebox.showinfo("내보내기 완료","설정과 저장 콤보를 내보냈습니다.",parent=win)
        except Exception as ex: messagebox.showerror("내보내기 오류",str(ex),parent=win)
    def import_settings():
        path=filedialog.askopenfilename(parent=win,filetypes=[("JSON 파일","*.json")])
        if not path:return
        try:
            data=load_json(path,None)
            if not isinstance(data,dict) or not isinstance(data.get("profiles"),dict): raise ValueError("백업 파일 형식이 올바르지 않습니다.")
            if not messagebox.askyesno("가져오기 확인","현재 저장 콤보와 설정을 백업 파일 내용으로 교체할까요?",parent=win):return
            save_profiles(data["profiles"])
            if isinstance(data.get("settings"),dict): settings_data.update(data["settings"])
            if isinstance(data.get("stats"),dict): stats_data.update(data["stats"])
            persist_settings(); persist_stats(); refresh_favorites(); messagebox.showinfo("가져오기 완료","백업 내용을 불러왔습니다. 프로그램을 다시 시작하면 모든 설정에 적용됩니다.",parent=win)
        except Exception as ex: messagebox.showerror("가져오기 오류",str(ex),parent=win)
    button(area,"설정 및 저장 콤보 내보내기",export_settings).pack(fill="x",pady=4)
    button(area,"설정 및 저장 콤보 불러오기",import_settings).pack(fill="x",pady=4)
    def save_pref():
        global overlay_scale
        if ov.get()==rs.get(): messagebox.showwarning("단축키 중복","서로 다른 단축키를 선택해주세요.",parent=win); return
        settings_data.update(hotkey_overlay=ov.get().lower(),hotkey_reset=rs.get().lower(),overlay_scale=int(size.get()[0]),overlay_show_cycle=show_cycle.get(),overlay_show_sequence=show_seq.get(),overlay_show_progress=show_prog.get())
        settings_data["opacity"]=float(settings_data["opacity"]); overlay_scale=settings_data["overlay_scale"]; persist_settings()
        if overlay_window: toggle_overlay(); toggle_overlay()
        win.destroy(); messagebox.showinfo("저장 완료","환경 설정을 저장했습니다.",parent=root)
    button(footer,"적용하기",save_pref,True).pack(fill="x")

def open_stats():
    win=tk.Toplevel(root); win.title("사용 통계"); win.geometry("560x600"); win.configure(bg=BG)
    label(win,"사용 통계",18,TEXT,True).pack(pady=15)
    nb=ttk.Notebook(win); nb.pack(fill="both",expand=True,padx=15,pady=10)
    for title,data in [("콤보별",stats_data.get("by_combo",{})),("게임별",stats_data.get("by_game",{}))]:
        frame=tk.Frame(nb,bg=BG); nb.add(frame,text=title)
        tree=ttk.Treeview(frame,columns=("name","count"),show="headings"); tree.heading("name",text="이름"); tree.heading("count",text="완료 횟수"); tree.pack(fill="both",expand=True)
        for name,count in sorted(data.items(),key=lambda x:x[1],reverse=True): tree.insert("","end",values=(name,count))
    frame=tk.Frame(nb,bg=BG); nb.add(frame,text="최근 기록")
    recent=tk.Listbox(frame,bg=PANEL,fg=TEXT,relief="flat",font=(FONT,9)); recent.pack(fill="both",expand=True)
    for item in stats_data.get("recent",[]): recent.insert(tk.END,f"{item.get('time','')}  |  {item.get('profile','')}")

def open_combo_editor():
    win=tk.Toplevel(root); win.title("콤보 편집"); win.geometry("560x700"); win.configure(bg=BG); win.resizable(False,False)
    work=[x.copy() for x in combo]
    label(win,"콤보 편집",18,TEXT,True).pack(pady=(16,4)); label(win,"단계를 추가하고 끌어서 순서를 변경하세요.",9,MUTED).pack(pady=(0,10))
    top=tk.Frame(win,bg=BG); top.pack(fill="x",padx=20); ent=tk.Entry(top,bg=PANEL2,fg=TEXT,insertbackground=TEXT,relief="flat",font=(FONT,11)); ent.pack(side="left",fill="x",expand=True,ipady=8,padx=(0,6))
    lst=tk.Listbox(win,font=(FONT,10),bg=PANEL,fg=TEXT,selectbackground=settings_data["accent"],relief="flat",highlightthickness=0,selectmode=tk.EXTENDED,exportselection=False); lst.pack(fill="both",expand=True,padx=20,pady=12)
    def fill():
        lst.delete(0,tk.END)
        for i,it in enumerate(work): lst.insert(tk.END,f"{i+1:02d}     {item_text(it)}")
    def add_key(hold=False):
        v=ent.get().strip()
        if not re.fullmatch(r"[a-zA-Z0-9]",v): messagebox.showwarning("입력 확인","영문 한 글자 또는 숫자를 입력해주세요.",parent=win); return
        work.append({"key":f"hold:{v.lower()}" if hold else v.lower(),"count":1,"name":f"{v.upper()} 꾹" if hold else v.upper()}); ent.delete(0,tk.END); fill()
    def add_mouse():
        if work and work[-1]["key"]=="mouse": work[-1]["count"]=min(100,work[-1]["count"]+1)
        else: work.append({"key":"mouse","count":1,"name":"평타"})
        fill()
    row=tk.Frame(win,bg=BG); row.pack(fill="x",padx=20)
    button(row,"키 추가",lambda:add_key(False),True).pack(side="left",expand=True,fill="x",padx=2)
    button(row,"키 꾹 추가",lambda:add_key(True)).pack(side="left",expand=True,fill="x",padx=2)
    button(row,"평타 추가",add_mouse).pack(side="left",expand=True,fill="x",padx=2)
    button(row,"평꾹 추가",lambda:(work.append({"key":"hold","count":1,"name":"평꾹"}),fill())).pack(side="left",expand=True,fill="x",padx=2)
    row2=tk.Frame(win,bg=BG); row2.pack(fill="x",padx=20,pady=8)
    def delete_selected():
        for i in reversed(lst.curselection()): del work[i]
        fill()
    def delete_all():
        if work and messagebox.askyesno("전체 삭제","모든 단계를 삭제할까요?",parent=win): work.clear(); fill()
    def copy():
        global editor_clipboard
        sel=list(lst.curselection())
        if not sel: messagebox.showinfo("복사","복사할 단계를 선택해주세요.",parent=win); return
        editor_clipboard=[work[i].copy() for i in sel]; messagebox.showinfo("복사 완료",f"{len(editor_clipboard)}개 단계를 복사했습니다.",parent=win)
    def paste():
        if not editor_clipboard: messagebox.showinfo("붙여넣기","복사된 단계가 없습니다.",parent=win); return
        sel=list(lst.curselection()); pos=max(sel)+1 if sel else len(work)
        for it in editor_clipboard: work.insert(pos,it.copy()); pos+=1
        fill()
    button(row2,"선택 복사",copy).pack(side="left",expand=True,fill="x",padx=2)
    button(row2,"붙여넣기",paste).pack(side="left",expand=True,fill="x",padx=2)
    button(row2,"선택 삭제",delete_selected).pack(side="left",expand=True,fill="x",padx=2)
    button(row2,"전체 삭제",delete_all).pack(side="left",expand=True,fill="x",padx=2)
    # 클릭만 했을 때는 Listbox의 기본 선택 동작을 그대로 둔다.
    # 기존 코드는 클릭 후에도 fill()을 실행해 선택을 초기화했기 때문에
    # Ctrl+클릭으로 여러 항목을 선택할 수 없었다.
    dragidx={"i":None,"start_y":0,"start_x":0,"moved":False}
    def start_drag(e):
        dragidx.update(i=lst.nearest(e.y),start_y=e.y,start_x=e.x,moved=False)
    def track_drag(e):
        if dragidx["i"] is None:
            return
        if abs(e.y-dragidx["start_y"]) > 6 or abs(e.x-dragidx["start_x"]) > 6:
            dragidx["moved"]=True
    def drop_drag(e):
        src=dragidx["i"]
        moved=dragidx["moved"]
        dragidx.update(i=None,moved=False)
        # 단순 클릭이면 재정렬/목록 새로고침을 하지 않아 다중 선택이 유지된다.
        if src is None or not moved or not work:
            return
        dst=max(0,min(len(work)-1,lst.nearest(e.y)))
        if src == dst:
            return
        item=work.pop(src)
        work.insert(dst,item)
        fill()
        lst.selection_set(dst)
        lst.activate(dst)
    lst.bind("<ButtonPress-1>",start_drag,add="+")
    lst.bind("<B1-Motion>",track_drag,add="+")
    lst.bind("<ButtonRelease-1>",drop_drag,add="+")
    label(win,"여러 단계 선택: Ctrl 또는 Shift + 클릭  •  순서 변경: 항목을 끌기",8,MUTED).pack(pady=4)
    def apply():
        if not work: messagebox.showwarning("콤보 없음","단계를 하나 이상 추가해주세요.",parent=win); return
        apply_combo(work); win.destroy()
    button(win,"변경 사항 적용",apply,True).pack(fill="x",padx=20,pady=14); fill()

def open_profile_manager():
    win=tk.Toplevel(root); win.title("저장 콤보 관리"); win.geometry("600x720"); win.configure(bg=BG)
    label(win,"저장 콤보 관리",18,TEXT,True).pack(pady=(15,8)); area=tk.Frame(win,bg=BG); area.pack(fill="both",expand=True,padx=20)
    label(area,"게임 이름",10,TEXT,True).pack(anchor="w",pady=(4,0))
    game=ttk.Combobox(area,style="Dark.TCombobox",font=(FONT,10)); game.pack(fill="x",pady=5)
    label(area,"콤보 이름",10,TEXT,True).pack(anchor="w",pady=(4,0))
    name=tk.Entry(area,bg=PANEL2,fg=TEXT,insertbackground=TEXT,relief="flat",font=(FONT,10)); name.pack(fill="x",ipady=7,pady=5)
    label(area,"콤보 검색",10,TEXT,True).pack(anchor="w",pady=(4,0))
    search=tk.Entry(area,bg=PANEL2,fg=TEXT,insertbackground=TEXT,relief="flat",font=(FONT,10)); search.pack(fill="x",ipady=7,pady=5)
    lst=tk.Listbox(area,bg=PANEL,fg=TEXT,selectbackground=ACCENT,relief="flat",font=(FONT,10),highlightthickness=0); lst.pack(fill="both",expand=True,pady=8)
    selected={"name":None}; allnames=[]
    def refresh_list(*_):
        lst.delete(0,tk.END); selected["name"]=None
        g=game.get().strip()
        try: entries=load_profiles().get(g,{})
        except Exception as ex: messagebox.showerror("읽기 오류",str(ex),parent=win); return
        q=search.get().strip().lower()
        for n in sorted(entries):
            if not q or q in n.lower(): lst.insert(tk.END,n)
    def select(_=None):
        s=lst.curselection()
        if s: selected["name"]=lst.get(s[0]); name.delete(0,tk.END); name.insert(0,selected["name"])
    lst.bind("<<ListboxSelect>>",select); game.bind("<<ComboboxSelected>>",refresh_list); game.bind("<KeyRelease>",refresh_list); search.bind("<KeyRelease>",refresh_list)
    def save_current():
        g=game.get().strip(); n=name.get().strip()
        if not g or not n: messagebox.showwarning("입력 필요","게임과 콤보 이름을 입력해주세요.",parent=win); return
        p=load_profiles(); p.setdefault(g,{})
        if n in p[g] and not messagebox.askyesno("덮어쓰기","같은 이름이 있습니다. 덮어쓸까요?",parent=win):return
        p[g][n]=combo_to_text(); save_profiles(p); game["values"]=sorted(p); refresh_list(); refresh_favorites()
        messagebox.showinfo("저장 완료","현재 콤보를 저장했습니다.",parent=win)
    def load_selected():
        n=selected["name"]; g=game.get().strip()
        if not n:return
        try: apply_combo(parse_combo(load_profiles()[g][n]),(g,n)); win.destroy()
        except Exception as ex: messagebox.showerror("불러오기 오류",str(ex),parent=win)
    def delete_selected():
        n=selected["name"]; g=game.get().strip()
        if not n:return
        if not messagebox.askyesno("삭제 확인",f"'{n}' 콤보를 삭제할까요?",parent=win):return
        p=load_profiles(); p[g].pop(n,None)
        if not p[g]:p.pop(g,None)
        save_profiles(p); settings_data["favorites"]=[x for x in settings_data["favorites"] if x!=profile_key(g,n)]; persist_settings(); game["values"]=sorted(p); refresh_list(); refresh_favorites()
    def rename():
        old=selected["name"]; new=name.get().strip(); g=game.get().strip()
        if not old or not new:return
        p=load_profiles()
        if new in p[g]:messagebox.showwarning("이름 중복","이미 존재하는 이름입니다.",parent=win);return
        p[g][new]=p[g].pop(old); save_profiles(p)
        oldkey=profile_key(g,old); newkey=profile_key(g,new)
        settings_data["favorites"]=[newkey if x==oldkey else x for x in settings_data["favorites"]]; persist_settings(); refresh_list(); refresh_favorites()
    def duplicate():
        old=selected["name"]; g=game.get().strip()
        if not old:return
        new=name.get().strip()
        if not new or new==old: new=old+" 복사본"
        p=load_profiles(); base=new; i=2
        while new in p[g]: new=f"{base} {i}"; i+=1
        p[g][new]=p[g][old]; save_profiles(p); refresh_list(); messagebox.showinfo("복제 완료",f"'{new}' 이름으로 복제했습니다.",parent=win)
    row=tk.Frame(area,bg=BG); row.pack(fill="x",pady=5)
    for text,cmd,pri in [("현재 콤보 저장",save_current,True),("선택 콤보 적용",load_selected,False),("복제",duplicate,False),("삭제",delete_selected,False),("이름 변경",rename,False)]: button(row,text,cmd,pri).pack(side="left",fill="x",expand=True,padx=2)
    try:
        p=load_profiles(); game["values"]=sorted(p)
        if p: game.set(settings_data.get("last_game") if settings_data.get("last_game") in p else sorted(p)[0]); refresh_list()
    except Exception as ex: messagebox.showerror("파일 오류",str(ex),parent=win)


def startup_selector():
    try: profiles=load_profiles()
    except Exception as ex:
        messagebox.showerror("저장 파일 읽기 오류",str(ex),parent=root); return
    games=sorted(g for g,v in profiles.items() if isinstance(v,dict) and v)
    if not games:return
    win=tk.Toplevel(root); win.title("시작 콤보 선택"); win.geometry("470x470"); win.configure(bg=BG); win.resizable(False,False); win.transient(root)
    label(win,"시작 콤보 선택",18,TEXT,True).pack(pady=(18,5))
    label(win,"마지막 사용 콤보를 계속 사용하거나 다른 콤보를 선택하세요.",9,MUTED).pack(pady=(0,12))
    area=tk.Frame(win,bg=BG); area.pack(fill="both",expand=True,padx=24)
    gv=tk.StringVar(value=settings_data.get("last_game") if settings_data.get("last_game") in games else games[0])
    gb=ttk.Combobox(area,textvariable=gv,values=games,state="readonly",style="Dark.TCombobox"); gb.pack(fill="x",pady=5)
    lb=tk.Listbox(area,bg=PANEL,fg=TEXT,selectbackground=settings_data["accent"],relief="flat",highlightthickness=0,font=(FONT,10)); lb.pack(fill="both",expand=True,pady=8)
    def refill(_=None):
        lb.delete(0,tk.END)
        names=sorted(profiles.get(gv.get(),{}))
        for n in names: lb.insert(tk.END,n)
        preferred=settings_data.get("last_combo") if gv.get()==settings_data.get("last_game") else None
        if preferred in names: lb.selection_set(names.index(preferred))
        elif names: lb.selection_set(0)
    def load_choice():
        sel=lb.curselection()
        if not sel:return
        n=lb.get(sel[0]); g=gv.get()
        try: apply_combo(parse_combo(profiles[g][n]),(g,n)); win.destroy()
        except Exception as ex: messagebox.showerror("불러오기 오류",str(ex),parent=win)
    gb.bind("<<ComboboxSelected>>",refill); lb.bind("<Double-Button-1>",lambda e:load_choice())
    row=tk.Frame(win,bg=BG); row.pack(fill="x",padx=24,pady=(0,18))
    button(row,"건너뛰기",win.destroy).pack(side="left",fill="x",expand=True,padx=3)
    button(row,"선택 콤보 불러오기",load_choice,True).pack(side="left",fill="x",expand=True,padx=3)
    refill(); win.grab_set(); win.focus_force()

def load_favorite():
    s=fav_list.curselection()
    if not s: messagebox.showinfo("즐겨찾기","적용할 콤보를 선택해주세요."); return
    try:
        g,n=fav_list.get(s[0]).split(" / ",1); apply_combo(parse_combo(load_profiles()[g][n]),(g,n))
    except Exception as ex: messagebox.showerror("불러오기 오류",str(ex))

def toggle_current_favorite():
    target=current_profile
    if not target:
        try:
            current_text=combo_to_text()
            match=next(((g,n) for g,n,v in get_all_profiles() if v==current_text),None)
            target=match
        except Exception: target=None
    if not target:
        messagebox.showinfo("즐겨찾기","현재 콤보를 먼저 저장한 뒤 즐겨찾기에 추가해주세요."); return
    key=profile_key(*target)
    if key in settings_data["favorites"]: settings_data["favorites"].remove(key)
    else: settings_data["favorites"].append(key)
    persist_settings(); refresh_favorites()

def close_app():
    global closing
    if closing:return
    closing=True
    try:
        if overlay_window:
            settings_data["overlay_x"]=overlay_window.winfo_x(); settings_data["overlay_y"]=overlay_window.winfo_y()
        persist_settings(); persist_stats()
    except Exception:pass
    def stop():
        for obj in (mouse_listener,keyboard_listener):
            try:obj.stop(); obj.join(timeout=1.2)
            except Exception:pass
    threading.Thread(target=stop,daemon=True).start()
    try:root.destroy()
    except tk.TclError:pass

# 설정/기록 로드 및 마지막 콤보 자동 적용
load_persistent(); overlay_scale=settings_data["overlay_scale"]
if settings_data.get("accent")==theme_color('#55DDF5'): settings_data["accent"]=ACCENT
style.configure("Accent.Horizontal.TProgressbar",background=settings_data["accent"])
cycle_label.config(fg=settings_data["accent"]); progress_text.config(fg=settings_data["accent"])
refresh_favorites()
try:
    lastg=settings_data.get("last_game"); lastn=settings_data.get("last_combo")
    if lastg and lastn:
        saved=load_profiles()
        if lastn in saved.get(lastg,{}): apply_combo(parse_combo(saved[lastg][lastn]),(lastg,lastn))
except Exception: pass
refresh(); root.protocol("WM_DELETE_WINDOW",close_app)
mouse_listener=mouse.Listener(on_click=on_click,daemon=True); keyboard_listener=keyboard.Listener(on_press=on_key_press,on_release=on_key_release,daemon=True)
mouse_listener.start(); keyboard_listener.start(); root.after(10,process_queue); root.after(180,startup_selector); root.mainloop()
