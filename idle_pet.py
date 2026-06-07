#!/usr/bin/env python3
"""桌面宠物 - 待机版（使用待机1.jpg）"""
import tkinter as tk
from PIL import Image, ImageTk, ImageOps
import numpy as np
import math, time, sys, socket, os, platform
from collections import deque

# ====== 跨平台字体 ======
_SYSTEM = platform.system()
if _SYSTEM == 'Windows':
    MENU_FONT = ('微软雅黑', 10, 'bold')
    TRAY_FONT = ('微软雅黑', 11, 'bold')
elif _SYSTEM == 'Darwin':
    MENU_FONT = ('PingFang SC', 11, 'bold')
    TRAY_FONT = ('PingFang SC', 12, 'bold')
else:
    MENU_FONT = ('sans-serif', 10, 'bold')
    TRAY_FONT = ('sans-serif', 11, 'bold')

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
KEY_COLOR = '#00FF00'  # 绿幕透明色

# ====== 图片处理 ======
def remove_bg(img):
    """去除白色背景，保留人物完整。

    策略：
    1. 边缘洪水填充（保守容忍度）→ 主体背景
    2. 封闭区域扫描（分区域阈值）→ 腿间封闭白
    3. 底部高容忍度扫描 → 脚间阴影白
    """
    arr = np.array(img.convert('RGB'))
    h, w = arr.shape[:2]

    # --- 四角采样背景色 ---
    corners = [arr[y, x].astype(float)
               for y in [0, 1, 2, h-3, h-2, h-1]
               for x in [0, 1, 2, w-3, w-2, w-1]]
    bg = np.mean(corners, axis=0)

    # ============================================================
    #  第一遍：边缘洪水填充（保守容忍度，保护角色）
    # ============================================================
    tol1 = np.maximum(np.std(corners, axis=0) * 3, 30)
    th1 = np.max(tol1)
    diff = np.abs(arr.astype(float) - bg)
    bg_mask1 = np.max(diff, axis=2) < th1

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for y in range(h):
        q.extend([(y, 0), (y, w-1)])
    for x in range(1, w-1):
        q.extend([(0, x), (h-1, x)])

    while q:
        y, x = q.popleft()
        if y < 0 or y >= h or x < 0 or x >= w or visited[y, x]:
            continue
        if bg_mask1[y, x]:
            visited[y, x] = True
            arr[y, x] = (0, 255, 0)
            for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                q.append((y + dy, x + dx))

    # ============================================================
    #  第二遍：底部高容忍度扫描
    #  专门处理脚间被阴影遮盖的白区，从底部边缘向上洪水填充
    # ============================================================
    tol2 = np.maximum(np.std(corners, axis=0) * 8, 80)
    th2 = np.max(tol2)
    bg_mask2 = np.max(np.abs(arr.astype(float) - bg), axis=2) < th2

    bottom_q = deque()
    bottom_h = h // 4  # 底部 25%
    for y in range(h - bottom_h, h):
        for x in range(w):
            if not visited[y, x] and bg_mask2[y, x]:
                bottom_q.append((y, x))

    while bottom_q:
        y, x = bottom_q.popleft()
        if y < 0 or y >= h or x < 0 or x >= w or visited[y, x]:
            continue
        if bg_mask2[y, x]:
            visited[y, x] = True
            arr[y, x] = (0, 255, 0)
            for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                bottom_q.append((y + dy, x + dx))

    # ============================================================
    #  第三遍：封闭区域扫描
    # ============================================================
    char_rows = ~np.all(visited, axis=1)
    if np.any(char_rows):
        char_top = np.argmax(char_rows)
        char_bottom = h - 1 - np.argmax(char_rows[::-1])
        foot_zone_top = char_bottom - int((char_bottom - char_top) * 0.2)
    else:
        foot_zone_top = int(h * 0.8)

    for y in range(h):
        for x in range(w):
            if bg_mask1[y, x] and not visited[y, x]:
                region = []
                q2 = deque([(y, x)])
                visited[y, x] = True
                region_bottom = y
                while q2:
                    cy, cx = q2.popleft()
                    region.append((cy, cx))
                    if cy > region_bottom:
                        region_bottom = cy
                    for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w:
                            if bg_mask1[ny, nx] and not visited[ny, nx]:
                                visited[ny, nx] = True
                                q2.append((ny, nx))

                in_foot_zone = region_bottom >= foot_zone_top
                min_size = 5 if in_foot_zone else 50
                if len(region) >= min_size:
                    for ry, rx in region:
                        arr[ry, rx] = (0, 255, 0)

    return Image.fromarray(arr)


