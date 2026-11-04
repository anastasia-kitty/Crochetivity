# crochet.py —— 钩织小管家 V0.12
#
# V0.1 → V0.2 补上了：
#   1. 自动存盘   —— 每次改动都写进 crochet_data.json，关掉再开数据还在
#   2. 库存扣减   —— Yarn 有「买了几团 / 已用多少克」，项目用料会真的从库存里扣
#   3. 反向查询   —— 拿一条线，反查「我以前用它上过哪些针号、织过什么」
#
# V0.2 → V0.3 补上了：
#   4. 用完一团   —— 手上那团用光时记一笔，剩下的零头单独算，库存自动对齐到整团
#   5. 同色系汇总 —— 同一种颜色买了好几个牌子/批次时，加起来还剩多少、够不够
#
# V0.3 → V0.4 补上了：
#   6. 完工收尾   —— 项目织完时逐个核对实际用量、处理零头、把剩线放回库存
#
# V0.4 → V0.5 补上了：
#   7. 用掉/退回  —— 零碎小东西不建项目档案，但线照样要扣，否则库存虚高
#
# V0.5 → V0.6 补上了：
#   8. 颜色按品牌分开 —— 同品牌同色号才合并；不同牌子有色差，混着算会误导
#
# V0.6 → V0.7：
#   9. 长度改可选     —— 线长本来就是配角，不知道就不填，别卡在入库这一步
#
# V0.7 → V0.8 补上了：
#   10. 接着织        —— 在织的项目按晾了多久排队，一眼恢复针号、图解、剩线
#                        隔几个月重新拿起半成品时，不用再翻三个命令拼信息
#
# V0.8 → V0.9 补上了：
#   11. 补录旧项目    —— 加项目 新增 --current（织到哪了）和 --last（最后动过），
#                        半路接手的老项目也能一次录对，不用靠 推进 去凑
#   12. 价格改可选    —— 不记得单价也能入库，统计里会标注「N 条线没填价格」
#
# V0.9 → V0.10 补上了：
#   13. 改线 / 改项目 —— 录错了能改，不用手改 JSON。
#                        改项目 还能把「最后动过」调回去 —— 因为 用线 会把
#                        时间刷成今天，补录历史用量之后得能改回来
#
# V0.10 → V0.11 补上了：
#   14. 够不够        —— 按「已用 ÷ 进度」外推整件要多少，对比库存，
#                        提前告诉你撑不撑得到完工
#
# V0.11 → V0.12：
#   15. 够不够 大改    —— ① 加 --need：铺子上写了「约 500g」就直接填，
#                            不必等织出进度才能算（这才是「开工前够不够」）
#                         ② 同品牌同系列的线合并成「线种」，几批、几条零头
#                            全部加起来 —— 按单条算会低估「我凑得出多少」
#                         ③ 差量按团重换算成「该补 N 团「某牌·某系列」」
#                         ④ 差得不足 5% 且不到 10g 时不再报警，改成
#                            「长短灵活的话可以不管」—— 围巾多织一行无所谓
#
# 用法一（命令行）：
#   py crochet.py 加线 苏苏姐家 四股牛奶棉 棉 50 5.90 --color 浅天蓝 --code 75 --skeins 3
#   py crochet.py 加项目 小鲸鱼玩偶 2.5mm --total 60 --yarn w01:60
#   py crochet.py 推进 小鲸鱼玩偶 60
#   py crochet.py 接着织
#   py crochet.py 收尾 小鲸鱼玩偶
#   py crochet.py 用完一团 奶白
#   py crochet.py 用掉 浅宝蓝 15
#   py crochet.py 同色 蓝
#   py crochet.py 反查 w01
#   py crochet.py 列
#
# 用法二（当库用）：
#   from crochet import Store, Yarn, Project
#   store = Store()                 # 自动读取 crochet_data.json
#   y = store.add_yarn(Yarn("雪妃尔", "五股", "腈纶", 100, 200, 19.9, "雾霾蓝", "37"))
#   p = store.add_project(Project("兔子挂件", "3.0mm", total=20))
#   store.use(p, y, 35)             # 登记用料 35g，同时从库存扣掉
#   store.advance(p, 5)
#   print(store.yarn_report(y.yarn_id))

from pathlib import Path
from datetime import datetime
import json
import math
import re
import sys
import unicodedata


def _enable_utf8():
    """Windows 控制台默认 GBK，直接 print 🧶 会 UnicodeEncodeError，这里切到 UTF-8。

    在 import 时就直接调用，这样不管是命令行跑、还是自己写脚本 import 进来，
    打印中文和 emoji 都不会崩。
    """
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        except Exception:
            pass


_enable_utf8()

# 默认存档就放在脚本旁边，想换位置传 path 或 --data 即可
DATA_FILE = Path(__file__).resolve().parent / "crochet_data.json"

# 针号归一化：2.5mm / 2.5 / 2.5 号 都归成 "2.5"，这样按针号归组时不会散架。
# 像 "5/0"（日本针号）这种没有单一数字的，就原样保留。
_NEEDLE_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*(?:mm|毫米|号)?$", re.I)


def normalize_needle(text):
    s = str(text).strip()
    m = _NEEDLE_RE.match(s)
    if m:
        # 按数值归一，否则 "3mm" 和 "3.0mm" 会被当成两根不同的针
        return "{:g}".format(float(m.group(1)))
    return s.lower().replace(" ", "")


def _money(x):
    """价格统一两位小数——V0.1 里 ¥{price} 会把 12.80 显示成 ¥12.8。"""
    return "¥{:.2f}".format(x)


def normalize_color(text):
    """颜色归一：「雾霾 蓝」「雾霾蓝」「雾霾蓝 」当成同一个色。"""
    return "".join(str(text).split()).lower()


def _squash(text):
    """把连续的空白（空格/制表符/换行）压成一个空格。

    从表格里粘贴过来的颜色名经常夹着 \\t，不清掉会把终端里的表格顶歪。
    """
    return " ".join(str(text).split())


def _width(text):
    """中文/emoji 在终端里占两个字符宽，len() 算不准，对齐得看这个。"""
    return sum(2 if unicodedata.east_asian_width(c) in "WFA" else 1 for c in text)


def _pad(text, width):
    """按显示宽度补空格，让中文表格能对齐。"""
    return text + " " * max(0, width - _width(text))


def _parse_day(text):
    """把 '2026-09-24' / '2026/9/24' / '2026-09-24 20:30' 转成 ISO 时间串。

    认不出来就返回空字符串 —— 宁可当作没填，也不要瞎猜一个日期。
    """
    s = str(text).strip().replace("/", "-").replace("年", "-")
    s = s.replace("月", "-").replace("日", "")
    if not s:
        return ""
    try:
        return datetime.fromisoformat(s).isoformat(timespec="seconds")
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M"):
        try:
            return datetime.strptime(s, fmt).isoformat(timespec="seconds")
        except ValueError:
            continue
    return ""


def _gap_text(days):
    """把「晾了多少天」说成人话。"""
    if days is None:
        return "时间未知（老记录没有时间戳）"
    if days <= 0:
        return "今天动过"
    if days == 1:
        return "昨天动过"
    if days < 30:
        return "晾了 {} 天".format(days)
    months = days // 30
    if months < 12:
        return "晾了 {} 天（约 {} 个月）".format(days, months)
    return "晾了 {} 天（一年多了）".format(days)


