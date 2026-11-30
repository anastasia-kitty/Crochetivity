# crochet.py —— 钩织小管家 V1.7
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
# V0.12 → V1.0（记账单位从「克」改成「团」）
#   16. 单位换掉      —— 之前要求记「用了 67 克」，可人手里没有秤，67 是猜的；
#                        整个系统（剩余量、够不够、零头）都建在这个猜数上。
#                        换成「用掉三成」「这团用完了」之后，数字终于是
#                        你能直接答出来的了。
#   17. 零头概念删掉  —— 剩 0.7 团本身就是零头，不需要单独的字段和命令
#   18. 用完一团 删掉  —— 就是 用掉 线 1，少一条命令
#   19. 加线 变短      —— 只有品牌、系列必填；克重/价格/材质/长度/色号全可选
#   20. 够不够 用团    —— 需求、缺口、补几团，一律是团，不再绕克数
#
# V1.0 → V1.1：
#   21. 1/4 团阈值    —— 剩不到 1/4 团的自动归「线头」，不进库存合计。
#                        这种量平时做个小装饰就用掉了，为它单独记一笔是添乱。
#                        但线头一直记着，攒够 4 块会提醒「够开个小披肩」。
#                        这条规则的价值在于：你不用再判断「这一小撮要不要记」。
#
# V1.1 → V1.2（修一个真实使用才撞出来的错）：
#   22. 线种加颜色    —— 「够不够」原先把「品牌 + 系列」当一种线，
#                        于是同一款雪花纱的松果绿和抹茶绿被合并成一种，
#                        说「你总共还有 3 团」。可织格子时这两个色根本换不了，
#                        这个合并是错的。现在改成「品牌 + 系列 + 颜色」。
#                        隔了 25 天再用起来，才碰见这个场景。
#
# V1.2 → V1.3：
#   23. 搁置 / 复工    —— 织不动了的项目，原来只有「完工」和「一直在织」两个
#                        烂选择：标完工是说谎（没做完），留着又天天在
#                        「接着织」里提醒你。现在可以放着，不催也不说谎。
#                        搁置的项目不进「接着织」，但 `列` 里还看得到，
#                        `复工` 能捡回来，进度和用料一点不丢。
#
# V1.3 → V1.4：
#   24. 分段          —— 一件背心是「底边 → 主体 → 领口袖口」一段段织的，
#                        每段织法不同、用线不同。原来只有一个项目级百分比，
#                        断续织的人下次回来还是不知道该起几针。
#                        现在每段有自己的：织法（圈织数圈 / 片织数行）、
#                        用料、以及「第几圈第几针」的停点，还能打勾。
#                        `接着织` 直接把当前那段和停点摆出来。
#                        围巾这类一路重复的，不分段、照旧用 推进 记大概进度。
#
# V1.4 → V1.5：
#   25. 窗口版        —— crochet_gui.py 套了一层 Tkinter 界面，双击
#                        「奇织妙想.bat」就开，不用敲命令。逻辑全在这里，
#                        界面那层只管画，两边共用一个 crochet_data.json。
#   26. 全库搜索      —— Store.search()：项目名/针号/品牌/颜色/材质/分段名
#                        一起搜，可按时间正序倒序。界面上的放大镜就是它。
#                        踩过的坑：Tk 8.6 只认 BMP，🧶 🐋 这类四字节字符
#                        塞进控件会抛 TclError，所以界面层统一过滤了一遍。
#
# V1.5 → V1.6：
#   27. 导入计数      —— 窗口版加「导入计数」：读同目录下钩针计数器留下的
#                        quanshu.txt，把圈数记进项目某一段，并顺手让你核一下
#                        库存还剩几团。只读那个文件，不写它。
#                        为什么核「还剩多少」而不是「用了多少」：剩下多少
#                        看一眼就知道，而且一次就能把之前记歪的账拉回来。
#   28. Store.meta    —— 存一点杂项，比如「上次从计数器导入了多少」，
#                        用来拦住重复导入（忘了按 r 归零时）。
#
# V1.6 → V1.7：
#   29. 主题色        —— 标题旁边四个小色块：米黄 / 浅蓝 / 浅粉 / 浅绿。
#                        一套主题就是六个颜色，换主题=换这六个数。
#                        选择存进 meta，下次打开还是它。
#                        顺手修了页签的视觉歧义：clam 主题里选中和未选中
#                        太像，改成选中的字加粗、页签更高。
#
# 真正的旧版本（V0.1 的 38 行）在 crochet_v0.1.py 里，那才是起点。
# 上面这些流水账留着，是因为每次为什么改，比改了什么更值得记。
#
# 用法一（命令行）：
#   py crochet.py 加线 若羽 段染混纺羊毛 --color 段染 --skeins 1 --weight 200
#   py crochet.py 用掉 段染 0.3
#   py crochet.py 加项目 绿野仙踪围巾 4.0mm --total 3 --current 1 --yarn w01:0.3
#   py crochet.py 推进 绿野仙踪围巾 1
#   py crochet.py 接着织
#   py crochet.py 够不够
#   py crochet.py 反查 段染
#   py crochet.py 列
#
# 用法二（当库用）：
#   from crochet import Store, Yarn, Project
#   store = Store()                        # 自动读取 crochet_data.json
#   y = store.add_yarn(Yarn("若羽", "段染混纺羊毛", color="段染", weight_g=200))
#   p = store.add_project(Project("围巾", "4.0mm", total=3))
#   store.use(p, y, 0.3)                   # 用掉三成
#   print(store.enough_report(p))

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


# 少于这个团数的，就当「线头」—— 平时做小装饰用掉的那种，
# 不值得进库存管理。攒够几块能开个小的，那时候它自己会重新被看见。
SCRAP_SKEINS = 0.25


def _skeins_to_g(yarn, skeins):
    """团数换算成克。没记克重就没法换 —— 明说，不要静默算成 0。"""
    if not yarn.weight_g:
        raise ValueError(
            "这条线没记一团多少克，没法按团记账 —— 先补上："
            "改线 {} --weight 50".format(yarn.yarn_id or "线"))
    return skeins * yarn.weight_g