def remove_bg_gentle(img, corner_only=False):
    """连通分量去背景——颜色匹配 + 边缘连通性。
    corner_only=True: 仅从四角出发，用于易受损的深色背景图。
    """
    arr = np.array(img.convert('RGB')).astype(float)
    h, w = arr.shape[:2]

    corners = [arr[y, x]
               for y in [0, 1, 2, h-3, h-2, h-1]
               for x in [0, 1, 2, w-3, w-2, w-1]]
    bg = np.mean(corners, axis=0)
    tol = np.maximum(np.std(corners, axis=0) * 2.5, 25)

    diff = np.abs(arr - bg)
    color_mask = np.all(diff < tol, axis=2)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()

    if corner_only:
        # 仅从四角出发（脚贴边也不会被侵蚀）
        for y in [0, 1, 2]:
            for x in [0, 1, 2]:
                for ny, nx in [(y, x), (y, w-1-x), (h-1-y, x), (h-1-y, w-1-x)]:
                    if color_mask[ny, nx]:
                        q.append((ny, nx))
    else:
        # 从四边出发（更彻底，用于惊恐图等）
        for y in range(h):
            if color_mask[y, 0]: q.append((y, 0))
            if color_mask[y, w-1]: q.append((y, w-1))
        for x in range(1, w-1):
            if color_mask[0, x]: q.append((0, x))
            if color_mask[h-1, x]: q.append((h-1, x))

    while q:
        y, x = q.popleft()
        if y < 0 or y >= h or x < 0 or x >= w or visited[y, x]:
            continue
        if color_mask[y, x]:
            visited[y, x] = True
            arr[y, x] = (0, 255, 0)
            for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                q.append((y + dy, x + dx))

    for y in range(h):
        for x in range(w):
            if color_mask[y, x] and not visited[y, x]:
                region = []
                q2 = deque([(y, x)])
                visited[y, x] = True
                while q2:
                    cy, cx = q2.popleft()
                    region.append((cy, cx))
                    for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w:
                            if color_mask[ny, nx] and not visited[ny, nx]:
                                visited[ny, nx] = True
                                q2.append((ny, nx))
                if len(region) >= 60:
                    for ry, rx in region:
                        arr[ry, rx] = (0, 255, 0)

    return Image.fromarray(arr.astype(np.uint8))


def crop_img(img, pad=8):
    """裁剪绿幕周围的空白"""
    arr = np.array(img)
    g = (arr[:, :, 0] == 0) & (arr[:, :, 1] == 255) & (arr[:, :, 2] == 0)
    if np.all(g):
        return img
    rows = ~np.all(g, axis=1)
    cols = ~np.all(g, axis=0)
    if not np.any(rows):
        return img
    t = max(0, np.argmax(rows) - pad)
    b = min(img.height, len(rows) - np.argmax(rows[::-1]) + pad)
    l = max(0, np.argmax(cols) - pad)
    r = min(img.width, len(cols) - np.argmax(cols[::-1]) + pad)
    return img.crop((l, t, r, b))


def load_img(name):
    """加载图片（仅加载，不去背景）"""
    path = name if os.path.isabs(name) else os.path.join(SCRIPT_DIR, name)
    if not os.path.exists(path):
        return None
    return Image.open(path)


def process_pet_image(name, target_h=180):
    """加载→缩放→去背景→裁剪（使用 remove_bg，用于白底图）"""
    path = name if os.path.isabs(name) else os.path.join(SCRIPT_DIR, name)
    if not os.path.exists(path):
        return None

    img = Image.open(path)

    scale = min(1.0, target_h / img.height)
    img = img.resize(
        (int(img.width * scale), int(img.height * scale)),
        Image.LANCZOS
    )

    return crop_img(remove_bg(img))


def process_pet_image_gentle(name, target_h=180):
    """加载→缩放→去背景→裁剪（使用 remove_bg_gentle，保护人物完整）"""
    path = name if os.path.isabs(name) else os.path.join(SCRIPT_DIR, name)
    if not os.path.exists(path):
        return None

    img = Image.open(path)

    scale = min(1.0, target_h / img.height)
    img = img.resize(
        (int(img.width * scale), int(img.height * scale)),
        Image.LANCZOS
    )

    return crop_img(remove_bg_gentle(img))


