# -*- coding: utf-8 -*-
"""A股第十七轮：业绩预告、回购、股东增减持。先 py dl17.py 下载数据，再 py r17.py（写 results/results17.json）。
规则见《事先登记_A股第十七轮.md》。成本、涨跌停、统计量沿用前几轮（engine1）。"""
import json, os, gzip, gc
import numpy as np
import pandas as pd
import engine1 as E1
from engine1 import P, D, T, N, VALID, UNIV, STAMP, ev_stats, _exit, CUM_OO
from common import H, COMM, SLIP

E1.THR = 3.5
CODES = list(P["codes"]); CIDX = {c: i for i, c in enumerate(CODES)}
EM = os.path.join(H, "data", "em")
np.seterr(invalid="ignore", divide="ignore")
for _k in ("raw_open", "raw_high", "raw_low", "raw_close", "up", "dn", "ref", "touch_up", "high", "low", "factor", "close_up", "close_dn"):
    P.pop(_k, None)
for _k in ("R_CO", "R_CC"):
    setattr(E1, _k, None)
gc.collect()
MAIN = np.array([c.startswith("sh60") or c.startswith("sz00") for c in CODES])
MAINM = np.broadcast_to(MAIN, (T, N))


def rows(name):
    with gzip.open(os.path.join(EM, name), "rt", encoding="utf-8") as f:
        for l in f:
            yield json.loads(l)


def tidx(day):
    k = int(np.searchsorted(D, pd.Timestamp(day[:10])))
    return k if k < T else None


def code_of(s):
    s = str(s)
    return ("sh" if s.startswith("6") else "sz") + s


def trades_fixed_noov(entry, hold, cost=1.0):
    """t 收盘出信号，t+1 开盘买，持有 hold 天开盘卖；同一只股票持仓期间不重复进场。"""
    entry = entry & UNIV
    out = []
    for j in np.where(entry.any(0))[0]:
        ts = np.where(entry[:, j])[0]; free = 0; i = 0
        while i < len(ts):
            t = ts[i]
            if t < free: i = np.searchsorted(ts, free); continue
            e = t + 1
            if e >= T - 1 or not VALID[e, j] or P["open_up"][e, j]: i += 1; continue
            x, px = _exit(j, e + hold)
            if x is None: break
            g = px / P["open"][e, j] - 1
            net = (1 + g) * (1 - cost * (COMM + SLIP + STAMP[x])) / (1 + cost * (COMM + SLIP)) - 1
            out.append((e, j, x, g, net, np.expm1(CUM_OO[x] - CUM_OO[e])))
            free = x; i = np.searchsorted(ts, free)
    return np.array(out) if out else np.zeros((0, 6))


def mask(keys, lag=0):
    m = np.zeros((T, N), bool)
    for t, j in keys:
        if t + lag < T: m[t + lag, j] = True
    return m


def predict(kind, lo=None):
    out = set()
    for r in rows("predict.jsonl.gz"):
        if r["PREDICT_FINANCE_CODE"] != "004" or r["PREDICT_TYPE"] != kind or not r["NOTICE_DATE"]: continue
        if lo is not None and (r["ADD_AMP_LOWER"] is None or r["ADD_AMP_LOWER"] < lo): continue
        c = code_of(r["SECURITY_CODE"]); t = tidx(r["NOTICE_DATE"])
        if c in CIDX and t is not None: out.add((t, CIDX[c]))
    return sorted(out)


def buyback(min_ratio=None):
    first = {}
    for r in rows("repo.jsonl.gz"):
        c = code_of(r["DIM_SCODE"]); d = r["DIM_DATE"]
        if c not in CIDX or not d: continue
        if min_ratio is not None:
            if not r["REPURAMOUNTLIMIT"] or not r["ZSZ"] or r["REPURAMOUNTLIMIT"] / r["ZSZ"] < min_ratio: continue
        k = (c, r["REPURCODE"])
        if k not in first or d < first[k][0]: first[k] = (d, c)
    out = set()
    for d, c in first.values():
        t = tidx(d)
        if t is not None: out.add((t, CIDX[c]))
    return sorted(out)


def holders(direction, lo):
    agg = {}
    for r in rows("holderchg.jsonl.gz"):
        if r["DIRECTION"] != direction or not r["NOTICE_DATE"]: continue
        c = code_of(r["SECURITY_CODE"]); t = tidx(r["NOTICE_DATE"])
        if c not in CIDX or t is None: continue
        k = (t, CIDX[c]); agg[k] = agg.get(k, 0.0) + (r["CHANGE_FREE_RATIO"] or 0.0)
    return sorted(k for k, v in agg.items() if v >= lo)


NAMES = {"Q01": "业绩预增", "Q02": "业绩预告扭亏", "Q03": "回购预案", "Q04": "股东增持", "Q05": "大额减持完成后买入"}


def main():
    R = {}

    def ev(key, a, variants):
        s = mask(a)
        mk = lambda c: trades_fixed_noov(s, 20, c)
        st = ev_stats(mk(1.0)); st["t_cost2"] = ev_stats(mk(2.0))["t"]; z = ev_stats(mk(0.0)); st["mean_cost0"], st["t_cost0"] = z["mean"], z["t"]
        st["variants"] = {k: {kk: ev_stats(f())[kk] for kk in ("mean", "t", "n")} for k, f in variants(s).items()}
        st["verdict"], st["criteria"] = E1.verdict(st, st["variants"], False); st["kind"] = "event"; st["name"] = NAMES[key]; R[key] = st
        print(key, NAMES[key], "事件", len(a), st["verdict"], "超额 %+.3f%% t %.2f 训练 %.2f 验证 %.2f n %d" % (100 * st["mean"], st["t"], st["t_train"], st["t_val"], st["n"]),
              {k: (round(v["t"], 2), v["n"]) for k, v in st["variants"].items()}, flush=True)
        gc.collect()

    h60 = lambda s: trades_fixed_noov(s, 60)
    main_ = lambda s: trades_fixed_noov(s & MAINM, 20)
    ev("Q01", predict("预增", 50), lambda s: {"持有 60 天": lambda: h60(s), "增幅下限 ≥ 100%": lambda: trades_fixed_noov(mask(predict("预增", 100)), 20), "只要主板": lambda: main_(s)})
    a2 = predict("扭亏")
    ev("Q02", a2, lambda s: {"持有 60 天": lambda: h60(s), "公告后第 5 天": lambda: trades_fixed_noov(mask(a2, 5), 20), "只要主板": lambda: main_(s)})
    ev("Q03", buyback(), lambda s: {"持有 60 天": lambda: h60(s), "金额上限 ≥ 市值 1%": lambda: trades_fixed_noov(mask(buyback(0.01)), 20), "只要主板": lambda: main_(s)})
    ev("Q04", holders("增持", 0.0), lambda s: {"持有 60 天": lambda: h60(s), "占流通股 ≥ 0.5%": lambda: trades_fixed_noov(mask(holders("增持", 0.5)), 20), "只要主板": lambda: main_(s)})
    ev("Q05", holders("减持", 1.0), lambda s: {"持有 60 天": lambda: h60(s), "占流通股 ≥ 3%": lambda: trades_fixed_noov(mask(holders("减持", 3.0)), 20), "只要主板": lambda: main_(s)})

    os.makedirs(os.path.join(H, "results"), exist_ok=True)
    json.dump(R, open(os.path.join(H, "results", "results17.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
              default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))


if __name__ == "__main__":
    main()