def _g_to_skeins(yarn, grams):
    if not yarn.weight_g:
        return 0.0
    return grams / yarn.weight_g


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
    """一卷（一批）毛线。

    记账单位是「团」—— 你张口就能答的是「用了三成」「这团用完了」，
    而不是「用了 67 克」。克重只用来做换算和显示，没填也不影响记团数。
    """

    def __init__(self, brand, series, material="", weight_g=0, length_m=0,
                 price=0, color="", color_code="", skeins=1, used_g=0,
                 yarn_id=""):
        self.brand = _squash(brand)            # 品牌
        self.series = _squash(series)          # 系列
        self.material = _squash(material)      # 材质
        self.weight_g = weight_g      # 单团克重（可选，不填也能记团数）
        self.length_m = length_m      # 单团长度（可选）
        self.price = price            # 单团价格（可选）
        self.color = _squash(color)            # 颜色
        self.color_code = _squash(color_code)  # 色号
        self.skeins = skeins          # 买了几团
        self.used_g = used_g          # 累计用掉多少克（内部折算，界面按团显示）
        self.yarn_id = yarn_id        # 库存编号 w01、w02……

    # —— 库存：对外一律是「团」 ——

    @property
    def used(self):
        """已经用掉几团（可能带小数，如 0.3）"""
        if not self.weight_g:
            return 0.0
        return self.used_g / self.weight_g

    @property
    def remain(self):
        """还剩几团（负数表示用超了）"""
        return self.skeins - self.used

    @property
    def remain_g(self):
        """还剩多少克 —— 只在记了克重时才有意义"""
        if not self.weight_g:
            return 0.0
        return self.remain * self.weight_g

    @property
    def is_scrap(self):
        """不到 1/4 团：当线头看，不进库存合计。"""
        return 0 < self.remain < SCRAP_SKEINS

    @property
    def in_stock(self):
        """还能当「库存」算的（够 1/4 团以上）。"""
        return self.remain >= SCRAP_SKEINS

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

    def skein_text(self, n=None):
        """「0.7 团」这种说法，顺带补上克数（如果知道克重）。"""
        n = self.remain if n is None else n
        txt = "{:g} 团".format(round(n, 2))
        if self.weight_g:
            txt += "（≈{:g}g）".format(round(n * self.weight_g, 1))
        return txt

    def _stock_text(self):
        if self.remain < 0:
            return "⚠️ 超用 {:g} 团（已经用完啦）".format(round(-self.remain, 2))
        return "剩 " + self.skein_text()

    def show(self):
        if self.color and self.color_code:
            colortxt = "{}({})".format(self.color, self.color_code)
        elif self.color_code:
            # 只记得色号、叫不出颜色名，也别显示成 "(88)" 这种怪样子
            colortxt = "{}号".format(self.color_code)
        else:
            colortxt = self.color
        bits = [colortxt]
        if self.weight_g:
            size = "{:g}g".format(self.weight_g)
            if self.length_m:
                size += "/{:g}m".format(self.length_m)
            bits.append(size)
        if self.price:
            bits.append(_money(self.price))
        head = "{}{}·{}".format(
            (self.yarn_id + " ") if self.yarn_id else "",
            self.brand, self.series)
        if self.material:
            head += " | " + self.material
        head += " | " + " | ".join(b for b in bits if b)
        return "{} | {}".format(head, self._stock_text())

    # —— 存盘 ——

    def to_dict(self):
        return {
            "yarn_id": self.yarn_id, "brand": self.brand, "series": self.series,
            "material": self.material, "weight_g": self.weight_g,
            "length_m": self.length_m, "price": self.price, "color": self.color,
            "color_code": self.color_code, "skeins": self.skeins,
            "used_g": self.used_g,
        }

    @classmethod
    def from_dict(cls, d):
        # 老存档里的 waste_g（零头）没有对应的新概念了，并进 used_g 里，
        # 这样「已经用掉多少」不会因为删了个字段而对不上。
        used = d.get("used_g", 0) + d.get("waste_g", 0)
        return cls(
            brand=d.get("brand", ""), series=d.get("series", ""),
            material=d.get("material", ""), weight_g=d.get("weight_g", 0),
            length_m=d.get("length_m", 0), price=d.get("price", 0),
            color=d.get("color", ""), color_code=d.get("color_code", ""),
            skeins=d.get("skeins", 1), used_g=used,
            yarn_id=d.get("yarn_id", ""),
        )


class Part:
    """项目里的一段：有自己单独的织法、用料和停下来的位置。

    为什么需要它：一件背心是「底边花纹 → 主体 → 领口袖口」这样一段段织下来的，
    断续织的人下次回来最想知道的是「上一段停在第几圈第几针」，而不是一个
    没有意义的百分比。

    织法决定单位：圈织数「圈」，片织数「行」。
    """

    MODES = ("圈织", "片织")

    def __init__(self, name, mode="圈织", yarns=None, round_no=0, stitch=0,
                 done=False):
        self.name = _squash(name)
        self.mode = mode if mode in self.MODES else "圈织"
        self.yarns = list(yarns or [])   # 这段用的线：[yarn_id, ...]
        self.round_no = int(round_no)    # 做到第几圈/行
        self.stitch = int(stitch)        # 这一圈/行做到第几针
        self.done = bool(done)

    @property
    def unit(self):
        return "圈" if self.mode == "圈织" else "行"

    @property
    def started(self):
        return self.done or self.round_no > 0 or self.stitch > 0

    def where(self):
        """「第 9 圈 第 0 针」这种说法 —— 下次从这儿接。"""
        if self.done:
            return "已完成"
        if not self.started:
            return "还没开始"
        return "第 {} {} 第 {} 针".format(self.round_no, self.unit, self.stitch)

    def mark(self, round_no, stitch=0):
        """记到第几圈/行、第几针。传 0 就是清零（记错了拿它退回去）。"""
        if round_no <= 0:
            self.round_no = 0
            self.stitch = 0
            return
        self.round_no = int(round_no)
        self.stitch = max(0, int(stitch))

    def to_dict(self):
        return {"name": self.name, "mode": self.mode, "yarns": list(self.yarns),
                "round_no": self.round_no, "stitch": self.stitch,
                "done": self.done}

    @classmethod
    def from_dict(cls, d):
        return cls(name=d.get("name", ""), mode=d.get("mode", "圈织"),
                   yarns=d.get("yarns", []), round_no=d.get("round_no", 0),
                   stitch=d.get("stitch", 0), done=d.get("done", False))