def remove_bg_light(img):
    """浅色背景去背景——保守容忍度 + 仅四角出发 + 连通分量。
    用于打坐图，严格保护人物完整。
    """
    arr = np.array(img.convert('RGB')).astype(float)
    h, w = arr.shape[:2]

    corners = [arr[y, x]
               for y in [0, 1, 2, h-3, h-2, h-1]
               for x in [0, 1, 2, w-3, w-2, w-1]]
    bg = np.mean(corners, axis=0)
    tol = np.maximum(np.std(corners, axis=0) * 2.5, 25)

    diff = np.abs(arr - bg)
    color_mask = np.all(diff < tol, axis=2)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()

    # 仅从四角出发（不碰可能贴边的人物）
    for y in [0, 1, 2]:
        for x in [0, 1, 2]:
            for ny, nx in [(y, x), (y, w-1-x), (h-1-y, x), (h-1-y, w-1-x)]:
                if color_mask[ny, nx]:
                    q.append((ny, nx))

    while q:
        y, x = q.popleft()
        if y < 0 or y >= h or x < 0 or x >= w or visited[y, x]:
            continue
        if color_mask[y, x]:
            visited[y, x] = True
            arr[y, x] = (0, 255, 0)
            for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                q.append((y + dy, x + dx))

    # 封闭区域：大块填充（腿/臂间隙），小块保留（人物细节）
    for y in range(h):
        for x in range(w):
            if color_mask[y, x] and not visited[y, x]:
                region = []
                q2 = deque([(y, x)])
                visited[y, x] = True
                while q2:
                    cy, cx = q2.popleft()
                    region.append((cy, cx))
                    for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w:
                            if color_mask[ny, nx] and not visited[ny, nx]:
                                visited[ny, nx] = True
                                q2.append((ny, nx))
                if len(region) >= 40:
                    for ry, rx in region:
                        arr[ry, rx] = (0, 255, 0)

    return Image.fromarray(arr.astype(np.uint8))


