# -*- coding: utf-8 -*-
"""crochet_gui.py —— Crochetivity · 奇织妙想（桌面窗口）

只是给 crochet.py 里的 Store 套一层界面。
库存、项目、分段、搜索、够不够 —— 所有逻辑都在 crochet.py 里，这里不重复写。

用法：双击这个文件，或者命令行 py crochet_gui.py
"""

import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox

from crochet import Store, Yarn, Project, Part

# —— 配色 ——
# 一套主题 = 七个颜色。换主题就是换这几个值，界面会整体改用它们。
# 都是低饱和的浅色，看着不扎眼；深浅搭配保证文字读得清。
#
# "sw" 是色块用的颜色，专门代表这套主题的「感觉」，跟 accent 不是一回事：
# 米黄那套的强调色是苔绿（做选中条很好看），但拿它当色块会跟浅绿撞车，
# 所以单独给它配了个棕黄。
THEMES = {
    "米黄": {                      # 现在这个：暖米白 + 苔绿
        "bg": "#faf7f2", "card": "#ffffff",
        "ink": "#33302c", "muted": "#8a8279",
        "accent": "#7a9e7e", "accent_dk": "#5f8263",
        "hdr": "#e9e3d9", "sw": "#b08d57",
    },
    "浅蓝": {
        "bg": "#f2f7fb", "card": "#ffffff",
        "ink": "#2c343a", "muted": "#7d8992",
        "accent": "#7ba3c0", "accent_dk": "#5d88a8",
        "hdr": "#dde8f1", "sw": "#7ba3c0",
    },
    "浅粉": {
        "bg": "#fdf5f6", "card": "#ffffff",
        "ink": "#3a2f31", "muted": "#8f7d80",
        "accent": "#d0a0ac", "accent_dk": "#b57b8a",
        "hdr": "#f4e3e6", "sw": "#d0a0ac",
    },
    "浅绿": {
        "bg": "#f2f9f3", "card": "#ffffff",
        "ink": "#2f3831", "muted": "#7d8a80",
        "accent": "#74a87e", "accent_dk": "#568a63",
        "hdr": "#dcebdf", "sw": "#74a87e",
    },
}
DEFAULT_THEME = "米黄"

# 表格第一行那个「＋ 加一个新的」用这个 iid 占位
NEW_ROW = "__new__"

# Tk 8.6 只认 BMP（U+0000–U+FFFF）。crochet.py 的输出里带 🧶 🐋 这类
# 四字节 emoji，直接塞进控件会抛 TclError。所以界面这一层统一过滤一遍。
_EMOJI_FALLBACK = {
    "\U0001F9F6": "◎",   # 🧶
    "\U0001F40B": "",    # 🐋
    "\U0001F50D": "",    # 🔍
    "\U0001F3A8": "",    # 🎨
    "\U0001F4E6": "",    # 📦
    "\U0001F9F5": "",    # 🧵
    "\U0001F342": "",    # 🍂
    "\uFE0F": "",        # 变体选择符，有的字体渲染成豆腐块
    "\u2705": "✓",       # ✅
    "\u23F8": "‖",       # ⏸
    "\u2B1C": "□",       # ⬜
}


def _safe(text):
    """把 Tk 放不下的字符换成等价的 BMP 字符，其余原样保留。"""
    if not text:
        return ""
    out = []
    for ch in str(text):
        if ord(ch) <= 0xFFFF:
            out.append(ch)
        else:
            out.append(_EMOJI_FALLBACK.get(ch, ""))
    return "".join(out)


