"""「もう一杯！」のストア素材に共通の場面づくり（make_store_shots.py と make_onemore_preview.py が使う）。

本物の決まり（sim/onemore.py）のまま遊ぶ。見せ場になる回（あと 1 人でおひらき、の所からクリア）を、店の番号をかえて探す。
"""
GOAL = 5
GRADES = ("good", "good", "perfect", "good", "perfect")   # 1 杯目は針なし。2 杯目からの出来


def shop(Game, put, stage="tokyo"):
    """ロウリュサウナがあって、熱波師が育った店。"""
    g = Game(7, stage)
    g.funds = 400_000_000
    while g.width < 19:
        g.extend()
    lid = put(g, "loyly", 4)
    put(g, "bath", 3)
    put(g, "restaurant", 4)
    g.candidates["aufguss"] = [{"level": 3, "ask": 1500, "trait": "show", "who": 5}]
    g.candidates["clean"] = [{"level": 3, "ask": 1500}]
    g.hire("aufguss")
    g.hire("clean")
    g.set_style(lid, "wood", "kelo")
    g.staff["aufguss"]["tool"] = "towel"
    g.rules["sign"] = True
    g.fame, g.fans, g.month, g.funds = 1.3, 180.0, 13, 28_400_000
    g.cup_best, g.show_seen = GOAL - 1, True
    return g, lid


def find_show(g):
    """4 杯目までに、おひらきの 1 人前まで出ていって、5 杯目でクリアする回になる店の番号をつける。"""
    for n in range(20000):
        g.store_id = f"s{n}"
        show = g.start_show()
        show.set_goal(GOAL)
        outs = []
        for grade in GRADES:
            show.pour(grade)
            outs.append(show.count("out"))
        if show.result == "clear" and outs[2] >= 1 and outs[3] == outs[4] == show.lives - 1:
            return outs
    raise SystemExit("見せ場になる回が見つからない（onemore.py の数字が変わった？）")


def aim_at(one, grade, step, lead=0):
    """針が、その出来の所に来るまで進める。step: 1 フレーム進める関数。lead: 押してから止まるまでのフレーム数。"""
    while True:
        step()
        one.f += lead
        at, off = one.needle(), abs(one.needle() - 0.5) * 2
        one.f -= lead
        if one.f - one.at > 12 and one.show.grade(at) == grade and (grade == "perfect" or off < one.show.zone() * 0.8):
            return