# ====== 单实例检查 ======
class SingleInstance:
    def __init__(self, port=50555):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.sock.bind(('127.0.0.1', port))
            self.ok = True
        except:
            self.ok = False
            self.sock.close()

    def signal_existing(self):
        """通知已有实例显示窗口"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.sendto(b'show', ('127.0.0.1', 50555))
            s.close()
        except:
            pass

    def close(self):
        try:
            self.sock.close()
        except:
            pass


# ====== 桌面宠物主类 ======
class IdlePet:
    def __init__(self, sock=None):
        self._sock = sock

        # --- 辅助：加载并处理图片 ---
        def load_state_image(filename, processor, target_h=180):
            """加载图片→缩放→去背景→裁剪，返回 (img_R, img_L)"""
            path = os.path.join(SCRIPT_DIR, filename)
            if not os.path.exists(path):
                return None, None
            img = Image.open(path)
            sc = min(1.0, target_h / img.height)
            img = img.resize((int(img.width * sc), int(img.height * sc)), Image.LANCZOS)
            img = crop_img(processor(img))
            return img, ImageOps.mirror(img)

        # --- 加载各状态图片 ---
        self.imgs = {}   # state -> {'R': img, 'L': img}
        self.dims = {}   # state -> (w, h)

        idle_R, idle_L = load_state_image('待机1.jpg', remove_bg)
        if idle_R is None:
            print('错误：找不到 待机1.jpg')
            sys.exit(1)
        self.imgs['idle'] = {'R': idle_R, 'L': idle_L}
        self.dims['idle'] = (idle_R.width, idle_R.height)

        scared_R, scared_L = load_state_image('惊恐1.png', remove_bg_gentle)
        if scared_R is not None:
            self.imgs['hold'] = {'R': scared_R, 'L': scared_L}
            self.dims['hold'] = (scared_R.width, scared_R.height)
        else:
            self.imgs['hold'] = self.imgs['idle']
            self.dims['hold'] = self.dims['idle']
            print('提示：未找到 惊恐1.png')

        def process_meditate(img):
            """打坐图预处理：覆盖左上角水印 + 去背景"""
            arr = np.array(img.convert('RGB')).astype(float)
            h, w = arr.shape[:2]
            # 采样背景色
            corners = [arr[y, x] for y in [0,1,2,h-3,h-2,h-1] for x in [0,1,2,w-3,w-2,w-1]]
            bg = np.mean(corners, axis=0)
            # 用背景色覆盖左上角水印（仅小区域）
            arr[:h//6, :w//5] = bg
            img = Image.fromarray(arr.astype(np.uint8))
            return remove_bg_gentle(img, corner_only=True)

        med_R, med_L = load_state_image('打坐.png', process_meditate, target_h=140)
        if med_R is not None:
            self.imgs['meditate'] = {'R': med_R, 'L': med_L}
            self.dims['meditate'] = (med_R.width, med_R.height)
        else:
            self.imgs['meditate'] = self.imgs['idle']
            self.dims['meditate'] = self.dims['idle']
            print('提示：未找到 打坐.png')

        # --- 加载躺下图 ---
        def process_sleep(img):
            """躺下图预处理：覆盖左上角水印 + 去背景"""
            arr = np.array(img.convert('RGB')).astype(float)
            h, w = arr.shape[:2]
            corners = [arr[y, x] for y in [0,1,2,h-3,h-2,h-1] for x in [0,1,2,w-3,w-2,w-1]]
            bg = np.mean(corners, axis=0)
            arr[:h//8, :w//8] = bg
            img = Image.fromarray(arr.astype(np.uint8))
            return remove_bg_gentle(img, corner_only=True)

        sleep_R, sleep_L = load_state_image('躺下.png', process_sleep, target_h=120)
        if sleep_R is not None:
            self.imgs['sleep'] = {'R': sleep_R, 'L': sleep_L}
            self.dims['sleep'] = (sleep_R.width, sleep_R.height)
        else:
            self.imgs['sleep'] = self.imgs['idle']
            self.dims['sleep'] = self.dims['idle']

        # --- 加载趴下图 ---
        def process_prone(img):
            """趴下图预处理：覆盖左上角水印 + 去背景"""
            arr = np.array(img.convert('RGB')).astype(float)
            h, w = arr.shape[:2]
            corners = [arr[y, x] for y in [0,1,2,h-3,h-2,h-1] for x in [0,1,2,w-3,w-2,w-1]]
            bg = np.mean(corners, axis=0)
            arr[:h//8, :w//8] = bg
            img = Image.fromarray(arr.astype(np.uint8))
            return remove_bg_gentle(img, corner_only=True)

        prone_R, prone_L = load_state_image('趴下1.png', process_prone, target_h=130)
        if prone_R is not None:
            self.imgs['prone'] = {'R': prone_R, 'L': prone_L}
            self.dims['prone'] = (prone_R.width, prone_R.height)
        else:
            self.imgs['prone'] = self.imgs['sleep']
            self.dims['prone'] = self.dims['sleep']
            print('提示：未找到 趴下1.jpg')

        # --- 加载大笑帧序列 ---
        laugh_frames_R = []
        laugh_frames_L = []
        for i in range(24):
            fname = f'laugh_{i:03d}.png'
            path = os.path.join(SCRIPT_DIR, 'laugh_frames', fname)
            if os.path.exists(path):
                img = Image.open(path)
                laugh_frames_R.append(img)
                laugh_frames_L.append(ImageOps.mirror(img))
        if laugh_frames_R:
            self.imgs['laugh'] = {'R': laugh_frames_R, 'L': laugh_frames_L}
            self.dims['laugh'] = (laugh_frames_R[0].width, laugh_frames_R[0].height)
        else:
            self.imgs['laugh'] = self.imgs['idle']
            self.dims['laugh'] = self.dims['idle']
            print('提示：未找到大笑帧序列')

        # --- 加载走路帧序列 ---
        walk_frames_R = []
        walk_frames_L = []
        for i in range(40):
            fname = f'walk_{i:03d}.png'
            path = os.path.join(SCRIPT_DIR, 'walk_frames', fname)
            if os.path.exists(path):
                img = Image.open(path)
                walk_frames_R.append(img)
                walk_frames_L.append(ImageOps.mirror(img))
        if walk_frames_R:
            self.imgs['walk'] = {'R': walk_frames_R, 'L': walk_frames_L}
            self.dims['walk'] = (walk_frames_R[0].width, walk_frames_R[0].height)
        else:
            self.imgs['walk'] = self.imgs['idle']
            self.dims['walk'] = self.dims['idle']
            print('提示：未找到走路帧序列')

        # --- 加载变形链形态 ---
        def remove_bg_safe(img):
            """黑底去背景：仅清除与边缘连通的暗像素，内部暗色(眼睛)完整保留"""
            arr = np.array(img.convert('RGB'))
            h, w = arr.shape[:2]
            dark = np.all(arr < 10, axis=2)
            vis = np.zeros((h, w), dtype=bool)
            q = deque()
            for y in range(h):
                if dark[y,0] and not vis[y,0]: q.append((y,0)); vis[y,0]=True
                if dark[y,w-1] and not vis[y,w-1]: q.append((y,w-1)); vis[y,w-1]=True
            for x in range(1, w-1):
                if dark[0,x] and not vis[0,x]: q.append((0,x)); vis[0,x]=True
                if dark[h-1,x] and not vis[h-1,x]: q.append((h-1,x)); vis[h-1,x]=True
            while q:
                y, x = q.popleft()
                arr[y,x] = (0, 255, 0)
                for dy,dx in [(-1,0),(1,0),(0,-1),(0,1)]:
                    ny,nx = y+dy, x+dx
                    if 0<=ny<h and 0<=nx<w and dark[ny,nx] and not vis[ny,nx]:
                        vis[ny,nx] = True; q.append((ny,nx))
            return Image.fromarray(arr)

        self._morph_chain = ['bug', 'beng', 'ji', 'xiong', 'tu', 'donk']
        self._morph_idx = 0
        morph_files = {
            'bug':  ('奶虫.png', remove_bg_safe),
            'beng': ('奶蹦.png', remove_bg_safe),
            'ji':   ('奶吉.png', remove_bg_safe),
            'xiong':('奶熊.png', remove_bg_safe),
            'tu':   ('奶涂.png', remove_bg_safe),
            'donk': ('奶donk.png', remove_bg_safe),
        }

        self._morph_chain = ['bug', 'beng', 'ji', 'xiong', 'tu', 'donk']
        self._morph_idx = 0
        morph_files = {
            'bug':  ('奶虫.png', remove_bg_safe),
            'beng': ('奶蹦.png', remove_bg_safe),
            'ji':   ('奶吉.png', remove_bg_safe),
            'xiong':('奶熊.png', remove_bg_safe),
            'tu':   ('奶涂.png', remove_bg_safe),
            'donk': ('奶donk.png', remove_bg_safe),
        }
        for key, (fname, proc) in morph_files.items():
            img_R, img_L = load_state_image(fname, proc, target_h=180)
            if img_R is not None:
                self.imgs[key] = {'R': img_R, 'L': img_L}
                self.dims[key] = (img_R.width, img_R.height)
                print(f'变形-{key}({fname}): {img_R.width}x{img_R.height}')
            else:
                self.imgs[key] = self.imgs['idle']
                self.dims[key] = self.dims['idle']
                print(f'提示：未找到 {fname}，使用待机替代')

        # --- 加载比耶吐舌头 ---
        tongue_R, tongue_L = load_state_image('比耶吐舌头1.png', remove_bg_safe, target_h=180)
        if tongue_R is not None:
            self.imgs['tongue'] = {'R': tongue_R, 'L': tongue_L}
            self.dims['tongue'] = (tongue_R.width, tongue_R.height)
            print(f'比耶吐舌头1: {tongue_R.width}x{tongue_R.height}')
        else:
            self.imgs['tongue'] = self.imgs['idle']
            self.dims['tongue'] = self.dims['idle']

        tongue2_R, tongue2_L = load_state_image('比耶吐舌头2.png', remove_bg_safe, target_h=180)
        if tongue2_R is not None:
            self.imgs['tongue2'] = {'R': tongue2_R, 'L': tongue2_L}
            self.dims['tongue2'] = (tongue2_R.width, tongue2_R.height)
            print(f'比耶吐舌头2: {tongue2_R.width}x{tongue2_R.height}')
        else:
            self.imgs['tongue2'] = self.imgs['idle']
            self.dims['tongue2'] = self.dims['idle']

        # --- 状态 ---
        self.state = 'idle'       # idle / hold / meditate / sleep / prone / laugh / walk / bug / beng / ji / xiong / tu / donk / tongue
        self.facing = True
        self._idle_since = time.time()
        self._laugh_frame = 0     # 大笑动画当前帧
        self._laugh_dir = 1       # 播放方向（1=正向, -1=反向）
        self._laugh_start = 0     # 大笑开始时间（3秒后自动结束）
        self._walk_frame = 0      # 走路动画当前帧
        self._walk_dir = 1        # 播放方向
        self._walk_start = 0      # 走路开始时间（3秒后自动结束）
        self._tk = {}             # 缓存的 PhotoImage
        self._hidden = False
        self._tw = None           # 隐藏后的托盘窗口

        # 拖拽相关
        self._dx = 0
        self._dy = 0
        self._wx = 0
        self._wy = 0

        # 动画相关
        self._anim_t = time.time()
        self._anim_frame = 0

        # 右键菜单
        self._menu = None

        # --- 窗口设置 ---
        self._cur_w, self._cur_h = self.dims['idle']
        self.canvas_w = self._cur_w + 40
        self.canvas_h = self._cur_h + 40

        self.root = tk.Tk()
        self.root.title('桌宠')
        self.root.attributes('-transparentcolor', KEY_COLOR)
        self.root.attributes('-topmost', True)
        self.root.overrideredirect(True)
        self.root.configure(bg=KEY_COLOR)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.x = sw - self.canvas_w - 40
        self.y = sh - self.canvas_h - 80
        self.root.geometry(f'{self.canvas_w}x{self.canvas_h}+{self.x}+{self.y}')

        self.canvas = tk.Canvas(
            self.root, width=self.canvas_w, height=self.canvas_h,
            bg=KEY_COLOR, highlightthickness=0
        )
        self.canvas.pack()

        # 事件绑定
        self.canvas.bind('<ButtonPress-1>', self._on_press)
        self.canvas.bind('<B1-Motion>', self._on_drag)
        self.canvas.bind('<ButtonRelease-1>', self._on_release)
        self.canvas.bind('<Button-3>', self._on_right_click)
        self.canvas.bind('<Double-Button-1>', self._on_double_click)

        # 启动
        self._draw()
        self._tick()
        self._listen()
        self.root.mainloop()

    # ====== 状态切换 ======
    def _switch_state(self, new_state):
        """切换状态并调整画布尺寸"""
        if new_state == self.state:
            return
        self.state = new_state

        # 获取新状态的尺寸
        if new_state in self.dims:
            nw, nh = self.dims[new_state]
        else:
            nw, nh = self.dims['idle']

        if (nw, nh) != (self._cur_w, self._cur_h):
            self._cur_w, self._cur_h = nw, nh
            self.canvas_w = nw + 40
            self.canvas_h = nh + 40
            self.canvas.config(width=self.canvas_w, height=self.canvas_h)
            self.root.geometry(f'{self.canvas_w}x{self.canvas_h}+{self.x}+{self.y}')
            self._tk = {}  # 清除缓存（尺寸变了）

    def _cur_img(self):
        """根据状态和朝向返回当前图片"""
        state_imgs = self.imgs.get(self.state, self.imgs['idle'])
        if self.state == 'laugh':
            frames = state_imgs['R'] if self.facing else state_imgs['L']
            idx = min(self._laugh_frame, len(frames) - 1)
            return frames[idx]
        if self.state == 'walk':
            frames = state_imgs['R'] if self.facing else state_imgs['L']
            idx = min(self._walk_frame, len(frames) - 1)
            return frames[idx]
        # 变形状态/舌头 固定朝向（反向）
        if self.state in self._morph_chain or self.state in ('tongue', 'tongue2'):
            return state_imgs['L']
        return state_imgs['R'] if self.facing else state_imgs['L']

    def _get_tk(self, img):
        """缓存并返回 PhotoImage"""
        k = id(img)
        if k not in self._tk:
            self._tk[k] = ImageTk.PhotoImage(img)
        return self._tk[k]

    # ====== 事件处理 ======
    def _on_double_click(self, e):
        """双击 → 比耶吐舌头 / 回到待机"""
        self._close_menu()
        if self.state in ('tongue', 'tongue2'):
            self._switch_state('idle')
        else:
            self._switch_state('tongue')
        self._idle_since = time.time()
        self._draw()

    def _on_press(self, e):
        """鼠标按下：开始拖拽 / 唤醒打坐"""
        self._close_menu()
        self._dx = e.x_root
        self._dy = e.y_root
        self._wx = self.root.winfo_x()
        self._wy = self.root.winfo_y()

        # 打坐/躺下/趴下/大笑/走路状态 → 点击唤醒回到待机
        if self.state in ('meditate', 'sleep', 'prone', 'laugh', 'walk'):
            self._laugh_frame = 0
            self._laugh_dir = 1
            self._walk_frame = 0
            self._walk_dir = 1
            self._switch_state('idle')
            self._idle_since = time.time()
            self._draw()
            return

        # 变形状态/舌头2 → 仅拖拽，不改变状态
        if self.state in self._morph_chain or self.state == 'tongue2':
            return

        # 舌头1 → 单击变成舌头2
        if self.state == 'tongue':
            self._switch_state('tongue2')
            self._draw()
            return

        self._switch_state('hold')
        self._draw()

        # 根据点击位置判断朝向
        if e.x < self.canvas_w // 2:
            self.facing = False
        else:
            self.facing = True

    def _on_drag(self, e):
        """鼠标拖拽：移动窗口"""
        self._close_menu()
        self.x = self._wx + e.x_root - self._dx
        self.y = self._wy + e.y_root - self._dy
        self.root.geometry(f'+{self.x}+{self.y}')

    def _on_release(self, e):
        """鼠标释放：回到待机"""
        if self.state == 'hold':
            self._switch_state('idle')
            self._idle_since = time.time()
            self._anim_t = time.time()
            self._draw()

    def _on_right_click(self, e):
        """右键菜单"""
        self._close_menu()
        self._menu = tk.Toplevel(self.root)
        self._menu.overrideredirect(True)
        self._menu.attributes('-topmost', True)
        self._menu.configure(bg='white')

        f = tk.Frame(self._menu, bg='#FFD700', bd=0)
        f.pack(padx=2, pady=2)
        inner = tk.Frame(f, bg='white', bd=0)
        inner.pack(padx=1, pady=1)

        if self.state in self._morph_chain:
            items = [
                ('🔄 继续变换', '#9C27B0', 'morph'),
                ('↩ 恢复', '#4CAF50', 'restore'),
            ]
        elif self.state in ('tongue', 'tongue2'):
            items = [
                ('↩ 恢复', '#4CAF50', 'restore'),
            ]
        else:
            items = [
                ('😂 捧腹大笑', '#FF6B35', 'laugh'),
                ('🚶 走路', '#4CAF50', 'walk'),
                ('🔄 变换形态', '#9C27B0', 'morph'),
                ('👋 隐藏', '#4D96FF', 'hide'),
                ('❌ 退出', '#999', 'quit'),
            ]
        for label, color, action in items:
            btn = tk.Label(inner, text=label, bg=color, fg='white',
                           font=MENU_FONT,
                           padx=16, pady=5, cursor='hand2')
            btn.pack(fill='x', padx=8, pady=2)
            btn.bind('<Button-1>', lambda e, a=action: self._menu_act(a))

        self._menu.geometry(f'+{e.x_root - 30}+{e.y_root - 10}')

    def _menu_act(self, action):
        """菜单动作"""
        self._close_menu()
        if action == 'hide':
            self.hide()
        elif action == 'quit':
            self.quit()
        elif action == 'laugh':
            # 进入大笑状态，乒乓循环播放3秒
            self._laugh_frame = 0
            self._laugh_dir = 1
            self._laugh_start = time.time()
            self._switch_state('laugh')
            self._draw()
        elif action == 'walk':
            # 进入走路状态，乒乓循环播放3秒
            self._walk_frame = 0
            self._walk_dir = 1
            self._walk_start = time.time()
            self._switch_state('walk')
            self._draw()
        elif action == 'morph':
            # 变换形态 / 继续变换 → 进入或切换到下一个形态
            if self.state in self._morph_chain:
                idx = self._morph_chain.index(self.state)
                self._morph_idx = (idx + 1) % len(self._morph_chain)
            else:
                self._morph_idx = 0
            self._switch_state(self._morph_chain[self._morph_idx])
            self._idle_since = time.time()
            self._draw()
        elif action == 'restore':
            # 恢复 → 待机
            self._switch_state('idle')
            self._idle_since = time.time()
            self._draw()

    def _close_menu(self):
        """关闭右键菜单"""
        if self._menu:
            try:
                self._menu.destroy()
            except:
                pass
            self._menu = None

    # ====== 隐藏/显示 ======
    def hide(self):
        """隐藏宠物，在右下角显示小奶蛙图标"""
        self._hidden = True
        self.root.withdraw()
        if self._tw:
            return

        tw = tk.Toplevel(self.root)
        tw.attributes('-transparentcolor', KEY_COLOR)
        tw.attributes('-topmost', True)
        tw.overrideredirect(True)
        tw.configure(bg=KEY_COLOR)

        # 加载小奶蛙图片
        tray_img = load_img('小奶蛙.png')
        if tray_img is not None:
            th = 80
            scale = min(1.0, th / tray_img.height)
            tray_img = tray_img.resize(
                (int(tray_img.width * scale), int(tray_img.height * scale)),
                Image.LANCZOS
            )
            tray_img = crop_img(remove_bg_gentle(tray_img, corner_only=True))
            self._tray_tk = ImageTk.PhotoImage(tray_img)
            iw, ih = tray_img.width, tray_img.height
        else:
            self._tray_tk = None
            iw = ih = 32

        sw = tw.winfo_screenwidth()
        sh = tw.winfo_screenheight()
        tw.geometry(f'{iw}x{ih}+{sw - iw}+{sh - ih}')

        tc = tk.Canvas(tw, width=iw, height=ih, bg=KEY_COLOR, highlightthickness=0)
        tc.pack()

        if self._tray_tk:
            tc.create_image(0, 0, image=self._tray_tk, anchor=tk.NW)
        else:
            tc.create_oval(4, 4, 28, 28, fill='#FFAA30', outline='#664400', width=2)
            tc.create_text(16, 16, text='噜', fill='white', font=TRAY_FONT)

        tc.bind('<Button-1>', lambda e: self.show())
        tc.bind('<Button-3>', lambda e: self._tray_menu(e, tw))
        self._tw = tw

    def show(self):
        """显示宠物"""
        self._hidden = False
        self.root.deiconify()
        self.root.lift()
        self.root.attributes('-topmost', True)
        if self._tw:
            try:
                self._tw.destroy()
            except:
                pass
            self._tw = None
        self._switch_state('idle')
        self._idle_since = time.time()
        self._anim_t = time.time()

    def _tray_menu(self, e, tw):
        """托盘图标的右键菜单"""
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label='显示', command=self.show)
        m.add_command(label='退出', command=self.quit)
        m.post(e.x_root, e.y_root)

    def quit(self):
        """退出程序"""
        self._hidden = True
        if self._tw:
            try:
                self._tw.destroy()
            except:
                pass
        try:
            self.root.destroy()
        except:
            pass
        sys.exit(0)

    # ====== 网络监听（多实例唤醒） ======
    def _listen(self):
        """监听其他实例的唤醒信号"""
        try:
            s = getattr(self, '_sock', None)
            if s:
                s.setblocking(False)
                try:
                    data, _ = s.recvfrom(1024)
                    if data == b'show' and self._hidden:
                        self.show()
                except:
                    pass
        except:
            pass
        self.root.after(500, self._listen)

    # ====== 动画循环 ======
    def _tick(self):
        """定时刷新"""
        if not self._hidden:
            if self.state == 'laugh':
                # 大笑动画：乒乓循环（正→反→正），持续3秒
                laugh_frames = self.imgs.get('laugh', {}).get('R', [])
                n = len(laugh_frames)
                self._laugh_frame += self._laugh_dir
                if self._laugh_frame >= n - 1:
                    self._laugh_frame = n - 1
                    self._laugh_dir = -1
                elif self._laugh_frame <= 0:
                    self._laugh_frame = 0
                    self._laugh_dir = 1
                if time.time() - self._laugh_start >= 3:
                    self._laugh_frame = 0
                    self._laugh_dir = 1
                    self._switch_state('idle')
                    self._idle_since = time.time()
            elif self.state == 'walk':
                # 走路动画：乒乓循环，持续3秒
                walk_frames = self.imgs.get('walk', {}).get('R', [])
                n = len(walk_frames)
                self._walk_frame += self._walk_dir
                if self._walk_frame >= n - 1:
                    self._walk_frame = n - 1
                    self._walk_dir = -1
                elif self._walk_frame <= 0:
                    self._walk_frame = 0
                    self._walk_dir = 1
                if time.time() - self._walk_start >= 3:
                    self._walk_frame = 0
                    self._walk_dir = 1
                    self._switch_state('idle')
                    self._idle_since = time.time()
            else:
                # 待机5秒 → 打坐
                if self.state == 'idle' and (time.time() - self._idle_since) > 5:
                    self._switch_state('meditate')
                    self._idle_since = time.time()
                # 打坐5秒 → 躺下
                elif self.state == 'meditate' and (time.time() - self._idle_since) > 5:
                    self._switch_state('sleep')
                    self._idle_since = time.time()
                # 躺下5秒 → 趴下
                elif self.state == 'sleep' and (time.time() - self._idle_since) > 5:
                    self._switch_state('prone')
                    self._idle_since = time.time()
            self._draw()
            self._anim_frame += 1
        self.root.after(80, self._tick)

    def _draw(self):
        """绘制当前帧"""
        self.canvas.delete('pet')

        img = self._cur_img()
        tk_img = self._get_tk(img)

        # 待机呼吸效果：上下轻微浮动
        ox = 0
        oy = 0
        if self.state == 'idle':
            elapsed = time.time() - self._anim_t
            # 呼吸式上下浮动，周期约 2 秒
            oy = int(math.sin(elapsed * math.pi) * 5)

        # 居中绘制
        px = (self.canvas_w - img.width) // 2 + ox
        py = (self.canvas_h - img.height) // 2 + oy

        self.canvas.create_image(
            px, py, image=tk_img, anchor=tk.NW, tags='pet'
        )

        # 大笑状态：底部绿幕遮罩
        if self.state == 'laugh':
            mask_h = 12
            self.canvas.create_rectangle(
                px, py + img.height - mask_h,
                px + img.width, py + img.height,
                fill=KEY_COLOR, outline='', tags='pet'
            )

        # 变形状态：右上角遮罩（遮盖残留痕迹）
        if self.state in self._morph_chain:
            self.canvas.create_rectangle(
                px + img.width - 30, py,
                px + img.width, py + 30,
                fill=KEY_COLOR, outline='', tags='pet'
            )


# ====== 入口 ======
def main():
    si = SingleInstance()
    if not si.ok:
        # 已有实例在运行，通知它显示窗口
        si.signal_existing()
        time.sleep(0.3)
        sys.exit(0)

    print('🦊 桌面宠物（待机版）已启动！')
    print('  - 左键拖拽移动')
    print('  - 右键菜单：隐藏/退出')
    print('  - 点击托盘图标恢复显示')
    IdlePet(sock=si.sock)
    si.close()


if __name__ == '__main__':
    main()
