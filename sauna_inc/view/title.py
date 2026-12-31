"""タイトル画面: アイコンとそろえた図面（青焼き）。紺の紙に方眼、白い線のサウナ室の断面図、点で書いたロゴ。

ボタンの位置とタップは部品の座標（256×144）、絵は実際の画面の解像度で描く。
"""

import pyxel as px

import const as c
import device
import text_ja as t
from view import blueprint as bp
from view import uikit
from view.layout import hit
from view.palette import C
from view.passport import small_book

# ロゴ用の 5×7 ドット文字
_GLYPHS = {
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "N": ("10001", "11001", "10101", "10101", "10011", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10000", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000",) * 7,
}
LOGO, LOGO_PX = t.GAME_TITLE, 5  # ロゴの 1 ドット = 5px


def logo_size(dot):
    """点で書いた THE SAUNA の (幅, 高さ)。画面のドットで。"""
    return (len(LOGO) * 6 - 1) * dot, 7 * dot


def edged_logo(x, y, dot, col, edge):
    """点で書いた THE SAUNA を、ふちどりつきで（絵の上でも読めるように）。x, y, dot は画面のドット。"""
    dots = [(x + (i * 6 + k) * dot, y + row * dot) for i, ch in enumerate(LOGO)
            for row, line in enumerate(_GLYPHS[ch]) for k, bit in enumerate(line) if bit == "1"]
    for dx, dy in dots:
        px.rect(dx - 2, dy - 2, dot + 4, dot + 4, edge)
    for dx, dy in dots:
        px.rect(dx, dy, dot, dot, col)


class Title:
    def __init__(self, screen_w, font, has_save, shop=None, hats=False):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2
        self.font = font
        self.has_save = has_save
        self.hats = hats  # ガチャを回せるハットがあるか（旅券に金の点を付ける）
        # 表題欄: (お店の名前, サウナ室の温度, 水風呂の温度)。セーブがなければ開業時の温度
        self.shop = shop or ("THE SAUNA", c.START_SAUNA_TEMP, c.START_WATER_TEMP)

    def _buttons(self):
        x = self.ox + c.CORE_W - 59  # 右上の小さいボタン。ロゴにも図面の枠の線にもかからないよう、たてに並べる
        lic = {"memories": (x, 8, 52, 14),
               "achievements": (x, 24, 52, 14),
               "passport": (self.ox + 10, 74, 34, 56)}  # 左の、旅券の絵
        if c.INSTAGRAM_URL:
            lic["instagram"] = (x, 40, 52, 14)
        if self.has_save:
            return {"continue": (self.ox + 46, 118, 78, 20), "new": (self.ox + 132, 118, 78, 20), **lic}
        return {"new": (self.ox + 89, 118, 78, 20), **lic}

    def tap(self, tx, ty):
        """"continue" / "new" / "memories" / "achievements" / "passport" / "instagram" を返す。

        セーブがあるときの "new" は「お店をえらぶ」（枠をえらぶ画面へ）。

        px はこのファイルでは pyxel のことなので、タップの位置は tx, ty で受け取る。
        """
        for name, rect in self._buttons().items():
            if not hit(rect, tx, ty):
                continue
            return name
        return None

    # --- 描画（実際の画面の解像度で描く）------------------------------
    def draw(self):
        S = c.UI_SCALE
        W, H, f = self.w * S, c.SCREEN_H, px.frame_count
        ox = self.ox * S  # 基準 512 幅の左端
        font = self.font.font
        # 紺の紙と方眼、図面の枠
        bp.sheet(W, H)
        px.rectb(6, 6, W - 12, H - 12, C["bpline"])
        px.rectb(9, 9, W - 18, H - 18, C["bp2"])
        # ロゴ（点で書いた THE SAUNA）と副題
        logo_w = len(LOGO) * 6 * LOGO_PX - LOGO_PX
        lx = ox + (c.CORE_W * S - logo_w) // 2
        self._logo(lx, 22, C["bpline"])
        sub = t.TITLE_SUB
        tw = font.text_width(sub)
        px.text(ox + (c.CORE_W * S - tw) // 2, 62, sub, C["bpdim"], font)
        # サウナ室の断面図と寸法線
        dr = bp.Drawing(ox + c.CORE_W * S // 2, 138, 9.0, 4.5, 9.0)
        bp.sauna_room(dr, f)
        bp.dimension(dr, (0, 10, -0.8), (10, 10, -0.8), (-7, 7), "3,700", font)
        bp.dimension(dr, (10, 0, -0.8), (10, 10, -0.8), (7, 7), "3,700", font)
        # 表題欄（部屋の絵の左）: お店の名前、サウナ室と水風呂の温度
        name, sauna, water = self.shop
        rows = (name, t.TITLE_SAUNA_TEMP.format(v=sauna), t.TITLE_WATER_TEMP.format(v=water))
        width = max(font.text_width(r) for r in rows) + 12
        bp.title_block(max(16, ox + 20), 96, width, rows, font)

        version, build = device.version()
        if version:  # 版とビルド番号: お問い合わせのときに伝えてもらう（左下のすみ）
            px.text(max(14, ox + 14), H - 24, t.VERSION.format(version=version, build=build), C["bpdim"], font)
        for name, rect in self._buttons().items():
            if name == "passport":
                x, y = rect[0] * S, rect[1] * S
                small_book(x + 8, y + 6, 52, 72, self.hats)
                tw = font.text_width(t.BTN_PASSPORT)
                px.text(x + (rect[2] * S - tw) // 2 + 1, y + 86, t.BTN_PASSPORT, C["bpline"], font)
                continue
            if name in ("memories", "achievements", "instagram"):
                label = {"memories": t.MEMORIES_BUTTON,
                         "achievements": t.BTN_ACHIEVEMENTS, "instagram": t.BTN_INSTAGRAM_TITLE}[name]
                uikit.button(rect, label, self.font.font, "normal")
                continue
            label = t.TITLE_CONTINUE if name == "continue" else (t.TITLE_SLOTS if self.has_save else t.TITLE_START)
            style = "primary" if name == "continue" or not self.has_save else "normal"
            uikit.button(rect, label, self.font.font, style)

    def _logo(self, x, y, col):
        for i, ch in enumerate(LOGO):
            for row, line in enumerate(_GLYPHS[ch]):
                for col_i, bit in enumerate(line):
                    if bit == "1":
                        px.rect(x + (i * 6 + col_i) * LOGO_PX, y + row * LOGO_PX, LOGO_PX - 1, LOGO_PX - 1, col)