class Project:
    """一个钩织项目。前 7 个参数保持 V0.1 的顺序。

    yarns 里不再放 Yarn 对象了，改放 {"yarn_id": "w01", "used_g": 60}：
    同一条线被多个项目引用时不会各存一份互相打架，也能直接存进 JSON。
    """

    def __init__(self, name, needle, yarns=None, link="", current=0, total=0,
                 unit="圈", project_id="", status="在织", updated="", need=0,
                 parts=None):
        self.name = name
        self.needle = needle        # 针号（自由文本，查的时候会自动归一）
        self.yarns = []             # 用料：[{"yarn_id": ..., "used_g": ...}]
        self.link = link            # 教程/图解
        self.current = current      # 当前进度
        self.total = total          # 总进度
        self.unit = unit            # 圈 / 行
        self.project_id = project_id
        self.status = status        # 在织 / 完工 / 搁置
        self.updated = updated      # 最后一次动过的时刻（ISO 字符串，可为空）
        self.need = need            # 整件预计要吃几团（0 = 没指定，按进度反推）
        self.parts = []             # 分段：[Part, ...]，可以没有
        self._pending = []          # 还没入库的 Yarn 对象，Store.add_project 时补登记

        for item in (parts or []):
            self.parts.append(item if isinstance(item, Part)
                              else Part.from_dict(item))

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

    @property
    def shelved(self):
        """搁置：织不动了、不打算接着弄，但也不想删掉它。

        和「完工」不一样 —— 完工是真的做完了，搁置是没做完但不做了。
        混在一起会让记录说谎，所以它俩必须分开。
        """
        return self.status == "搁置"

    # —— 分段 ——

    def find_part(self, ref):
        """按名字、序号（1 起）或名字里的几个字找一段。"""
        ref = str(ref).strip()
        if not ref:
            return None
        if ref.isdigit():
            i = int(ref) - 1
            if 0 <= i < len(self.parts):
                return self.parts[i]
        for part in self.parts:
            if part.name == ref:
                return part
        for part in self.parts:
            if ref in part.name:
                return part
        return None

    def current_part(self):
        """第一个还没做完的段 —— 下次该接着织的就是它。"""
        for part in self.parts:
            if not part.done:
                return part
        return None

    @property
    def done_parts(self):
        return sum(1 for p in self.parts if p.done)

    def part_yarn_text(self, part, store):
        """某一段的用料说法。"""
        if not part.yarns:
            return "（未登记）"
        if store is None:
            return "、".join(part.yarns)
        out = []
        for rid in part.yarns:
            y = store.yarns.get(rid)
            out.append(y.short() if y else "（已删除 {}）".format(rid))
        return "、".join(out)

    def part_line(self, part, idx, store=None):
        """一段的单行说明：状态 + 序号 + 名字 + 织法 + 用料 + 停在哪。"""
        if part.done:
            icon = "✅"
        elif part is self.current_part():
            icon = "▶️"
        else:
            icon = "⬜"
        head = "{} {}. {}（{}）".format(icon, idx, part.name, part.mode)
        if part.started and not part.done:
            head += " · 做到 " + part.where()
        return "{} · {}".format(head, self.part_yarn_text(part, store))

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
                if r["used_g"] and y is not None:
                    label += " 用 {:g} 团".format(
                        round(_g_to_skeins(y, r["used_g"]), 2))
                parts.append(label)
            yarn_txt = "、".join(parts)

        mark = " ✅" if self.done else (" ⏸" if self.shelved else "")

        if self.parts:
            lines = ["🧶 {}{}｜针 {}｜{} 个部分，完成 {} 个".format(
                self.name, mark, self.needle, len(self.parts), self.done_parts)]
            for i, part in enumerate(self.parts, 1):
                lines.append("   " + self.part_line(part, i, store))
            lines.append("   用料：{}".format(yarn_txt))
            lines.append("   图解：{}".format(self.link or "（没存）"))
            return "\n".join(lines)

        prog = "{}/{}{}".format(self.current, self.total, self.unit)
        if self.total:
            prog += "（{:.0f}%）".format(self.percent)

        return "🧶 {}{}｜针 {}｜进度 {}\n   用料：{}\n   图解：{}".format(
            self.name, mark, self.needle, prog,
            yarn_txt, self.link or "（没存）")

    def to_dict(self):
        return {
            "project_id": self.project_id, "name": self.name, "needle": self.needle,
            "yarns": [dict(r) for r in self.yarns], "link": self.link,
            "current": self.current, "total": self.total, "unit": self.unit,
            "status": self.status, "updated": self.updated, "need": self.need,
            "parts": [p.to_dict() for p in self.parts],
        }

    @classmethod
    def from_dict(cls, d):
        # 老存档里 need_g 是克数，尽量换算成团；换不出来就当作没填
        need = d.get("need", 0)
        if not need and d.get("need_g"):
            need = 0
        p = cls(name=d.get("name", ""), needle=d.get("needle", ""),
                link=d.get("link", ""), current=d.get("current", 0),
                total=d.get("total", 0), unit=d.get("unit", "圈"),
                project_id=d.get("project_id", ""), status=d.get("status", "在织"),
                updated=d.get("updated", ""), need=need,
                parts=d.get("parts", []))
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
        self.meta = {}        # 杂项记录，比如「上次从计数器导入了多少」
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
        self.meta = raw.get("meta", {}) or {}
        return True

    def save(self):
        data = {
            "version": 2,
            "seq": self._seq,
            "meta": self.meta,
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

    def search(self, keyword="", order="recent"):
        """全库搜：项目名、针号、图解、分段名、品牌、系列、颜色、材质、色号。

        order: recent（最近动过在前）/ oldest（最早在前）/ name（按名字）
        界面上的放大镜就走这里。
        """
        kw = str(keyword).strip().lower()

        projects = []
        for p in self.projects.values():
            hay = " ".join([p.name, p.needle, p.link,
                            p.status, " ".join(x.name for x in p.parts)])
            if not kw or kw in hay.lower():
                projects.append(p)

        yarns = []
        for y in self.yarns.values():
            hay = " ".join([y.yarn_id, y.brand, y.series, y.material,
                            y.color, y.color_code])
            if not kw or kw in hay.lower():
                yarns.append(y)

        if order == "name":
            projects.sort(key=lambda p: p.name)
        elif order == "oldest":
            projects.sort(key=lambda p: (p.updated or "0000", p.name))
        else:                                   # recent
            projects.sort(key=lambda p: (p.updated or "0000", p.name),
                          reverse=True)
        yarns.sort(key=lambda y: y.yarn_id)
        return {"projects": projects, "yarns": yarns}

    # —— 库存扣减：对外都以「团」为单位 ——

    def consume(self, yarn, skeins):
        """用掉几团（可带小数）。允许用超，超了会标 ⚠️。"""
        y = yarn if isinstance(yarn, Yarn) else self.yarn(yarn)
        if y is None:
            raise KeyError("没有这条线：{}".format(yarn))
        if skeins <= 0:
            raise ValueError("团数得是正数；记多了想加回去，用 `退回`")
        y.used_g += _skeins_to_g(y, skeins)
        self.save()
        return y

    def restore(self, yarn, skeins):
        """撤销扣减，把团数加回库存。"""
        y = yarn if isinstance(yarn, Yarn) else self.yarn(yarn)
        if y is None:
            raise KeyError("没有这条线：{}".format(yarn))
        if skeins <= 0:
            raise ValueError("团数得是正数")
        y.used_g -= _skeins_to_g(y, skeins)
        self.save()
        return y

    def use(self, project, yarn, skeins):
        """登记「这个项目用掉了这条线几团」，同时扣库存。"""
        p = project if isinstance(project, Project) else self.project(project)
        y = yarn if isinstance(yarn, Yarn) else self.yarn(yarn)
        if p is None:
            raise KeyError("没有这个项目：{}".format(project))
        if y is None:
            raise KeyError("没有这条线：{}".format(yarn))
        grams = _skeins_to_g(y, skeins)
        rec = p.link_yarn(y, grams)
        y.used_g += grams
        p.touch()
        self.save()
        return rec

    def set_usage(self, project, yarn, skeins):
        """把「某项目用了某线几团」改成 skeins，库存跟着补差。"""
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

        grams = _skeins_to_g(y, skeins)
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

    def shelve(self, project):
        """搁置：不打算接着织了。不改进度，也不标完工 —— 那是两回事。"""
        p = project if isinstance(project, Project) else self.project(project)
        if p is None:
            raise KeyError("没有这个项目：{}".format(project))
        p.status = "搁置"
        self.save()
        return p

    def unshelve(self, project):
        """从搁置里拿回来，重新算在织。"""
        p = project if isinstance(project, Project) else self.project(project)
        if p is None:
            raise KeyError("没有这个项目：{}".format(project))
        p.status = "在织"
        p.touch()
        self.save()
        return p

    # —— 分段 ——

    def add_part(self, project, part):
        """给项目加一段。名字重复就直接报错，免得下次 `记进度` 分不清。"""
        p = project if isinstance(project, Project) else self.project(project)
        if p is None:
            raise KeyError("没有这个项目：{}".format(project))
        if p.find_part(part.name) is not None:
            raise ValueError("这个项目已经有一段叫「{}」了".format(part.name))
        p.parts.append(part)
        p.touch()
        self.save()
        return part

    def mark_part(self, project, ref, round_no, stitch=0):
        """记下某一段做到第几圈/行、第几针。"""
        p = project if isinstance(project, Project) else self.project(project)
        if p is None:
            raise KeyError("没有这个项目：{}".format(project))
        part = p.find_part(ref)
        if part is None:
            raise KeyError("这个项目里没有「{}」这一段".format(ref))
        part.mark(round_no, stitch)
        p.touch()
        self.save()
        return part

    def complete_part(self, project, ref):
        """把某一段打勾。下一段自动成为「正在做」。"""
        p = project if isinstance(project, Project) else self.project(project)
        if p is None:
            raise KeyError("没有这个项目：{}".format(project))
        part = p.find_part(ref)
        if part is None:
            raise KeyError("这个项目里没有「{}」这一段".format(ref))
        part.done = True
        p.touch()
        self.save()
        return part

    def set_remaining(self, yarn, remain_skeins):
        """直接把库存设成「还剩几团」，不管之前记的是什么。

        用「还剩多少」而不是「用掉多少」来核对，是因为剩下多少看得见，
        用掉多少得靠回忆 —— 而且这样一次就能把之前记歪的账拉回来。
        """
        y = yarn if isinstance(yarn, Yarn) else self.yarn(yarn)
        if y is None:
            raise KeyError("没有这条线：{}".format(yarn))
        if not y.weight_g:
            raise ValueError("「{}」没记一团多少克，没法按团核库存".format(y.short()))
        remain = max(0.0, float(remain_skeins))
        y.used_g = (y.skeins - remain) * y.weight_g
        self.save()
        return y

    # —— 同色系汇总：同一个颜色还剩多少 ——

    def color_groups(self, keyword=""):
        """按「品牌 + 色号/颜色名」归组。

        同品牌同色号才合并；不同品牌即使颜色名一样也分开（有色差，混算会误导）。
        """
        kw = normalize_color(keyword)
        groups = {}
        order = []
        for y in self.find_yarns():
            if not y.in_stock:          # 线头不算库存
                continue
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
            sk = sum(max(y.remain, 0) for y in g["yarns"])
            val = sum(max(y.remain, 0) * y.price for y in g["yarns"])
            rows.append((sk, g, val))
        rows.sort(key=lambda r: (-r[0], self._color_title(r[1])))

        titles = [self._color_title(r[1]) for r in rows]
        widest = max(_width(t) for t in titles)
        lines = ["🎨 颜色汇总 · {} 组（同品牌同色号才合并，按剩余团数排）".format(
            len(rows))]
        for (sk, g, val), title in zip(rows, titles):
            lines.append("   · {}  {} 条 · 剩 {:g} 团 · 值 {}".format(
                _pad(title, widest), len(g["yarns"]), round(sk, 2), _money(val)))
        return "\n".join(lines)

    def _one_color(self, group, expand=False):
        yarns = group["yarns"]
        sk = sum(max(y.remain, 0) for y in yarns)
        val = sum(max(y.remain, 0) * y.price for y in yarns)
        lines = ["🎨 {} · {} 条线 / 剩 {:g} 团 / 值 {}".format(
            self._color_title(group), len(yarns), round(sk, 2), _money(val))]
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
        # 只列「在织」的 —— 搁置的不该天天来烦你，那正是搁置的意义
        wip = [p for p in self.projects.values() if p.status == "在织"]
        if not wip:
            shelved = [p for p in self.projects.values() if p.shelved]
            if self.projects:
                txt = "没有在织中的项目了"
                if shelved:
                    txt += "（{} 个搁置中，`列` 里能看到）".format(len(shelved))
                else:
                    txt += "，都完工了 🎉"
                return txt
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

            if p.parts:
                cur = p.current_part()
                lines.append("   针 {} ｜ {} 个部分，完成 {} 个".format(
                    p.needle, len(p.parts), p.done_parts))
                if cur is not None:
                    lines.append("   ▶️ 正在：{}（{}）· {}".format(
                        cur.name, cur.mode, cur.where()))
                    lines.append("      用料：{}".format(
                        p.part_yarn_text(cur, self)))
                    rest = [x for x in p.parts if x is not cur]
                    if rest:
                        lines.append("   其余：" + " · ".join(
                            "{} {}".format("✅" if x.done else "⬜", x.name)
                            for x in rest))
                else:
                    lines.append("   ✅ {} 个部分全做完了，可以 `收尾` 了".format(
                        len(p.parts)))
            else:
                prog = "{}/{}{}".format(p.current, p.total, p.unit)
                if p.total:
                    prog += "（{:.0f}%）".format(p.percent)
                lines.append("   针 {} ｜ 进度 {}".format(p.needle, prog))

            if p.link:
                lines.append("   图解：{}".format(p.link))

            # 分段的项目，用料已经写在每段里了，不必再列一遍项目级的
            if p.parts:
                blocks.append("\n".join(lines))
                continue

            if not p.yarns:
                lines.append("   用料：（未登记）")
            for rec in p.yarns:
                y = self.yarns.get(rec["yarn_id"])
                if y is None:
                    lines.append("   用料：（{} 已不在库存）".format(
                        rec["yarn_id"] or "未入库的线"))
                    continue
                if y.remain < 0:
                    stock = "⚠️ 这条线已超用 {:g} 团".format(round(-y.remain, 2))
                elif y.is_scrap:
                    stock = "只剩 {:g} 团线头".format(round(y.remain, 2))
                else:
                    stock = "这条线还剩 {:g} 团".format(round(y.remain, 2))
                lines.append("   用料：{} ｜ 本项目 {:g} 团 ｜ {}".format(
                    y.short(), round(_g_to_skeins(y, rec["used_g"]), 2), stock))

            blocks.append("\n".join(lines))
        return "\n".join(blocks)

    # —— 够不够：按已用和进度外推，这条线撑不撑得到完工 ——

    def enough_report(self, project=None):
        """project 为空时，把所有在织的项目都算一遍。"""
        if project is None or project == "":
            wip = [p for p in self.projects.values() if p.status == "在织"]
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

        def kind_of(y):
            # 同一「种线」= 品牌 + 系列 + 颜色。
            # 颜色必须算进去：同牌同系列的松果绿和抹茶绿，织格子时根本不能互相替，
            # 混成一种会让「够不够」偏乐观（V1.1 的错误，真实使用才撞出来）。
            return (_squash(y.brand).lower(), _squash(y.series).lower(),
                    y.color_key()[1])

        # 柜子里每种线总共还剩几团（同品牌同系列同色的不同批次能互相替）
        # 线头（不到 1/4 团）不计入 —— 按你的规矩，那不算库存
        stock = {}
        for z in self.yarns.values():
            k = kind_of(z)
            stock[k] = stock.get(k, 0.0) + (z.remain if z.in_stock else 0)

        groups = {}
        order = []
        for rec in p.yarns:
            y = self.yarns.get(rec["yarn_id"])
            if y is None:
                continue
            k = kind_of(y)
            if k not in groups:
                groups[k] = {"label": "{}·{} {}".format(
                    y.brand, y.series, y.color_label()), "used": 0.0}
                order.append(k)
            groups[k]["used"] += _g_to_skeins(y, rec["used_g"])

        if p.done:
            used = sum(g["used"] for g in groups.values())
            return head + "\n   已经完工了，实际用料 {:g} 团。".format(round(used, 2))

        lines = [head]
        missing = sum(1 for r in p.yarns if r["yarn_id"] not in self.yarns)
        if missing:
            lines.append("   （有 {} 条线已不在库存里，跳过）".format(missing))
        if not order:
            lines.append("   这个项目的用料都找不到对应库存了。")
            return "\n".join(lines)

        frac = (p.current / p.total) if p.total else 0.0

        # 模式一：你直接说了整件要吃几团
        if p.need > 0:
            total_used = sum(g["used"] for g in groups.values())
            still = max(p.need - total_used, 0.0)
            avail = sum(stock.get(k, 0.0) for k in order)

            lines.append("   预计用料 {:g} 团（已用 {:g} 团，还差 {:g} 团）".format(
                round(p.need, 2), round(total_used, 2), round(still, 2)))
            lines.append("   这个项目用到的线，柜子里共还剩 {:g} 团 —— {}".format(
                round(avail, 2), "、".join(groups[k]["label"] for k in order)))

            surplus = avail - still
            if surplus >= -1e-9:
                if surplus < 1e-9:
                    lines.append("   ⚡ 刚好够，一点余量都没有")
                elif still > 0 and surplus < still * 0.1:
                    lines.append("   ⚡ 只余 {:g} 团，余量很薄".format(round(surplus, 2)))
                else:
                    lines.append("   ✅ 够，余 {:g} 团".format(round(surplus, 2)))
            else:
                short = -surplus
                n = int(math.ceil(short - 1e-9))
                top = max(order, key=lambda k: stock.get(k, 0.0))
                lines.append("   ⚠️ 还差 {:g} 团 —— 该补 {} 团「{}」".format(
                    round(short, 2), n, groups[top]["label"]))
            if len(order) > 1:
                lines.append("   （这个项目用了 {} 种线，这里按合计糙算）".format(len(order)))
            return "\n".join(lines)

        # 模式二：从「已经用了几团 ÷ 进度」外推
        projected = 0
        for k in order:
            g = groups[k]
            used = g["used"]
            block = ["   {}".format(g["label"])]

            if used <= 0:
                block.append("      还没记用量，推不了 —— 补一笔："
                             "用线 {} 线 团数".format(p.project_id))
            elif frac <= 0:
                block.append("      已用 {:g} 团，但进度还是 0，没法按比例推".format(
                    round(used, 2)))
            else:
                projected += 1
                total_need = used / frac
                still = total_need - used
                avail = stock.get(k, 0.0)
                surplus = avail - still

                block.append(
                    "      整件约需 {:g} 团，还差 {:g} 团；柜子里这个线共还剩 {:g} 团".format(
                        round(total_need, 2), round(still, 2), round(avail, 2)))

                if surplus >= -1e-9:
                    if surplus < 1e-9:
                        block.append("      ⚡ 刚好够，一点余量都没有")
                    elif still > 0 and surplus < still * 0.1:
                        block.append("      ⚡ 只余 {:g} 团，余量很薄".format(
                            round(surplus, 2)))
                    else:
                        block.append("      ✅ 够，余 {:g} 团".format(round(surplus, 2)))
                else:
                    short = -surplus
                    # 不到整件 5%、又不到半团，就当「基本够」——
                    # 长短松紧留点余地是常态，不该拿半团以内的差来报警
                    if short <= max(0.5, total_need * 0.05):
                        block.append(
                            "      ⚡ 只差 {:g} 团（{:.1f}%），长短灵活的话可以不管".format(
                                round(short, 2), short / total_need * 100))
                    else:
                        n = int(math.ceil(short - 1e-9))
                        block.append(
                            "      ⚠️ 还差 {:g} 团 —— 该补 {} 团「{}」".format(
                                round(short, 2), n, g["label"]))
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

    def scraps(self):
        """线头：还剩下一点、但不到 1/4 团的那些。"""
        return [y for y in self.find_yarns() if y.is_scrap]

    def scrap_line(self):
        """线头那一行的说法。攒够 4 块就提醒一句 —— 那够开个小披肩了。"""
        scraps = self.scraps()
        if not scraps:
            return ""
        total = sum(y.remain for y in scraps)
        txt = "🧵 线头 {} 块 · 合计 {:g} 团".format(len(scraps), round(total, 2))
        if len(scraps) >= 4:
            txt += " —— 够开个小披肩了 🐋"
        return txt

    def stats_text(self):
        stocked = [y for y in self.yarns.values() if y.in_stock]
        total_sk = sum(y.skeins for y in stocked)
        left_sk = sum(y.remain for y in stocked)
        value = sum(y.value for y in stocked)
        wip = [p for p in self.projects.values() if p.status == "在织"]
        shelved = [p for p in self.projects.values() if p.shelved]
        colors = len(self.color_groups())
        no_price = sum(1 for y in stocked if not y.price)
        over = [y for y in self.yarns.values() if y.remain < 0]

        value_txt = _money(value)
        if no_price:
            value_txt += "（{} 条线没填价格，没算进来）".format(no_price)

        proj_txt = "🧶 项目 {} 个，在织 {} 个".format(len(self.projects), len(wip))
        if shelved:
            proj_txt += "，搁置 {} 个".format(len(shelved))

        text = ("📦 藏线 {} 条 / {:g} 团（剩 {:g} 团）/ 价值 {}\n{}").format(
            len(stocked), round(total_sk, 2), round(left_sk, 2),
            value_txt, proj_txt)
        scrap = self.scrap_line()
        if scrap:
            text += "\n" + scrap
        if over:
            text += "\n⚠️ {} 条线记成超用了，`改线` 或 `退回` 可以修".format(len(over))
        if colors:
            text += "\n🎨 {} 组颜色/色号（`同色` 看每种还剩多少）".format(colors)
        return text

    def list_all(self, keyword=""):
        kw = str(keyword).strip()
        # 线头（不到 1/4 团）单独成行，不混进库存清单
        stocked = [y for y in self.find_yarns(kw) if y.in_stock]
        scraps = [y for y in self.find_yarns(kw) if y.is_scrap]
        projects = sorted(self.projects.values(), key=lambda p: p.project_id)
        if kw:
            projects = [p for p in projects
                        if kw.lower() in (p.name + p.needle).lower()]

        lines = ["—— 线 · {} 条{} ——".format(
            len(stocked), "" if not kw or len(stocked) == len(self.yarns)
            else "（从 {} 条里筛的）".format(len(self.yarns)))]
        lines += ["  " + y.show() for y in stocked] or ["  （空）"]

        if scraps:
            total = sum(y.remain for y in scraps)
            lines.append("  🧵 另有 {} 块线头，合计 {:g} 团（不到 1/4 团，不算进库存）".format(
                len(scraps), round(total, 2)))
            if len(scraps) >= 4:
                lines.append("     —— 攒够 4 块了，够开个小披肩 🐋")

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
    """完工收尾：核对实际用量 → 标完工 → 汇报。"""
    overrides = {}
    for spec in usage_specs:
        rid, n = _parse_yarn_spec(spec)
        overrides[rid] = n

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
        old = round(_g_to_skeins(y, rec["used_g"]), 2)
        if y.yarn_id in overrides:
            actual = overrides[y.yarn_id]
        elif yes:
            actual = old
        else:
            actual = _ask_number(
                "   {} {} · 已记 {:g} 团，实际用了多少？ [{:g}] ".format(
                    y.yarn_id, y.short(), old, old), old)
        if abs(actual - old) > 1e-9:
            store.set_usage(project, y, actual)
            print("      {} → {:g} 团 改成 {:g} 团，库存跟着补差".format(
                y.yarn_id, old, actual))
        else:
            print("      {} → {:g} 团 ✓".format(y.yarn_id, actual))

    print()
    print("② 剩下的线")
    for rec, y in pairs:
        if y.remain > 0:
            print("      {} 还剩 {:g} 团 → 放回库存".format(
                y.yarn_id, round(y.remain, 2)))
        elif y.remain < 0:
            print("      {} 用超了 {:g} 团（记录比实际少，下次记得补）".format(
                y.yarn_id, round(-y.remain, 2)))
        else:
            print("      {} 正好用完".format(y.yarn_id))

    store.complete(project)

    total_used = sum(_g_to_skeins(y, rec["used_g"]) for rec, y in pairs)
    cost = sum(_g_to_skeins(y, rec["used_g"]) * y.price for rec, y in pairs)

    print()
    print("③ 收尾完成")
    print("   ✅ {} 已标成完工，共用料 {:g} 团，约值 {}".format(
        project.name, round(total_used, 2), _money(cost)))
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
        prog="crochet.py",
        description="Crochetivity · 奇织妙想 V1.6 —— 管毛线库存，也管项目进度")
    p.add_argument("--data", help="存档路径（默认脚本旁边的 crochet_data.json）")
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("ls", aliases=["列"], help="列出一览")
    s.add_argument("keyword", nargs="?", default="", help="只显示含这个关键字的")

    s = sub.add_parser("add-yarn", aliases=["加线"],
                       help="入库一卷线（只有品牌和系列是必填）")
    s.add_argument("brand", help="品牌")
    s.add_argument("series", help="系列")
    s.add_argument("--color", default="", help="颜色")
    s.add_argument("--code", default="", help="色号")
    s.add_argument("--skeins", type=float, default=1, help="买了几团（默认 1）")
    s.add_argument("--weight", type=float, default=0,
                   help="一团多少克（可选，只用来换算和显示）")
    s.add_argument("--material", default="", help="材质（可选）")
    s.add_argument("--price", type=float, default=0, help="一团多少钱（可选）")
    s.add_argument("--length", type=float, default=0, help="一团多少米（可选）")

    s = sub.add_parser("add-project", aliases=["加项目"], help="开一个新项目")
    s.add_argument("name", help="项目名")
    s.add_argument("needle", help="针号，如 2.5mm")
    s.add_argument("--link", default="", help="教程/图解链接")
    s.add_argument("--total", type=int, default=0, help="总圈数/行数")
    s.add_argument("--current", type=int, default=0,
                   help="已经织到哪了（补录半成品时用，不用再跑一次 推进）")
    s.add_argument("--unit", default="圈", help="进度单位（默认 圈）")
    s.add_argument("--yarn", action="append", default=[], metavar="w01:0.5",
                   help="用料，可重复：--yarn w01:0.5（几团）")
    s.add_argument("--last", default="",
                   help="最后动过是哪天（YYYY-MM-DD）；补录旧项目时很有用")
    s.add_argument("--need", type=float, default=0, metavar="团数",
                   help="整件预计要吃几团（开工前就知道的话填这里）")

    s = sub.add_parser("use", aliases=["用线"], help="登记用料并扣库存")
    s.add_argument("project", help="项目编号或名字")
    s.add_argument("yarn", help="线编号或关键字")
    s.add_argument("skeins", type=float, help="用掉几团（可带小数，如 0.3）")

    s = sub.add_parser("consume", aliases=["用掉"],
                       help="扣库存但不建项目：零碎小东西（玩偶、杯垫）用这条")
    s.add_argument("yarn", help="线编号或关键字")
    s.add_argument("skeins", type=float, help="用掉几团（可带小数，如 0.3）")

    s = sub.add_parser("restore", aliases=["退回"],
                       help="记错了把线加回库存")
    s.add_argument("yarn", help="线编号或关键字")
    s.add_argument("skeins", type=float, help="退回几团")

    s = sub.add_parser("finish", aliases=["收尾"],
                       help="项目织完了：核对实际用量、标完工、看剩线")
    s.add_argument("project", help="项目编号或名字")
    s.add_argument("--usage", action="append", default=[], metavar="w01:0.5",
                   help="直接指定实际用量（团），不问；没写的才提问")
    s.add_argument("--yes", "-y", action="store_true",
                   help="全程用默认值，什么都不问")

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
    for opt in ("total", "current"):
        s.add_argument("--" + opt, type=int, default=argparse.SUPPRESS)
    s.add_argument("--need", type=float, default=argparse.SUPPRESS)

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

    s = sub.add_parser("shelve", aliases=["搁置"],
                       help="织不动了：先放起来，不再出现在「接着织」里")
    s.add_argument("project", help="项目编号或名字")

    s = sub.add_parser("unshelve", aliases=["复工"],
                       help="把搁置的项目拿回来，重新算在织")
    s.add_argument("project", help="项目编号或名字")

    s = sub.add_parser("add-part", aliases=["加部分"],
                       help="给项目加一段：单独记织法、用料、做到哪")
    s.add_argument("project", help="项目编号或名字")
    s.add_argument("name", help="这段叫什么，如 底边花纹 / 主体 / 领口袖口")
    s.add_argument("--mode", choices=["圈织", "片织"], default="圈织",
                   help="圈织数圈，片织数行（默认圈织）")
    s.add_argument("--yarn", action="append", default=[], metavar="w03",
                   help="这段用的线，可重复")

    s = sub.add_parser("mark", aliases=["记进度"],
                       help="记下某一段做到第几圈/行、第几针")
    s.add_argument("project", help="项目编号或名字")
    s.add_argument("part", help="段名或序号（1 起）")
    s.add_argument("round_no", type=int, help="做到第几圈/行")
    s.add_argument("stitch", type=int, nargs="?", default=0,
                   help="这一圈/行做到第几针（默认 0，表示刚开这一圈）")

    s = sub.add_parser("done-part", aliases=["完成部分"],
                       help="把某一段打勾，下一段自动成为「正在做」")
    s.add_argument("project", help="项目编号或名字")
    s.add_argument("part", help="段名或序号（1 起）")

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
                                      need=getattr(args, "need", 0)))
        # 项目先建好拿到编号，再逐个登记用料（这样才会扣库存）
        for rid, n in specs:
            y = store.yarn(rid)
            if y is None:
                print("⚠️ 没找到这条线，跳过：{}".format(rid))
                continue
            if n:
                store.use(p, y, n)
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
        if args.skeins <= 0:
            return fail("团数得是正的")
        try:
            store.use(p, y, args.skeins)
        except ValueError as e:
            return fail(str(e))
        print("已记 {} 用了 {:g} 团".format(p.name, args.skeins))
        print("  " + y.show())

    elif cmd in ("consume", "用掉"):
        y = store.yarn(args.yarn)
        if y is None:
            return fail("没有这条线：{}".format(args.yarn))
        if args.skeins <= 0:
            return fail("团数得是正的；要是记多了想加回去，用 `退回`")
        try:
            store.consume(y, args.skeins)
        except ValueError as e:
            return fail(str(e))
        print("已扣掉 {:g} 团（不建项目，只记账）".format(args.skeins))
        print("  " + y.show())

    elif cmd in ("restore", "退回"):
        y = store.yarn(args.yarn)
        if y is None:
            return fail("没有这条线：{}".format(args.yarn))
        if args.skeins <= 0:
            return fail("团数得是正的")
        try:
            store.restore(y, args.skeins)
        except ValueError as e:
            return fail(str(e))
        print("已退回 {:g} 团 到库存".format(args.skeins))
        print("  " + y.show())

    elif cmd in ("finish", "收尾"):
        p = store.project(args.project)
        if p is None:
            return fail("没有这个项目：{}".format(args.project))
        return _finish_flow(store, p, args.usage, args.yes)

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
                   ("need", "need"))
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

    elif cmd in ("shelve", "搁置"):
        p = store.project(args.project)
        if p is None:
            return fail("没有这个项目：{}".format(args.project))
        store.shelve(p)
        print("⏸ {} 已搁置 —— 它会从「接着织」里消失，`列` 里还能看到。".format(p.name))
        print("   哪天想捡回来：`py crochet.py 复工 {}`".format(p.project_id))

    elif cmd in ("unshelve", "复工"):
        p = store.project(args.project)
        if p is None:
            return fail("没有这个项目：{}".format(args.project))
        store.unshelve(p)
        print("▶️ {} 重新算在织了。".format(p.name))
        print(p.show(store))

    elif cmd in ("add-part", "加部分"):
        p = store.project(args.project)
        if p is None:
            return fail("没有这个项目：{}".format(args.project))
        ids = []
        for ref in args.yarn:
            y = store.yarn(ref)
            if y is None:
                return fail("没有这条线：{}".format(ref))
            ids.append(y.yarn_id)
        try:
            part = store.add_part(p, Part(args.name, args.mode, ids))
        except ValueError as e:
            return fail(str(e))
        print("已加：{}（{}）".format(part.name, part.mode))
        print(p.show(store))

    elif cmd in ("mark", "记进度"):
        p = store.project(args.project)
        if p is None:
            return fail("没有这个项目：{}".format(args.project))
        if not p.parts:
            return fail("「{}」还没分段 —— 先用 `加部分 {} 名字` 加一段"
                        .format(p.name, p.project_id))
        try:
            part = store.mark_part(p, args.part, args.round_no, args.stitch)
        except KeyError as e:
            return fail(str(e))
        print("✏️ {} · {} 记到 {}".format(p.name, part.name, part.where()))
        print("   下次从这儿接。")

    elif cmd in ("done-part", "完成部分"):
        p = store.project(args.project)
        if p is None:
            return fail("没有这个项目：{}".format(args.project))
        try:
            part = store.complete_part(p, args.part)
        except KeyError as e:
            return fail(str(e))
        print("✅ {} · {} 完成".format(p.name, part.name))
        nxt = p.current_part()
        if nxt is None:
            print("   全部部分都做完了 🎉")
        else:
            print("   下一段：{}（{}）· {}".format(nxt.name, nxt.mode, nxt.where()))

    else:
        # 不带参数就跑到这里。以前直接甩一大段 argparse 帮助，
        # 对不熟命令行的人等于「一堆看不懂的英文」—— 这里换成人话。
        print("🧶 Crochetivity · 奇织妙想")
        print()
        print("这是命令行工具：`py crochet.py` 后面要跟一个「动作」。")
        print("（刚才那一大段不是报错，是命令清单。）")
        print()
        print("最常用的四条，直接复制就能跑：")
        print()
        print("  py crochet.py 列")
        print("      看全部库存和项目")
        print()
        print("  py crochet.py 接着织")
        print("      在织的、晾了多久、从哪一针接着起")
        print()
        print("  py crochet.py 用掉 秋霭 0.5")
        print("      用掉半团线（0.5 就是半团，0.3 就是三成）")
        print()
        print("  py crochet.py 记进度 绿色格子背心 主体 9 0")
        print("      记到第 9 圈第 0 针")
        print()
        print("你现在的情况：")
        print()
        print(store.stats_text())
        print()
        print("─────────────────────────────────────────")
        print("全部命令：py crochet.py --help")
        print("每条命令怎么用：py crochet.py <命令> --help")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