class Form(tk.Toplevel):
    """通用表单对话框：给一组字段，返回填好的 dict；取消返回 None。

    字段写法：(key, 标签, 类型, 默认值, 可选项)
    类型：text / float / int / choice
    """

    def __init__(self, master, title, fields, note=""):
        super().__init__(master)
        self.title(title)
        self.t = getattr(master, "t", THEMES[DEFAULT_THEME])
        self.configure(bg=self.t["bg"])
        self.resizable(False, False)
        self.result = None
        self.vars = {}

        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)

        row = 0
        for key, label, kind, default, choices in fields:
            ttk.Label(frm, text=label).grid(
                row=row, column=0, sticky="w", pady=5, padx=(0, 12))
            var = tk.StringVar(value=str(default))
            self.vars[key] = (var, kind)
            if kind == "choice":
                w = ttk.Combobox(frm, textvariable=var, values=choices,
                                 state="readonly", width=26)
            else:
                w = ttk.Entry(frm, textvariable=var, width=28)
            w.grid(row=row, column=1, sticky="we", pady=5)
            row += 1

        if note:
            ttk.Label(frm, text=note, foreground=self.t["muted"],
                      wraplength=340, justify="left").grid(
                row=row, column=0, columnspan=2, sticky="w", pady=(8, 0))
            row += 1

        bar = ttk.Frame(frm)
        bar.grid(row=row, column=0, columnspan=2, sticky="e", pady=(14, 0))
        ttk.Button(bar, text="取消", command=self.destroy).pack(
            side="right", padx=(8, 0))
        ttk.Button(bar, text="保存", command=self._ok).pack(side="right")

        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self.destroy())
        self.transient(master)
        self.grab_set()
        self.focus_force()

    def _ok(self):
        out = {}
        for key, (var, kind) in self.vars.items():
            raw = var.get().strip()
            if kind in ("float", "int"):
                if raw == "":
                    out[key] = 0
                    continue
                try:
                    out[key] = float(raw) if kind == "float" else int(float(raw))
                except ValueError:
                    messagebox.showerror(
                        "填错了", "这一栏要填数字：{}".format(raw), parent=self)
                    return
            else:
                out[key] = raw
        self.result = out
        self.destroy()