class Yarn:
    """一卷（一批）毛线。前 8 个参数保持 V0.1 的顺序，老代码不用改。"""

    def __init__(self, brand, series, material, weight_g, length_m, price,
                 color="", color_code="", skeins=1, used_g=0, yarn_id="",
                 waste_g=0):
        self.brand = _squash(brand)            # 品牌
        self.series = _squash(series)          # 系列
        self.material = _squash(material)      # 材质
        self.weight_g = weight_g      # 单团克重
        self.length_m = length_m      # 单团长度
        self.price = price            # 单团价格
        self.color = _squash(color)            # 颜色
        self.color_code = _squash(color_code)  # 色号
        self.skeins = skeins          # 买了几团
        self.used_g = used_g          # 累计用掉多少克（含零头）
        self.yarn_id = yarn_id        # 库存编号 w01、w02……
        self.waste_g = waste_g        # 其中记成「零头」的克数（一团用剩的碎头）

    # —— 库存 ——

    @property
    def total_g(self):
        """入库总克数"""
        return self.skeins * self.weight_g

    @property
    def remain_g(self):
        """还剩多少克"""
        return self.total_g - self.used_g

    @property
    def remain_skeins(self):
        """还剩约几团"""
        if not self.weight_g:
            return 0.0
        return self.remain_g / self.weight_g

    @property
    def value(self):
        """这批线的总价"""
        return self.skeins * self.price

    def short(self):
        """一行短描述，给项目用料列表用"""
        return "{}·{} {}".format(self.brand, self.series, self.color or "未标色")

    def color_label(self):
        """这个颜色的显示名：有色号就带上色号。

        苏苏姐家、雪妃尔这类品牌色号可靠，用「75号 浅天蓝」；
        lifeyarn 色号不好记，只填颜色名就显示「浅宝蓝」。
        """
        if self.color_code and self.color:
            return "{}号 {}".format(self.color_code, self.color)
        if self.color_code:
            return "{}号".format(self.color_code)
        return self.color or "（未标色）"

    def color_key(self):
        """归组用的键：品牌 + 色号（没色号就用颜色名）。

        不同品牌一律分开 —— 同名不同牌子的线有色差，混在一起算会误导。
        同品牌同色号的多次购买会合并，那才真的是一回事。
        """
        ident = self.color_code or self.color
        return (_squash(self.brand).lower(), normalize_color(ident))

    def _stock_text(self):
        if not self.weight_g:
            return "已用 {:g}g".format(self.used_g)
        if self.remain_g < 0:
            return "⚠️ 超用 {:g}g（已经用完啦）".format(-self.remain_g)
        txt = "剩 {:g}g（≈{:.1f} 团）".format(self.remain_g, self.remain_skeins)
        if self.waste_g:
            txt += " · 零头 {:g}g".format(self.waste_g)
        return txt

    def show(self):
        if self.color and self.color_code:
            colortxt = "{}({})".format(self.color, self.color_code)
        elif self.color_code:
            # 只记得色号、叫不出颜色名，也别显示成 "(88)" 这种怪样子
            colortxt = "{}号".format(self.color_code)
        else:
            colortxt = self.color
        size = "{:g}g".format(self.weight_g)
        if self.length_m:
            size += "/{:g}m".format(self.length_m)
        head = "{}{}·{} | {} | {} | {} | {}".format(
            (self.yarn_id + " ") if self.yarn_id else "",
            self.brand, self.series, self.material,
            colortxt, size, _money(self.price))
        return "{} | {}".format(head, self._stock_text())

    # —— 存盘 ——

    def to_dict(self):
        return {
            "yarn_id": self.yarn_id, "brand": self.brand, "series": self.series,
            "material": self.material, "weight_g": self.weight_g,
            "length_m": self.length_m, "price": self.price, "color": self.color,
            "color_code": self.color_code, "skeins": self.skeins,
            "used_g": self.used_g, "waste_g": self.waste_g,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            brand=d.get("brand", ""), series=d.get("series", ""),
            material=d.get("material", ""), weight_g=d.get("weight_g", 0),
            length_m=d.get("length_m", 0), price=d.get("price", 0),
            color=d.get("color", ""), color_code=d.get("color_code", ""),
            skeins=d.get("skeins", 1), used_g=d.get("used_g", 0),
            yarn_id=d.get("yarn_id", ""), waste_g=d.get("waste_g", 0),
        )


