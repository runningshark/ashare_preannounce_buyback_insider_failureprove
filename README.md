# .

**业绩预增、业绩扭亏、回购预案、股东增持、大额减持完成后买入：A股第十七轮，5 条全部失败。** 属于 [A股量化失败合集 ashare-failure-archive](https://github.com/runningshark/ashare-failure-archive)。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 126 | Q01 | 业绩预增：归母净利润预告增幅下限 ≥ 50%，公告次日开盘买，持有 20 天 | 确认失败（为负） | 每笔超出随手进场 −0.12%（t = −0.48）；训练段 / 验证段 t −0.62 / −0.10 | [详情](reports/Q01_earnings_preannounce_up.md) |
| 127 | Q02 | 业绩预告扭亏：归母净利润预告扭亏为盈，公告次日开盘买，持有 20 天 | 确认失败（不显著） | 每笔超出随手进场 +0.57%（t = 1.87）；训练段 / 验证段 t 2.28 / 0.35 | [详情](reports/Q02_earnings_preannounce_turnaround.md) |
| 128 | Q03 | 回购预案：公司第一次公告回购方案，次日开盘买，持有 20 天 | 确认失败（为负） | 每笔超出随手进场 −0.34%（t = −1.43）；训练段 / 验证段 t −2.30 / −0.59 | [详情](reports/Q03_buyback_plan.md) |
| 129 | Q04 | 股东增持：重要股东或董监高增持公告，次日开盘买，持有 20 天 | 确认失败（显著为负） | 每笔超出随手进场 −0.65%（t = −4.42）；训练段 / 验证段 t −3.51 / −2.81 | [详情](reports/Q04_insider_buy.md) |
| 130 | Q05 | 大额减持完成后买入：股东减持占流通股 ≥ 1% 的公告，次日开盘买，持有 20 天 | 确认失败（显著为负） | 每笔超出随手进场 −0.43%（t = −2.85）；训练段 / 验证段 t −3.38 / −0.62 | [详情](reports/Q05_big_sell_done.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)；登记和代码在 `r17/`（引擎沿用前几轮）
- 日线约 570 MB，不随仓库转发；其余数据从东方财富数据中心（akshare 用的同一个接口）下载。`py verify.py` 第一次运行时自动下载

```bash
git clone https://github.com/runningshark/.
cd .
pip install numpy pandas
py verify.py
```

不构成任何投资建议。