class App(tk.Tk):
    SORTS = (("最近动过在前", "recent"),
             ("最早动过在前", "oldest"),
             ("按名字", "name"))

    def __init__(self):
        super().__init__()
        self.title("Crochetivity · 奇织妙想")

        self.store = Store()
        self.selected = None          # ("project"|"yarn", id)
        self._adding = False          # 防止点「＋」那行时重入弹两次

        # 主题：存在存档里，下次打开还是这个
        saved = self.store.meta.get("theme")
        self.theme_name = saved if saved in THEMES else DEFAULT_THEME
        self.t = THEMES[self.theme_name]
        self.configure(bg=self.t["bg"])

        # 摆到屏幕中间偏上，别跑到屏幕外面去
        self.update_idletasks()
        w, h = 1020, 660
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = min(w, sw - 40)
        h = min(h, sh - 80)
        self.geometry("{}x{}+{}+{}".format(w, h, max(0, (sw - w) // 2), 60))
        self.minsize(820, 520)

        self._style()
        self._build()
        self.refresh()

    # —— 外观 ——

    def _style(self):
        t = self.t
        s = ttk.Style(self)
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure(".", background=t["bg"], foreground=t["ink"],
                    font=("Microsoft YaHei UI", 10))
        s.configure("TFrame", background=t["bg"])
        s.configure("TLabel", background=t["bg"], foreground=t["ink"])
        s.configure("Muted.TLabel", foreground=t["muted"])
        s.configure("Title.TLabel", font=("Microsoft YaHei UI", 15, "bold"))
        s.configure("TButton", padding=(12, 6))
        s.configure("Accent.TButton", background=t["accent"], foreground="white")
        s.map("Accent.TButton", background=[("active", t["accent_dk"])])
        s.configure("TNotebook", background=t["bg"], borderwidth=0)
        s.configure("TNotebook.Tab", padding=(18, 8), font=("Microsoft YaHei UI", 10),
                    background=t["hdr"], foreground=t["muted"])
        s.map("TNotebook.Tab",
              background=[("selected", t["card"])],
              foreground=[("selected", t["ink"])],
              # 光靠底色区分不够 —— clam 主题里选中和未选中太像，
              # 再让选中的字加粗、页签高一点，一眼就能看出在哪个页
              font=[("selected", ("Microsoft YaHei UI", 10, "bold"))],
              padding=[("selected", (18, 10)), ("", (18, 7))])
        s.configure("Treeview", rowheight=30, fieldbackground=t["card"],
                    background=t["card"], borderwidth=0)
        s.configure("Treeview.Heading", font=("Microsoft YaHei UI", 9, "bold"),
                    foreground=t["muted"])
        s.map("Treeview", background=[("selected", t["accent"])],
              foreground=[("selected", "white")])

    def _swatch_edge(self, name):
        """当前主题那个色块用深色描边，一眼看得出选的是哪个。"""
        return self.t["ink"] if name == self.theme_name else self.t["bg"]

    def set_theme(self, name):
        """换主题。ttk 的样式改完会自动重画，但直接设过颜色的控件要手动跟着换。"""
        if name not in THEMES:
            return
        self.theme_name = name
        self.t = THEMES[name]
        self.configure(bg=self.t["bg"])
        self._style()

        if hasattr(self, "detail"):
            self.detail.configure(bg=self.t["card"], fg=self.t["ink"])
        for tree in (getattr(self, "proj_tree", None),
                     getattr(self, "yarn_tree", None)):
            if tree is not None:
                tree.tag_configure("new", foreground=self.t["accent_dk"])
        if hasattr(self, "theme_box"):
            self.theme_box.configure(bg=self.t["bg"])
        for n, sw in getattr(self, "_swatches", {}).items():
            sw.configure(highlightbackground=self._swatch_edge(n))

        self.store.meta["theme"] = name
        self.store.save()

    def _build(self):
        root = ttk.Frame(self, padding=16)
        root.pack(fill="both", expand=True)

        # —— 顶栏：标题 + 搜索 + 排序 ——
        top = ttk.Frame(root)
        top.pack(fill="x", pady=(0, 12))

        ttk.Label(top, text="奇织妙想", style="Title.TLabel").pack(side="left")

        # 主题色：四个小色块，点一下就换整套配色
        self._swatches = {}
        theme_box = tk.Frame(top, bg=self.t["bg"])
        theme_box.pack(side="left", padx=(18, 0))
        for name, pal in THEMES.items():
            sw = tk.Frame(theme_box, width=16, height=16,
                          bg=pal["sw"], cursor="hand2",
                          highlightthickness=2,
                          highlightbackground=self._swatch_edge(name))
            sw.pack(side="left", padx=2)
            sw.pack_propagate(False)
            sw.bind("<Button-1>", lambda e, n=name: self.set_theme(n))
            self._swatches[name] = sw
        self.theme_box = theme_box

        self.sort_var = tk.StringVar(value=self.SORTS[0][0])
        sort_box = ttk.Combobox(top, textvariable=self.sort_var, state="readonly",
                                width=14, values=[x[0] for x in self.SORTS])
        sort_box.pack(side="right", padx=(8, 0))
        sort_box.bind("<<ComboboxSelected>>", lambda e: self.refresh())

        search_box = ttk.Frame(top)
        search_box.pack(side="right", fill="x", expand=True, padx=(24, 0))
        ttk.Label(search_box, text="搜").pack(side="left", padx=(0, 6))
        self.kw_var = tk.StringVar()
        entry = ttk.Entry(search_box, textvariable=self.kw_var)
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<KeyRelease>", lambda e: self.refresh())
        self.search_entry = entry

        ttk.Label(root, text="随便搜：项目名 · 针号 · 品牌 · 颜色 · 分段名",
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 8))

        # —— 底栏按钮 ——
        # 必须先把底栏 pack 到 bottom，再让 body 去 expand。
        # 反过来的话，Text 控件默认要 80x24 字符的位置，会把底栏挤成 0 高
        # —— 按钮就整个不见了（踩过，用户以为「没有加项目的按钮」）。
        bar = ttk.Frame(root)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(bar, text="＋ 加线", command=self.act_add_yarn).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="＋ 加项目", command=self.act_add_project).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="用掉线", command=self.act_consume).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="记进度", command=self.act_mark).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="完成一段", command=self.act_done_part).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="导入计数", command=self.act_import_count).pack(side="left")
        ttk.Button(bar, text="刷新", command=self.refresh).pack(side="right")

        ttk.Label(root,
                  text="点一行看详情 · 双击一行改它 · 或者点表格最上面那行「＋ 加新的」",
                  style="Muted.TLabel").pack(side="bottom", anchor="w", pady=(8, 0))

        # —— 主体：左列表 右详情 ——
        body = ttk.Frame(root)
        body.pack(side="top", fill="both", expand=True)

        self.nb = ttk.Notebook(body)
        self.nb.pack(side="left", fill="both", expand=False)
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self._on_tab())

        self.proj_wrap, self.proj_tree = self._make_tree(self.nb, [
            ("name", "项目", 210),
            ("status", "状态", 70),
            ("needle", "针", 80),
            ("idle", "晾了", 80),
        ])
        self.nb.add(self.proj_wrap, text="项目")

        self.yarn_wrap, self.yarn_tree = self._make_tree(self.nb, [
            ("name", "线", 190),
            ("color", "颜色", 110),
            ("stock", "剩", 80),
        ])
        self.nb.add(self.yarn_wrap, text="毛线")

        self.proj_tree.bind("<Double-1>", lambda e: self._edit_project())
        self.yarn_tree.bind("<Double-1>", lambda e: self._edit_yarn())

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(14, 0))
        self.detail = tk.Text(right, wrap="word", font=("Microsoft YaHei UI", 10),
                              width=40, height=10,
                              bg=self.t["card"], fg=self.t["ink"], relief="flat",
                              padx=16, pady=14,
                              spacing1=2, spacing3=4, highlightthickness=0)
        self.detail.pack(fill="both", expand=True)

    def _make_tree(self, parent, columns):
        # 注意：这里不能 pack —— notebook 的页要被 nb.add() 接管，
        # 自己 pack 进去会和另一个页叠在一起（踩过一次）。
        wrap = ttk.Frame(parent)
        tree = ttk.Treeview(wrap, columns=[c[0] for c in columns],
                            show="headings", selectmode="browse", height=18)
        for key, title, width in columns:
            tree.heading(key, text=title)
            tree.column(key, width=width, anchor="w")
        sb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        tree.tag_configure("new", foreground=self.t["accent_dk"])
        tree.bind("<<TreeviewSelect>>", lambda e: self._on_select())
        return wrap, tree

    # —— 刷新 ——

    def _order(self):
        for label, key in self.SORTS:
            if label == self.sort_var.get():
                return key
        return "recent"

    def refresh(self):
        try:
            found = self.store.search(self.kw_var.get(), self._order())
        except Exception as e:                     # 不让界面因为数据问题崩掉
            messagebox.showerror("读取出错", str(e))
            return

        kw_active = bool(self.kw_var.get().strip())
        for tree, items, make, add_label in (
                (self.proj_tree, found["projects"], self._proj_row, "＋ 加一个新项目"),
                (self.yarn_tree, found["yarns"], self._yarn_row, "＋ 加一卷新线")):
            tree.delete(*tree.get_children())
            # 表格第一行就是「加新的」—— 搜索的时候先不显示，免得干扰结果
            if not kw_active:
                vals = [add_label] + [""] * (len(tree["columns"]) - 1)
                tree.insert("", "end", iid=NEW_ROW, values=vals, tags=("new",))
            for obj in items:
                rid = obj.project_id if hasattr(obj, "project_id") else obj.yarn_id
                tree.insert("", "end", iid=rid, values=make(obj))

        if self.selected:
            kind, rid = self.selected
            tree = self.proj_tree if kind == "project" else self.yarn_tree
            if tree.exists(rid):
                tree.selection_set(rid)
                self._render_detail(kind, rid)
                return
        self._render_detail(None, None)

    def _proj_row(self, p):
        if p.done:
            status = "✓ 完工"
        elif p.shelved:
            status = "‖ 搁置"
        else:
            status = "在织"
        days = p.idle_days()
        idle = "" if days is None else ("今天" if days == 0 else "{} 天".format(days))
        return (p.name, status, p.needle, idle)

    def _yarn_row(self, y):
        return ("{}·{}".format(y.brand, y.series), y.color_label(),
                "{:g} 团".format(round(y.remain, 2)))

    # —— 详情 ——

    def _on_tab(self):
        self.selected = None
        self.refresh()

    def _on_select(self):
        tree = self.proj_tree if self.nb.index("current") == 0 else self.yarn_tree
        sel = tree.selection()
        if not sel:
            return
        if sel[0] == NEW_ROW:
            self._on_new_row(tree)
            return
        kind = "project" if tree is self.proj_tree else "yarn"
        self.selected = (kind, sel[0])
        self._render_detail(kind, sel[0])

    def _on_new_row(self, tree):
        """点「＋ 加一个新的」那一行 —— 直接开表单。"""
        if self._adding:
            return
        self._adding = True
        try:
            if tree is self.proj_tree:
                self.act_add_project()
            else:
                self.act_add_yarn()
        finally:
            self._adding = False

    def _render_detail(self, kind, rid):
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")

        if kind is None:
            self.detail.insert("end", "左边选一个项目或一条线\n\n"
                                      "上面那个框可以随便搜：\n"
                                      "  魔女披肩 / 十刻雪宝 / 4.0mm / 主体\n")
        elif kind == "project":
            p = self.store.projects.get(rid)
            if p:
                self.detail.insert("end", _safe(p.show(self.store)))
                if p.yarns:
                    self.detail.insert("end", _safe("\n\n" + self.store.enough_report(p)))
        else:
            y = self.store.yarns.get(rid)
            if y:
                self.detail.insert("end", _safe(y.show()))
                self.detail.insert("end", _safe("\n\n" + self.store.yarn_report(y.yarn_id)))

        self.detail.configure(state="disabled")

    # —— 动作 ——

    def _current_project(self):
        if self.selected and self.selected[0] == "project":
            return self.store.projects.get(self.selected[1])
        return None

    def _current_yarn(self):
        if self.selected and self.selected[0] == "yarn":
            return self.store.yarns.get(self.selected[1])
        return None

    def _ask(self, title, fields, note=""):
        dlg = Form(self, title, fields, note)
        self.wait_window(dlg)
        return dlg.result

    # —— 双击改已有的 ——

    def _edit_yarn(self):
        y = self._current_yarn()
        if y is None:
            return
        data = self._ask("改线 · {}".format(y.short()), [
            ("brand", "品牌", "text", y.brand, None),
            ("series", "系列", "text", y.series, None),
            ("color", "颜色", "text", y.color, None),
            ("code", "色号", "text", y.color_code, None),
            ("skeins", "买了几团", "float", y.skeins, None),
            ("weight", "一团多少克", "float", y.weight_g, None),
            ("price", "一团多少钱", "float", y.price, None),
        ], "改完点保存。团数改成 0 就等于从库存里清掉。")
        if not data:
            return
        if not data["brand"] or not data["series"]:
            messagebox.showwarning("还差一点", "品牌和系列不能空")
            return
        y.brand = data["brand"]
        y.series = data["series"]
        y.color = data["color"]
        y.color_code = data["code"]
        y.skeins = data["skeins"]
        y.weight_g = data["weight"]
        y.price = data["price"]
        self.store.save()
        self.refresh()

    def _edit_project(self):
        p = self._current_project()
        if p is None:
            return
        data = self._ask("改项目 · {}".format(p.name), [
            ("name", "项目名", "text", p.name, None),
            ("needle", "针号", "text", p.needle, None),
            ("link", "图解/链接", "text", p.link, None),
            ("total", "总进度", "int", p.total, None),
            ("unit", "进度单位", "text", p.unit, None),
            ("need", "预计用几团", "float", p.need, None),
        ], "状态用「搁置」「复工」按钮改。")
        if not data:
            return
        if not data["name"] or not data["needle"]:
            messagebox.showwarning("还差一点", "项目名和针号不能空")
            return
        p.name = data["name"]
        p.needle = data["needle"]
        p.link = data["link"]
        p.total = data["total"]
        p.unit = data["unit"] or p.unit
        p.need = data["need"]
        p.touch()
        self.store.save()
        self.refresh()

    def act_add_yarn(self):
        data = self._ask("加一卷线", [
            ("brand", "品牌", "text", "", None),
            ("series", "系列", "text", "", None),
            ("color", "颜色", "text", "", None),
            ("code", "色号", "text", "", None),
            ("skeins", "买了几团", "float", 1, None),
            ("weight", "一团多少克", "float", 0, None),
            ("price", "一团多少钱", "float", 0, None),
        ], "只有品牌和系列是必填。克重和价格不记得就留 0。")
        if not data:
            return
        if not data["brand"] or not data["series"]:
            messagebox.showwarning("还差一点", "品牌和系列得填一个")
            return
        y = self.store.add_yarn(Yarn(
            data["brand"], data["series"], color=data["color"],
            color_code=data["code"], skeins=data["skeins"] or 1,
            weight_g=data["weight"], price=data["price"]))
        self.selected = ("yarn", y.yarn_id)
        self.nb.select(1)
        self.kw_var.set("")      # 不然新加的会被搜索条件筛掉，看着像没加成功
        self.refresh()

    def act_add_project(self):
        data = self._ask("开一个新项目", [
            ("name", "项目名", "text", "", None),
            ("needle", "针号", "text", "4.0mm", None),
            ("link", "图解/链接", "text", "", None),
            ("total", "总进度（圈/行/份）", "int", 0, None),
            ("unit", "进度单位", "text", "圈", None),
            ("need", "预计用几团", "float", 0, None),
        ], "总进度不填也行，之后可以用「记进度」。")
        if not data:
            return
        if not data["name"] or not data["needle"]:
            messagebox.showwarning("还差一点", "项目名和针号得填")
            return
        p = self.store.add_project(Project(
            data["name"], data["needle"], link=data["link"],
            total=data["total"], unit=data["unit"] or "圈",
            need=data["need"]))
        self.selected = ("project", p.project_id)
        self.nb.select(0)
        self.kw_var.set("")      # 不然新加的会被搜索条件筛掉，看着像没加成功
        self.refresh()

    def act_consume(self):
        y = self._current_yarn()
        data = self._ask("用掉线", [
            ("yarn", "哪条线（编号或名字）", "text", y.yarn_id if y else "", None),
            ("skeins", "用掉几团", "float", 0.5, None),
        ], "0.5 就是半团，0.3 就是三成。不建项目，只扣库存。")
        if not data:
            return
        try:
            yy = self.store.consume(data["yarn"], data["skeins"])
        except (KeyError, ValueError) as e:
            messagebox.showerror("不行", str(e))
            return
        self.selected = ("yarn", yy.yarn_id)
        self.nb.select(1)
        self.refresh()

    def act_mark(self):
        p = self._current_project()
        parts = [x.name for x in p.parts] if p else []
        data = self._ask("记进度", [
            ("project", "项目", "text", p.name if p else "", None),
            ("part", "哪一段", "choice", parts[0] if parts else "", parts or None),
            ("round_no", "做到第几圈/行", "int", 1, None),
            ("stitch", "第几针", "int", 0, None),
        ], "第 8 圈收尾、第 9 圈没起针，就填 9 和 0。")
        if not data:
            return
        try:
            self.store.mark_part(data["project"], data["part"],
                                 data["round_no"], data["stitch"])
        except (KeyError, ValueError) as e:
            messagebox.showerror("不行", str(e))
            return
        self.selected = ("project", self.store.project(data["project"]).project_id)
        self.nb.select(0)
        self.refresh()

    def act_done_part(self):
        p = self._current_project()
        parts = [x.name for x in p.parts] if p else []
        data = self._ask("完成一段", [
            ("project", "项目", "text", p.name if p else "", None),
            ("part", "哪一段", "choice", parts[0] if parts else "", parts or None),
        ], "打勾之后，下一段会自动成为「正在做」。")
        if not data:
            return
        try:
            self.store.complete_part(data["project"], data["part"])
        except (KeyError, ValueError) as e:
            messagebox.showerror("不行", str(e))
            return
        self.refresh()

    # —— 从计数器导入 ——

    def act_import_count(self):
        """读同目录下钩织计数器留下的 quanshu.txt，记进项目进度。

        只读那个文件，不写它 —— 它是别人程序的东西。
        """
        qpath = Path(__file__).resolve().parent / "quanshu.txt"
        if not qpath.exists():
            messagebox.showinfo("没找到计数器文件", _safe(
                "没找到 quanshu.txt。\n\n"
                "它应该和本程序在同一个文件夹：\n{}\n\n"
                "先在这个文件夹里跑一次「钩织计数器.py」，"
                "按几下 y，它就会生成这个文件。".format(qpath.parent)))
            return

        try:
            n = int(qpath.read_text(encoding="utf-8").strip())
        except (OSError, ValueError) as e:
            messagebox.showerror("读不了计数器文件",
                                 _safe("{}\n\n{}".format(qpath, e)))
            return

        if n <= 0:
            messagebox.showinfo("计数器是 0",
                                _safe("计数器上还是 0，先去织两圈吧 🐋"))
            return

        # 跟上次导入的数一样，多半是忘了回计数器按 r 重置
        if str(self.store.meta.get("last_count")) == str(n):
            if not messagebox.askyesno("好像导入过", _safe(
                    "计数器上还是 {}，跟上次导入的一样。\n\n"
                    "是不是忘了回计数器按 r 重置？\n\n"
                    "确定要再记一次吗？".format(n))):
                return

        wip = [p for p in self.store.projects.values()
               if p.status == "在织" and p.parts]
        if not wip:
            messagebox.showinfo("没有能导入的项目", _safe(
                "导入要写进某个项目的「某一段」，\n"
                "但现在没有「在织」且已经分过段的项目。\n\n"
                "先在窗口里给项目加部分吧。"))
            return

        cur = self._current_project()
        if cur is not None and cur in wip:
            p = cur
        else:
            data = self._ask("导入计数", [
                ("project", "记到哪个项目", "choice", wip[0].name,
                 [x.name for x in wip]),
            ], "只列「在织」且已经分过段的项目。")
            if not data:
                return
            p = next((x for x in wip if x.name == data["project"]), wip[0])

        curpart = p.current_part() or p.parts[0]
        fields = [
            ("part", "哪一段", "choice", curpart.name,
             [x.name for x in p.parts]),
            ("mode", "这 {} 圈是".format(n), "choice", "接着上次织的",
             ["接着上次织的", "总共织到第 {} 圈".format(n)]),
        ]

        note = "计数器上是 {} 圈，「{}」现在记在{}。".format(
            n, curpart.name, curpart.where())

        yarn_fields = []
        for rec in p.yarns:
            y = self.store.yarns.get(rec["yarn_id"])
            if y is not None and y.weight_g:
                yarn_fields.append(y)
        for y in yarn_fields:
            fields.append(("rem_" + y.yarn_id,
                           "{} 还剩（团）".format(y.short()),
                           "float", round(max(y.remain, 0), 2), None))
        if yarn_fields:
            note += "\n\n顺手核一下库存：看一眼那团线，不对就改。不改就按原样。"

        data = self._ask("导入计数 · {}".format(p.name), fields, note)
        if not data:
            return

        part = p.find_part(data["part"])
        if part is None:
            messagebox.showerror("不行", "找不到这一段")
            return

        new_no = part.round_no + n if data["mode"].startswith("接着") else n
        try:
            self.store.mark_part(p, part.name, new_no, 0)
        except (KeyError, ValueError) as e:
            messagebox.showerror("不行", str(e))
            return

        changed = []
        for y in yarn_fields:
            key = "rem_" + y.yarn_id
            if key not in data:
                continue
            before = round(max(y.remain, 0), 2)
            try:
                self.store.set_remaining(y, data[key])
            except ValueError as e:
                messagebox.showwarning("库存没改", str(e))
                continue
            after = round(max(y.remain, 0), 2)
            if abs(after - before) > 1e-9:
                changed.append("{}：{:g} → {:g} 团".format(y.short(), before, after))

        self.store.meta["last_count"] = n
        self.store.save()

        self.selected = ("project", p.project_id)
        self.nb.select(0)
        self.refresh()

        msg = "{} · {} 记到 {}".format(p.name, part.name, part.where())
        if changed:
            msg += "\n\n库存已更新：\n" + "\n".join(changed)
        msg += "\n\n（记得回计数器按 r 归零，不然下次会重复加）"
        messagebox.showinfo("记上了", _safe(msg))


if __name__ == "__main__":
    App().mainloop()