class Project:
    """一个钩织项目。前 7 个参数保持 V0.1 的顺序。

    yarns 里不再放 Yarn 对象了，改放 {"yarn_id": "w01", "used_g": 60}：
    同一条线被多个项目引用时不会各存一份互相打架，也能直接存进 JSON。
    """

    def __init__(self, name, needle, yarns=None, link="", current=0, total=0,
                 unit="圈", project_id="", status="在织", updated="", need_g=0):
        self.name = name
        self.needle = needle        # 针号（自由文本，查的时候会自动归一）
        self.yarns = []             # 用料：[{"yarn_id": ..., "used_g": ...}]
        self.link = link            # 教程/图解
        self.current = current      # 当前进度
        self.total = total          # 总进度
        self.unit = unit            # 圈 / 行
        self.project_id = project_id
        self.status = status        # 在织 / 完工
        self.updated = updated      # 最后一次动过的时刻（ISO 字符串，可为空）
        self.need_g = need_g        # 整件预计要吃多少克（0 = 没指定，按进度反推）
        self._pending = []          # 还没入库的 Yarn 对象，Store.add_project 时补登记

        for item in (yarns or []):
            self.link_yarn(item)

    def touch(self):
        """记下“刚刚动过”。推进、用料、收尾都会调用它。"""
        self.updated = datetime.now().isoformat(timespec="seconds")
        return self.updated

    def idle_days(self, now=None):
        """晾了多少天。没有记录、或格式不对时返回 None（老存档就是这样）。"""
        if not self.updated:
            return None
        try:
            then = datetime.fromisoformat(self.updated)
        except (TypeError, ValueError):
            return None
        seconds = ((now or datetime.now()) - then).total_seconds()
        return max(0, int(seconds // 86400))

    def link_yarn(self, item, used_g=0):
        """登记一条用料。item 可以是 Yarn 对象，也可以是 {"yarn_id":..,"used_g":..}。"""
        if isinstance(item, Yarn):
            rec = {"yarn_id": item.yarn_id, "used_g": used_g}
            if not item.yarn_id:
                self._pending.append((rec, item))
        else:
            rec = {"yarn_id": item.get("yarn_id", ""), "used_g": item.get("used_g", 0)}

        # 同一条线已经登记过就累加用量，不重复开一行
        for r in self.yarns:
            if rec["yarn_id"] and r["yarn_id"] == rec["yarn_id"]:
                r["used_g"] += rec["used_g"]
                return r
        self.yarns.append(rec)
        return rec

    @property
    def percent(self):
        if not self.total:
            return 0.0
        return min(100.0, max(0.0, self.current * 100.0 / self.total))

    @property
    def done(self):
        return self.status == "完工"

    def show(self, store=None):
        """store 传进来才能把 yarn_id 翻译成「品牌·系列 颜色」。"""
        if not self.yarns:
            yarn_txt = "（未登记）"
        elif store is None:
            yarn_txt = "、".join(r["yarn_id"] or "?" for r in self.yarns)
        else:
            parts = []
            for r in self.yarns:
                y = store.yarns.get(r["yarn_id"])
                label = y.short() if y else "（已删除 {}）".format(r["yarn_id"] or "未入库线")
                if r["used_g"]:
                    label += " 用 {:g}g".format(r["used_g"])
                parts.append(label)
            yarn_txt = "、".join(parts)

        prog = "{}/{}{}".format(self.current, self.total, self.unit)
        if self.total:
            prog += "（{:.0f}%）".format(self.percent)

        return "🧶 {}{}｜针 {}｜进度 {}\n   用料：{}\n   图解：{}".format(
            self.name, " ✅" if self.done else "", self.needle, prog,
            yarn_txt, self.link or "（没存）")

    def to_dict(self):
        return {
            "project_id": self.project_id, "name": self.name, "needle": self.needle,
            "yarns": [dict(r) for r in self.yarns], "link": self.link,
            "current": self.current, "total": self.total, "unit": self.unit,
            "status": self.status, "updated": self.updated, "need_g": self.need_g,
        }

    @classmethod
    def from_dict(cls, d):
        p = cls(name=d.get("name", ""), needle=d.get("needle", ""),
                link=d.get("link", ""), current=d.get("current", 0),
                total=d.get("total", 0), unit=d.get("unit", "圈"),
                project_id=d.get("project_id", ""), status=d.get("status", "在织"),
                updated=d.get("updated", ""), need_g=d.get("need_g", 0))
        for rec in d.get("yarns", []):
            p.yarns.append({"yarn_id": rec.get("yarn_id", ""),
                            "used_g": rec.get("used_g", 0)})
        return p


class Store:
    """线 + 项目的大仓库。每次改动自动存盘，不用记得按保存。"""

    def __init__(self, path=None):
        self.path = Path(path) if path else DATA_FILE
        self.yarns = {}       # yarn_id -> Yarn
        self.projects = {}    # project_id -> Project
        self._seq = {"w": 0, "p": 0}
        self.load()

    # —— 存盘 ——

    def load(self):
        if not self.path.exists():
            return False
        try:
            # utf-8-sig 能兼容记事本存出来的「UTF-8 带 BOM」
            raw = json.loads(self.path.read_text(encoding="utf-8-sig"))
        except (ValueError, OSError) as e:
            # 存档坏了先把原文件改名留证，否则下一次 save() 会把它盖掉
            broken = self.path.with_name(self.path.name + ".broken")
            try:
                self.path.replace(broken)
                where = "原文件已备份到 {}".format(broken.name)
            except OSError:
                where = "备份失败，请先别存盘"
            print("⚠️ 读不了存档 {}：{}（先用空库存继续；{}）".format(
                self.path, e, where))
            return False

        for d in raw.get("yarns", []):
            y = Yarn.from_dict(d)
            self.yarns[y.yarn_id] = y
        for d in raw.get("projects", []):
            p = Project.from_dict(d)
            self.projects[p.project_id] = p

        seq = raw.get("seq", {})
        self._seq["w"] = max(int(seq.get("w", 0)), len(self.yarns))
        self._seq["p"] = max(int(seq.get("p", 0)), len(self.projects))
        return True

    def save(self):
        data = {
            "version": 2,
            "seq": self._seq,
            "yarns": [y.to_dict() for y in self.yarns.values()],
            "projects": [p.to_dict() for p in self.projects.values()],
        }
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                           encoding="utf-8")
            tmp.replace(self.path)   # 先写临时文件再替换，写一半断电也不会毁存档
        except OSError as e:
            print("⚠️ 存盘失败：{}".format(e))
            return False
        return True

    # —— 编号 ——

    def _next_id(self, kind, taken):
        while True:
            self._seq[kind] = self._seq.get(kind, 0) + 1
            cand = "{}{:02d}".format(kind, self._seq[kind])
            if cand not in taken:
                return cand

    # —— 入库 ——

    def add_yarn(self, yarn):
        if not yarn.yarn_id or yarn.yarn_id in self.yarns:
            yarn.yarn_id = self._next_id("w", self.yarns)
        self.yarns[yarn.yarn_id] = yarn
        self.save()
        return yarn

    def add_project(self, project):
        if not project.project_id or project.project_id in self.projects:
            project.project_id = self._next_id("p", self.projects)
        # 项目里带了还没入库的线，顺手一起入库
        for rec, obj in project._pending:
            obj = self.add_yarn(obj)
            rec["yarn_id"] = obj.yarn_id
        project._pending = []
        project.touch()          # 开项目也算“动过”
        # 一次就录满进度（补录已完工的项目）时，直接算完工，别留个 100% 还在织的怪东西
        if project.total and project.current >= project.total and project.status == "在织":
            project.current = project.total
            project.status = "完工"
        self.projects[project.project_id] = project
        self.save()
        return project

    # —— 查找（编号或名字都认） ——

    def yarn(self, ref):
        ref = str(ref).strip()
        if ref in self.yarns:
            return self.yarns[ref]
        for y in self.yarns.values():
            if ref and ref.lower() in y.short().lower():
                return y
        return None

    def project(self, ref):
        ref = str(ref).strip()
        if ref in self.projects:
            return self.projects[ref]
        for p in self.projects.values():
            if ref and ref.lower() == p.name.lower():
                return p
        for p in self.projects.values():
            if ref and ref.lower() in p.name.lower():
                return p
        return None

    def find_yarns(self, keyword=""):
        kw = str(keyword).strip().lower()
        if not kw:
            return sorted(self.yarns.values(), key=lambda y: y.yarn_id)
        out = []
        for y in self.yarns.values():
            hay = " ".join([y.yarn_id, y.brand, y.series, y.material,
                            y.color, y.color_code]).lower()
            if kw in hay:
                out.append(y)
        return sorted(out, key=lambda y: y.yarn_id)

    # —— 库存扣减 ——

    def consume(self, yarn, grams):
        """扣库存。允许扣成负数（估错用量很常见），只是会标个 ⚠️。"""
        y = yarn if isinstance(yarn, Yarn) else self.yarn(yarn)
        if y is None:
            raise KeyError("没有这条线：{}".format(yarn))
        y.used_g += grams
        self.save()
        return y

    def restore(self, yarn, grams):
        """撤销扣减，把线放回库存。"""
        y = yarn if isinstance(yarn, Yarn) else self.yarn(yarn)
        if y is None:
            raise KeyError("没有这条线：{}".format(yarn))
        y.used_g -= grams
        self.save()
        return y

    def use(self, project, yarn, grams):
        """登记「这个项目用了这条线多少克」，同时扣库存。"""
        p = project if isinstance(project, Project) else self.project(project)
        y = yarn if isinstance(yarn, Yarn) else self.yarn(yarn)
        if p is None:
            raise KeyError("没有这个项目：{}".format(project))
        if y is None:
            raise KeyError("没有这条线：{}".format(yarn))
        rec = p.link_yarn(y, grams)
        y.used_g += grams
        p.touch()
        self.save()
        return rec

    def set_usage(self, project, yarn, grams):
        """把「某项目用了某线多少克」改成 grams，库存跟着补差。

        V0.3 之前只能累加，记错了没法改 —— 收尾时核对用量就需要这个。
        """
        p = project if isinstance(project, Project) else self.project(project)
        y = yarn if isinstance(yarn, Yarn) else self.yarn(yarn)
        if p is None:
            raise KeyError("没有这个项目：{}".format(project))
        if y is None:
            raise KeyError("没有这条线：{}".format(yarn))

        rec = None
        for r in p.yarns:
            if r["yarn_id"] == y.yarn_id:
                rec = r
                break
        if rec is None:
            rec = p.link_yarn(y, 0)

        old = rec["used_g"]
        rec["used_g"] = grams
        y.used_g += grams - old
        p.touch()
        self.save()
        return rec

    def complete(self, project):
        """标成完工。不动进度数字 —— 少织的圈数不该被悄悄抹掉。"""
        p = project if isinstance(project, Project) else self.project(project)
        if p is None:
            raise KeyError("没有这个项目：{}".format(project))
        p.status = "完工"
        p.touch()
        self.save()
        return p

    def finish_skein(self, yarn, force=False):
        """「手上这团用完了」。

        真实情况：一团 50g 的线，织进去 46g，剩下 4g 是回不去的碎头。
        这一笔记成「零头」，然后把库存对齐到整团 —— 剩 4g 就归零，剩 54g 就变 50g。

        零头超过半团时默认拦下来：那通常不是「用完了」，而是把「还剩大半团」误触了，
        白白丢掉几十克线太亏。确实想丢就传 force=True（命令行加 --force）。
        """
        y = yarn if isinstance(yarn, Yarn) else self.yarn(yarn)
        if y is None:
            raise KeyError("没有这条线：{}".format(yarn))

        result = {"yarn": y, "loss": 0.0, "ok": False, "message": ""}
        if not y.weight_g:
            result["message"] = "⚠️ 这条线没记克重，没法按团算"
            return result
        if y.remain_g <= 0:
            result["message"] = "这条线已经用完了，没得再用 🐋"
            return result

        # 剩下的零头：不到一团的那部分
        loss = round(y.remain_g % y.weight_g, 6)
        if loss < 1e-6:
            result["message"] = "库存已经对齐整团了，没有零头要记（剩 {:g}g ≈ {:.1f} 团）".format(
                y.remain_g, y.remain_skeins)
            return result

        if loss > y.weight_g * 0.5 and not force:
            result["message"] = (
                "⚠️ 手上这团还剩 {:g}g，超过半团（一团 {:g}g），看着不像用完了，先没动。\n"
                "   如果你确实不要这 {:g}g 了，加 --force 再来一次。".format(
                    loss, y.weight_g, loss))
            return result

        y.used_g += loss
        y.waste_g += loss
        self.save()
        result.update({"loss": loss, "ok": True,
                       "message": "✅ 用完一团：{} 的零头 {:g}g 记成损耗".format(
                           y.short(), loss)})
        return result

    # —— 同色系汇总：同一个颜色还剩多少 ——

    def color_groups(self, keyword=""):
        """按「品牌 + 色号/颜色名」归组。

        同品牌同色号才合并；不同品牌即使颜色名一样也分开（有色差，混算会误导）。
        """
        kw = normalize_color(keyword)
        groups = {}
        order = []
        for y in self.find_yarns():
            key = y.color_key()
            if kw and kw not in normalize_color(
                    y.brand + y.series + y.material + y.color + y.color_code):
                continue
            if key not in groups:
                groups[key] = {"color": y.color_label(),
                               "brand": y.brand or "（无品牌）",
                               "yarns": []}
                order.append(key)
            groups[key]["yarns"].append(y)
        return [groups[k] for k in order]

    def _color_usage_hint(self, yarns):
        """这个色以前织过的项目最多用掉多少克 —— 用来判断够不够。"""
        ids = set(y.yarn_id for y in yarns)
        used = []
        for p in self.projects.values():
            total = sum(r["used_g"] for r in p.yarns if r["yarn_id"] in ids)
            if total > 0:
                used.append((p.name, total))
        if not used:
            return None
        name, grams = max(used, key=lambda item: item[1])
        return "以前用这个色织过 {} 个项目，最多一次用了 {:g}g（{}）".format(
            len(used), grams, name)

    @staticmethod
    def _color_title(group):
        return "{} · {}".format(group["brand"], group["color"])

    def color_report(self, keyword=""):
        groups = self.color_groups(keyword)
        if not groups:
            if keyword:
                return "没有匹配「{}」的颜色".format(keyword)
            return "库存里还没有线"

        # 查具体颜色时展开明细，不然「全部颜色」会刷屏
        if str(keyword).strip():
            return "\n\n".join(self._one_color(g, expand=True) for g in groups)

        rows = []
        for g in groups:
            left = sum(max(y.remain_g, 0) for y in g["yarns"])
            sk = sum(max(y.remain_skeins, 0) for y in g["yarns"])
            val = sum(max(y.remain_skeins, 0) * y.price for y in g["yarns"])
            rows.append((left, g, sk, val))
        rows.sort(key=lambda r: (-r[0], self._color_title(r[1])))

        titles = [self._color_title(r[1]) for r in rows]
        widest = max(_width(t) for t in titles)
        lines = ["🎨 颜色汇总 · {} 组（同品牌同色号才合并，按剩余克数排）".format(
            len(rows))]
        for (left, g, sk, val), title in zip(rows, titles):
            lines.append("   · {}  {} 条 · 剩 {:g}g（≈{:.1f} 团）· 值 {}".format(
                _pad(title, widest), len(g["yarns"]), left, sk, _money(val)))
        return "\n".join(lines)

    def _one_color(self, group, expand=False):
        yarns = group["yarns"]
        left = sum(max(y.remain_g, 0) for y in yarns)
        sk = sum(max(y.remain_skeins, 0) for y in yarns)
        val = sum(max(y.remain_skeins, 0) * y.price for y in yarns)
        lines = ["🎨 {} · {} 条线 / 剩 {:g}g（≈{:.1f} 团）/ 值 {}".format(
            self._color_title(group), len(yarns), left, sk, _money(val))]
        if expand:
            for y in yarns:
                lines.append("   " + y.show())
        hint = self._color_usage_hint(yarns)
        if hint:
            lines.append("   ↳ " + hint)
        return "\n".join(lines)

    # —— 进度 ——

    def advance(self, project, n=1):
        p = project if isinstance(project, Project) else self.project(project)
        if p is None:
            raise KeyError("没有这个项目：{}".format(project))
        p.current += n
        if p.total and p.current >= p.total:
            p.current = p.total
            if p.status == "在织":
                p.status = "完工"
        p.touch()
        self.save()
        return p

    # —— 接着织：在织的项目按晾了多久排队 ——

    def resume_report(self):
        """最该被想起来的排最前面：晾得越久越靠前。"""
        wip = [p for p in self.projects.values() if not p.done]
        if not wip:
            if self.projects:
                return "没有在织中的项目了，都完工了 🎉"
            return "还没有项目。用 `加项目` 开一个？"

        now = datetime.now()

        def sort_key(p):
            days = p.idle_days(now)
            # 有时间戳的排前面；同组内晾得越久越靠前；再按名字稳定排序
            return (days is None, -(days or 0), p.name)

        wip.sort(key=sort_key)

        blocks = ["🧶 在织中 {} 个 · 按晾的时间排（最该想起来的在最上面）".format(len(wip))]
        for p in wip:
            lines = ["", "🧶 {} · {}".format(p.name, _gap_text(p.idle_days(now)))]

            prog = "{}/{}{}".format(p.current, p.total, p.unit)
            if p.total:
                prog += "（{:.0f}%）".format(p.percent)
            lines.append("   针 {} ｜ 进度 {}".format(p.needle, prog))

            if p.link:
                lines.append("   图解：{}".format(p.link))

            if not p.yarns:
                lines.append("   用料：（未登记）")
            for rec in p.yarns:
                y = self.yarns.get(rec["yarn_id"])
                if y is None:
                    lines.append("   用料：（{} 已不在库存）".format(
                        rec["yarn_id"] or "未入库的线"))
                    continue
                if y.remain_g < 0:
                    stock = "⚠️ 这条线已超用 {:g}g".format(-y.remain_g)
                else:
                    stock = "这条线还剩 {:g}g".format(y.remain_g)
                lines.append("   用料：{} ｜ 本项目 {:g}g ｜ {}".format(
                    y.short(), rec["used_g"], stock))

            blocks.append("\n".join(lines))
        return "\n".join(blocks)

    # —— 够不够：按已用和进度外推，这条线撑不撑得到完工 ——

    def enough_report(self, project=None):
        """project 为空时，把所有在织的项目都算一遍。"""
        if project is None or project == "":
            wip = [p for p in self.projects.values() if not p.done]
            if not wip:
                return "没有在织中的项目，没什么可算的。"
            return "\n\n".join(self._enough_one(p) for p in wip)

        p = project if isinstance(project, Project) else self.project(project)
        if p is None:
            return "没有这个项目：{}".format(project)
        return self._enough_one(p)

    def _enough_one(self, p):
        head = "🧶 {}".format(p.name)
        if p.total:
            head += " · 进度 {}/{}（{:.0f}%）".format(p.current, p.total, p.percent)
        else:
            head += " · 进度 {}（没设总数）".format(p.current)

        if not p.yarns:
            return head + "\n   还没登记用料，算不了。"

        if p.done:
            used = sum(r["used_g"] for r in p.yarns)
            return head + "\n   已经完工了，实际用料 {:g}g。".format(used)

        frac = (p.current / p.total) if p.total else 0.0

        # 按「品牌 + 系列」归并成线种 —— 同一种线的不同批次是能互相替代的，
        # 按单条库存去算会低估「我能凑出多少」。
        def kind_of(y):
            return (_squash(y.brand).lower(), _squash(y.series).lower())

        # 柜子里每个线种总共有多少可用（不只算登记在这个项目上的）
        stock = {}
        for z in self.yarns.values():
            k = kind_of(z)
            stock[k] = stock.get(k, 0.0) + max(z.remain_g, 0)

        groups = {}
        order = []
        for rec in p.yarns:
            y = self.yarns.get(rec["yarn_id"])
            if y is None:
                continue
            k = kind_of(y)
            if k not in groups:
                groups[k] = {"label": "{}·{}".format(y.brand, y.series),
                             "used": 0.0, "per": y.weight_g or 0}
                order.append(k)
            groups[k]["used"] += rec["used_g"]
            if not groups[k]["per"] and y.weight_g:
                groups[k]["per"] = y.weight_g

        lines = [head]
        missing = sum(1 for r in p.yarns if r["yarn_id"] not in self.yarns)
        if missing:
            lines.append("   （有 {} 条线已不在库存里，跳过）".format(missing))
        if not order:
            lines.append("   这个项目的用料都找不到对应库存了。")
            return "\n".join(lines)

        # 模式一：你直接说了整件要吃多少克（铺子里写着「约 500g」那种）
        if p.need_g > 0:
            total_used = sum(g["used"] for g in groups.values())
            still = max(p.need_g - total_used, 0.0)
            avail = sum(stock.get(k, 0.0) for k in order)

            lines.append("   预计用料 {:g}g（已用 {:g}g，还差 {:g}g）".format(
                p.need_g, total_used, still))
            lines.append("   这个项目用到的线，柜子里共还剩 {:g}g —— {}".format(
                avail, "、".join(groups[k]["label"] for k in order)))

            surplus = avail - still
            if surplus >= -1e-9:
                if surplus < 1e-9:
                    lines.append("   ⚡ 刚好够，一点余量都没有")
                elif still > 0 and surplus < still * 0.1:
                    lines.append("   ⚡ 只余 {:g}g，余量很薄".format(surplus))
                else:
                    lines.append("   ✅ 够，余 {:g}g".format(surplus))
            else:
                short = -surplus
                # 按库存最多的那种线换算成团数 —— 补货也是补它
                top = max(order, key=lambda k: stock.get(k, 0.0))
                per = groups[top]["per"] or 0
                if per > 0:
                    n = int(math.ceil(short / per - 1e-9))
                    lines.append(
                        "   ⚠️ 还差 {:g}g ≈ {} 团 —— 该补 {} 团「{}」（{:g}g/团）".format(
                            short, n, n, groups[top]["label"], per))
                else:
                    lines.append("   ⚠️ 还差 {:g}g 才够".format(short))
            if len(order) > 1:
                lines.append("   （这个项目用了 {} 种线，这里按合计糙算）".format(len(order)))
            return "\n".join(lines)

        projected = 0
        for k in order:
            g = groups[k]
            used = g["used"]
            block = ["   {}".format(g["label"])]

            if used <= 0:
                block.append("      还没记用量，推不了 —— 补一笔："
                             "用线 {} 克数".format(p.project_id))
            elif frac <= 0:
                block.append("      已用 {:g}g，但进度还是 0，没法按比例推".format(used))
            else:
                projected += 1
                total_need = used / frac
                still = total_need - used
                avail = stock.get(k, 0.0)
                surplus = avail - still

                block.append(
                    "      整件约需 {:g}g，还差 {:g}g；柜子里这个线共还剩 {:g}g".format(
                        total_need, still, avail))

                if surplus >= -1e-9:
                    if surplus < 1e-9:
                        block.append("      ⚡ 刚好够，一点余量都没有")
                    elif still > 0 and surplus < still * 0.1:
                        block.append("      ⚡ 只余 {:g}g，余量很薄".format(surplus))
                    else:
                        block.append("      ✅ 够，余 {:g}g".format(surplus))
                else:
                    short = -surplus
                    # 差的这点占整件不到 5%、且不超过 10g，就当「基本够」——
                    # 长短、松紧留一点余地是常态，不值得被当成缺料警告
                    if short <= max(10.0, total_need * 0.05):
                        block.append(
                            "      ⚡ 只差 {:g}g（{:.1f}%），长短灵活的话可以不管".format(
                                short, short / total_need * 100))
                    else:
                        per = g["per"]
                        if per > 0:
                            n = int(math.ceil(short / per - 1e-9))
                            block.append(
                                "      ⚠️ 还差 {:g}g ≈ {} 团 —— 该补 {} 团「{}」（{:g}g/团）".format(
                                    short, n, n, g["label"], per))
                        else:
                            block.append(
                                "      ⚠️ 还差 {:g}g 才够（这条线没记克重，算不出补几团）".format(short))
            lines.append("\n".join(block))

        if projected:
            lines.append("")
            lines.append("   （按「已用 ÷ 进度」外推，只有一组数据，误差可能不小 —— "
                         "织到一半再记一次用量能收紧）")
        return "\n".join(lines)

    # —— 反向查询：这条线，我用过几号针 ——

    def projects_using(self, yarn):
        y = yarn if isinstance(yarn, Yarn) else self.yarn(yarn)
        if y is None:
            return []
        return [p for p in self.projects.values()
                if any(r["yarn_id"] == y.yarn_id for r in p.yarns)]

    def needles_for(self, yarn):
        """返回 [{"needle": 原始写法, "projects": [项目名]}]，按归一后的针号归组。"""
        groups = {}
        order = []
        for p in self.projects_using(yarn):
            key = normalize_needle(p.needle)
            if key not in groups:
                groups[key] = {"needle": p.needle, "projects": []}
                order.append(key)
            groups[key]["projects"].append(p.name)
        return [groups[k] for k in order]

    def yarn_report(self, ref):
        y = self.yarn(ref)
        if y is None:
            return "没有这条线：{}".format(ref)
        lines = [y.show(), ""]
        groups = self.needles_for(y)
        if not groups:
            lines.append("   还没在项目里用过，可以开工了 🐋")
        else:
            lines.append("   这条线你用过这些针号：")
            for g in groups:
                lines.append("     {}  →  {}".format(
                    g["needle"], "、".join(g["projects"])))
            lines.append("")
            lines.append("   （共 {} 个项目）".format(len(self.projects_using(y))))
        return "\n".join(lines)

    def project_report(self, ref):
        p = self.project(ref)
        if p is None:
            return "没有这个项目：{}".format(ref)
        return p.show(self)

    # —— 一览 ——

    def stats_text(self):
        total_g = sum(y.total_g for y in self.yarns.values())
        left_g = sum(max(y.remain_g, 0) for y in self.yarns.values())
        value = sum(y.value for y in self.yarns.values())
        wip = [p for p in self.projects.values() if not p.done]
        waste = sum(y.waste_g for y in self.yarns.values())
        colors = len(self.color_groups())
        no_price = sum(1 for y in self.yarns.values() if not y.price)

        value_txt = _money(value)
        if no_price:
            value_txt += "（{} 条线没填价格，没算进来）".format(no_price)

        text = ("📦 藏线 {} 条 / {:g}g（剩 {:g}g）/ 价值 {}\n"
                "🧶 项目 {} 个，在织 {} 个").format(
                    len(self.yarns), total_g, left_g, value_txt,
                    len(self.projects), len(wip))
        if colors:
            text += "\n🎨 {} 组颜色/色号（`同色` 看每种还剩多少）".format(colors)
        if waste:
            text += "\n🍂 已记零头 {:g}g".format(waste)
        return text

    def list_all(self, keyword=""):
        kw = str(keyword).strip()
        yarns = self.find_yarns(kw)
        projects = sorted(self.projects.values(), key=lambda p: p.project_id)
        if kw:
            projects = [p for p in projects
                        if kw.lower() in (p.name + p.needle).lower()]

        lines = ["—— 线 · {} 条{} ——".format(
            len(yarns), "" if not kw or len(yarns) == len(self.yarns)
            else "（从 {} 条里筛的）".format(len(self.yarns)))]
        lines += ["  " + y.show() for y in yarns] or ["  （空）"]
        lines += ["", "—— 项目 · {} 个{} ——".format(
            len(projects), "" if not kw or len(projects) == len(self.projects)
            else "（从 {} 个里筛的）".format(len(self.projects)))]
        if projects:
            for p in projects:
                lines.append("  " + p.show(self).replace("\n", "\n  "))
        else:
            lines.append("  （空）")
        lines += ["", self.stats_text()]
        return "\n".join(lines)


# ———————————————————————— 命令行 ————————————————————————

def _parse_yarn_spec(spec):
    """'w01:60' -> ('w01', 60.0)；只写 'w01' 就当用量未知。"""
    if ":" in spec or "：" in spec:
        rid, _, grams = spec.replace("：", ":").partition(":")
        return rid.strip(), float(grams)
    return spec.strip(), 0.0


# —— 交互提问 ——
#
# 都做了 EOF 兜底：如果 stdin 不是终端（比如被管道接走、或者在批处理里跑），
# input() 会抛 EOFError，这时直接采用默认值，绝不让程序卡住或崩掉。

_YES_WORDS = ("y", "yes", "是", "好", "记", "要", "嗯", "对", "1")


def _stdin_is_tty():
    try:
        return bool(sys.stdin and sys.stdin.isatty())
    except (AttributeError, ValueError):
        return False


def _ask(prompt, default=""):
    """问一句。输入不会被回显时（管道/重定向）自己补个换行，免得排版挤成一坨。"""
    interactive = _stdin_is_tty()
    try:
        raw = input(prompt)
    except EOFError:
        if not interactive:
            print()
        return default
    if not interactive:
        print()
    raw = raw.strip()
    return raw or default


def _ask_number(prompt, default):
    """收个数字。顺手容忍「58g」「58 克」这种写法。"""
    raw = _ask(prompt, "")
    if not raw:
        return default
    m = re.search(r"\d+(?:\.\d+)?", raw)
    return float(m.group()) if m else default


def _ask_yes(prompt, default=True):
    raw = _ask(prompt, "")
    if not raw:
        return default
    return raw.lower() in _YES_WORDS


def _finish_flow(store, project, usage_specs, yes):
    """完工收尾：核对实际用量 → 处理零头 → 剩线归位 → 汇报。"""
    overrides = {}
    for spec in usage_specs:
        rid, grams = _parse_yarn_spec(spec)
        overrides[rid] = grams

    print("🧶 收尾「{}」  进度 {}/{} {}".format(
        project.name, project.current, project.total, project.unit))

    pairs = []
    for rec in project.yarns:
        y = store.yarns.get(rec["yarn_id"])
        if y is None:
            print("   （跳过一条已经不在库存里的线：{}）".format(
                rec["yarn_id"] or "未入库"))
            continue
        pairs.append((rec, y))

    if not pairs:
        store.complete(project)
        print("   这个项目没登记用料，直接标成完工了。")
        return 0

    print()
    print("① 核对实际用量 —— 回车就沿用已记的数字")
    for rec, y in pairs:
        old = rec["used_g"]
        if y.yarn_id in overrides:
            actual = overrides[y.yarn_id]
        elif yes:
            actual = old
        else:
            actual = _ask_number(
                "   {} {} · 已记 {:g}g，实际用了多少？ [{:g}] ".format(
                    y.yarn_id, y.short(), old, old), old)
        if abs(actual - old) > 1e-9:
            store.set_usage(project, y, actual)
            print("      {} → {:g}g 改成 {:g}g，库存跟着补差".format(
                y.yarn_id, old, actual))
        else:
            print("      {} → {:g}g ✓".format(y.yarn_id, actual))

    print()
    print("② 剩线怎么处理 —— 默认全部放回库存")
    for rec, y in pairs:
        if not y.weight_g:
            if y.remain_g > 0:
                print("      {} 剩 {:g}g → 放回库存（没记克重，不按团算）".format(
                    y.yarn_id, y.remain_g))
            continue
        if y.remain_g <= 0:
            if y.remain_g < 0:
                print("      {} 已经用超 {:g}g 了，库存记成负数也不影响用 🐋".format(
                    y.yarn_id, -y.remain_g))
            else:
                print("      {} 正好用完，库存 0g".format(y.yarn_id))
            continue

        whole = int(y.remain_g // y.weight_g)
        loss = round(y.remain_g % y.weight_g, 6)

        if loss < 1e-6 or loss > y.weight_g * 0.5:
            # 正好整团、或者还剩大半团：都还能用，直接放回库存，不问
            print("      {} 剩 {:g}g → 放回库存".format(y.yarn_id, y.remain_g))
            continue

        # 零头不到半团：可能是没用的碎头，也可能留着有用 ——
        # 问一句，但默认「留着」。丢掉还能用的线是不可逆的，不能做成默认。
        if whole:
            print("      {} 剩 {:g}g = {} 整团 + {:g}g 零头".format(
                y.yarn_id, y.remain_g, whole, loss))
        else:
            print("      {} 剩 {:g}g 零头".format(y.yarn_id, loss))

        if yes or not _ask_yes(
                "         这 {:g}g 不要了、记成零头吗？ [y/N] ".format(loss),
                default=False):
            print("         → 留着，放回库存")
            continue

        store.finish_skein(y, force=True)
        print("         → 已记成零头，这条线剩 {:g}g".format(y.remain_g))

    store.complete(project)

    total_used = sum(rec["used_g"] for rec, y in pairs)
    cost = sum((rec["used_g"] / y.weight_g) * y.price
               for rec, y in pairs if y.weight_g)

    print()
    print("③ 收尾完成")
    print("   ✅ {} 已标成完工，共用料 {:g}g，约值 {}".format(
        project.name, total_used, _money(cost)))
    if project.total and project.current < project.total:
        print("   注意：进度停在 {}/{}，状态照样标了完工。".format(
            project.current, project.total))
    print()
    for rec, y in pairs:
        print("   " + y.show())
    return 0


def build_parser():
    import argparse
    p = argparse.ArgumentParser(
        prog="crochet.py", description="钩织小管家 V0.12 —— 管毛线库存，也管项目进度")
    p.add_argument("--data", help="存档路径（默认脚本旁边的 crochet_data.json）")
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("ls", aliases=["列"], help="列出一览")
    s.add_argument("keyword", nargs="?", default="", help="只显示含这个关键字的")

    s = sub.add_parser("add-yarn", aliases=["加线"], help="入库一卷线")
    s.add_argument("brand", help="品牌")
    s.add_argument("series", help="系列")
    s.add_argument("material", help="材质")
    s.add_argument("weight", type=float, help="单团克重 g")
    s.add_argument("price", type=float, nargs="?", default=0,
                   help="单团价格（不记得可以不填，不影响库存）")
    s.add_argument("--length", type=float, default=0,
                   help="单团长度 m（不知道就别填，不影响库存）")
    s.add_argument("--color", default="", help="颜色")
    s.add_argument("--code", default="", help="色号")
    s.add_argument("--skeins", type=int, default=1, help="买了几团（默认 1）")

    s = sub.add_parser("add-project", aliases=["加项目"], help="开一个新项目")
    s.add_argument("name", help="项目名")
    s.add_argument("needle", help="针号，如 2.5mm")
    s.add_argument("--link", default="", help="教程/图解链接")
    s.add_argument("--total", type=int, default=0, help="总圈数/行数")
    s.add_argument("--current", type=int, default=0,
                   help="已经织到哪了（补录半成品时用，不用再跑一次 推进）")
    s.add_argument("--unit", default="圈", help="进度单位（默认 圈）")
    s.add_argument("--yarn", action="append", default=[], metavar="w01:60",
                   help="用料，可重复：--yarn w01:60 --yarn w02:20")
    s.add_argument("--last", default="",
                   help="最后动过是哪天（YYYY-MM-DD）；补录旧项目时很有用")
    s.add_argument("--need", type=float, default=0, metavar="克数",
                   help="整件预计要吃多少克（铺子里写了「约 500g」就填这里）")

    s = sub.add_parser("use", aliases=["用线"], help="登记用料并扣库存")
    s.add_argument("project", help="项目编号或名字")
    s.add_argument("yarn", help="线编号或关键字")
    s.add_argument("grams", type=float, help="用了多少克")

    s = sub.add_parser("consume", aliases=["用掉"],
                       help="扣库存但不建项目：零碎小东西（玩偶、杯垫）用这条")
    s.add_argument("yarn", help="线编号或关键字")
    s.add_argument("grams", type=float, help="用了多少克")

    s = sub.add_parser("restore", aliases=["退回"],
                       help="记错了把线加回库存")
    s.add_argument("yarn", help="线编号或关键字")
    s.add_argument("grams", type=float, help="退回多少克")

    s = sub.add_parser("finish", aliases=["收尾"],
                       help="项目织完了：核对实际用量、处理零头、把剩线放回库存")
    s.add_argument("project", help="项目编号或名字")
    s.add_argument("--usage", action="append", default=[], metavar="w01:58",
                   help="直接指定实际用量，不问（可重复）；没写的才提问")
    s.add_argument("--yes", "-y", action="store_true",
                   help="全程用默认值：用量照旧、剩线全部放回库存，什么都不问")

    s = sub.add_parser("finish-skein", aliases=["用完一团"],
                       help="手上这团用完了：零头记损耗，库存对齐整团")
    s.add_argument("yarn", help="线编号或关键字")
    s.add_argument("--force", action="store_true",
                   help="零头超过半团时也照丢（默认会拦一下）")

    s = sub.add_parser("colors", aliases=["同色"],
                       help="按「品牌 + 色号」看还剩多少（不同牌子有色差，不合并）")
    s.add_argument("keyword", nargs="?", default="",
                   help="只看品牌/颜色/色号里带这个字的（不写就全列）")

    # 改线：只改你写了的字段。SUPPRESS 用来区分「没写」和「写成了空」
    s = sub.add_parser("edit-yarn", aliases=["改线"],
                       help="改一条线的信息（价格、颜色、色号、团数…）")
    s.add_argument("yarn", help="线编号或关键字")
    for opt in ("brand", "series", "material", "color", "code"):
        s.add_argument("--" + opt, default=argparse.SUPPRESS)
    for opt, typ in (("price", float), ("skeins", int),
                     ("weight", float), ("length", float)):
        s.add_argument("--" + opt, type=typ, default=argparse.SUPPRESS)

    s = sub.add_parser("edit-project", aliases=["改项目"],
                       help="改项目信息（名字、针号、图解、进度、最后动过的日期）")
    s.add_argument("project", help="项目编号或名字")
    for opt in ("name", "needle", "link", "unit", "last"):
        s.add_argument("--" + opt, default=argparse.SUPPRESS)
    for opt in ("total", "current", "need"):
        s.add_argument("--" + opt, type=int, default=argparse.SUPPRESS)

    s = sub.add_parser("advance", aliases=["推进"], help="推进进度")
    s.add_argument("project", help="项目编号或名字")
    s.add_argument("n", type=int, nargs="?", default=1, help="推进多少（默认 1）")

    s = sub.add_parser("report", aliases=["反查"], help="反查一条线用过哪些针号")
    s.add_argument("yarn", help="线编号或关键字")

    s = sub.add_parser("show", aliases=["看"], help="看某个项目")
    s.add_argument("project", help="项目编号或名字")

    sub.add_parser("resume", aliases=["接着织"],
                   help="在织的项目按晾了多久排队，一眼恢复针号/图解/剩线")

    s = sub.add_parser("enough", aliases=["够不够"],
                       help="按已用和进度外推：这条线撑不撑得到完工")
    s.add_argument("project", nargs="?", default="",
                   help="项目编号或名字；不写就把在织的都算一遍")

    # --data 也挂到每个子命令上，这样写在命令前后都行。
    # default=SUPPRESS 是关键：子命令没写 --data 时不去覆盖前面那个值。
    seen = set()
    for sp in sub.choices.values():
        if id(sp) in seen:
            continue
        seen.add(id(sp))
        sp.add_argument("--data", default=argparse.SUPPRESS,
                        help="存档路径（也可以写在命令前面）")

    return p


def main(argv=None):
    _enable_utf8()
    parser = build_parser()
    args = parser.parse_args(argv)
    store = Store(args.data)
    cmd = args.cmd

    def fail(msg):
        print("⚠️ " + msg)
        return 1

    if cmd in ("ls", "列"):
        print(store.list_all(args.keyword))

    elif cmd in ("add-yarn", "加线"):
        y = store.add_yarn(Yarn(args.brand, args.series, args.material,
                                args.weight, args.length, args.price,
                                args.color, args.code, args.skeins))
        print("已入库 → " + y.show())
    elif cmd in ("add-project", "加项目"):
        specs = [_parse_yarn_spec(s) for s in args.yarn]
        p = store.add_project(Project(args.name, args.needle, link=args.link,
                                      total=args.total, unit=args.unit,
                                      current=args.current,
                                      need_g=getattr(args, "need", 0)))
        # 项目先建好拿到编号，再逐个登记用料（这样才会扣库存）
        for rid, grams in specs:
            y = store.yarn(rid)
            if y is None:
                print("⚠️ 没找到这条线，跳过：{}".format(rid))
                continue
            if grams:
                store.use(p, y, grams)
            else:
                p.link_yarn(y)
        # 补录旧项目时把「最后动过」调回去 —— 必须放在 use() 之后，
        # 因为 use() 会 touch() 成当前时间。
        if args.last:
            last = _parse_day(args.last)
            if last:
                p.updated = last
            else:
                print("⚠️ 认不出这个日期：{}（写成 2026-09-24 这样）".format(args.last))
        store.save()
        print("已开项目 →")
        print(p.show(store))

    elif cmd in ("use", "用线"):
        p = store.project(args.project)
        y = store.yarn(args.yarn)
        if p is None:
            return fail("没有这个项目：{}".format(args.project))
        if y is None:
            return fail("没有这条线：{}".format(args.yarn))
        store.use(p, y, args.grams)
        print("已记 {} 用了 {}g".format(p.name, args.grams))
        print("  " + y.show())

    elif cmd in ("consume", "用掉"):
        y = store.yarn(args.yarn)
        if y is None:
            return fail("没有这条线：{}".format(args.yarn))
        if args.grams <= 0:
            return fail("克数得是正的；要是记多了想加回去，用 `退回`")
        store.consume(y, args.grams)
        print("已扣掉 {}g（不建项目，只记账）".format(args.grams))
        print("  " + y.show())

    elif cmd in ("restore", "退回"):
        y = store.yarn(args.yarn)
        if y is None:
            return fail("没有这条线：{}".format(args.yarn))
        if args.grams <= 0:
            return fail("克数得是正的")
        store.restore(y, args.grams)
        print("已退回 {}g 到库存".format(args.grams))
        print("  " + y.show())

    elif cmd in ("finish", "收尾"):
        p = store.project(args.project)
        if p is None:
            return fail("没有这个项目：{}".format(args.project))
        return _finish_flow(store, p, args.usage, args.yes)

    elif cmd in ("finish-skein", "用完一团"):
        y = store.yarn(args.yarn)
        if y is None:
            return fail("没有这条线：{}".format(args.yarn))
        result = store.finish_skein(y, force=args.force)
        print(result["message"])
        if result["ok"]:
            print("  " + y.show())

    elif cmd in ("colors", "同色"):
        print(store.color_report(args.keyword))

    elif cmd in ("edit-yarn", "改线"):
        y = store.yarn(args.yarn)
        if y is None:
            return fail("没有这条线：{}".format(args.yarn))
        # 参数名 -> Yarn 上的属性名
        mapping = (("brand", "brand"), ("series", "series"),
                   ("material", "material"), ("color", "color"),
                   ("code", "color_code"), ("price", "price"),
                   ("skeins", "skeins"), ("weight", "weight_g"),
                   ("length", "length_m"))
        changed = []
        for key, attr in mapping:
            if hasattr(args, key):          # SUPPRESS：没写就没有这个属性
                setattr(y, attr, getattr(args, key))
                changed.append(key)
        if not changed:
            return fail("没说改什么。比如：改线 {} --price 19.8".format(y.yarn_id))
        store.save()
        print("已更新 {}：{}".format(y.yarn_id, "、".join(changed)))
        print("  " + y.show())

    elif cmd in ("edit-project", "改项目"):
        p = store.project(args.project)
        if p is None:
            return fail("没有这个项目：{}".format(args.project))
        mapping = (("name", "name"), ("needle", "needle"),
                   ("link", "link"), ("unit", "unit"),
                   ("total", "total"), ("current", "current"),
                   ("need", "need_g"))
        changed = []
        for key, attr in mapping:
            if hasattr(args, key):
                setattr(p, attr, getattr(args, key))
                changed.append(key)

        # 进度可能因此满格
        if p.total and p.current >= p.total and p.status == "在织":
            p.current = p.total
            p.status = "完工"

        # --last 最后处理：默认算「刚动过」，写明了就按写的来
        if hasattr(args, "last"):
            last = _parse_day(args.last)
            if last:
                p.updated = last
                changed.append("last")
            else:
                print("⚠️ 认不出这个日期：{}（写成 2026-09-24 这样）".format(args.last))
        else:
            p.touch()

        if not changed:
            return fail("没说改什么。比如：改项目 {} --current 20".format(p.project_id))
        store.save()
        print("已更新 {}：{}".format(p.project_id, "、".join(changed)))
        print(p.show(store))

    elif cmd in ("advance", "推进"):
        p = store.project(args.project)
        if p is None:
            return fail("没有这个项目：{}".format(args.project))
        store.advance(p, args.n)
        print(p.show(store))
        if p.done:
            print("🎉 完工！接着跑 `py crochet.py 收尾 {}`，趁线还在手边，"
                  "把实际用量和剩线一次核对掉。".format(p.project_id))

    elif cmd in ("report", "反查"):
        print(store.yarn_report(args.yarn))

    elif cmd in ("show", "看"):
        print(store.project_report(args.project))

    elif cmd in ("resume", "接着织"):
        print(store.resume_report())

    elif cmd in ("enough", "够不够"):
        print(store.enough_report(args.project))

    else:
        parser.print_help()
        print()
        print(store.stats_text())
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
