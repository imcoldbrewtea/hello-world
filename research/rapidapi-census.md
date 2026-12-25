# RapidAPI Hub 市場普查（實測，非推測）

資料來源：`https://rapidapi.com/robots.txt` 列出的真實 sitemap。
Hub 本身是 Next.js 客戶端渲染，直接抓 HTML **拿不到任何資料**（`"title"`、`"category"` 等 key 出現 0 次）——
所以改用 sitemap 才拿到可用樣本。抓取日期：2026-12-25。

## 樣本规模

| 量 | 實測值 |
| --- | --- |
| 獨立 API | **3,021** |
| 类别（category） | 49 |
| Collection（策展合輯） | 527 |
| 发布账号（publisher） | 2,287 |

## 决定性发现：没人真的在「批量铺货」

| 每账号 API 数 | 账号数 |
| --- | --- |
| 1 | **1,973** |
| 2 | 177 |
| 3 | 65 |
| 4 | 23 |
| 5-12 | 47 |
| 13+ | 4 |

**最大的账号只有 22 支 API。没有任何账号超过 100 支。**

Top publishers：`letscrape` 22、`evlar` 18、`veilleio` 18、`community` 18、`Glavier` 13。

→ 65% 的账号只有 1 支 API。市场上**没有赢家通吃的铺货者**，这与「AI agent 铺 100 支 API」的假设不符。

## 供给侧主题（slug 关键词命中数）

| 主题 | 命中 |
| --- | --- |
| ai | 186 |
| scrape / scraper | 197 |
| ip | 116 |
| crypto | 39 |
| email | 36 |
| geo | 33 |
| news | 31 |
| text | 30 |
| pdf | 29 |
| image | 27 |

## 需求侧讯号（527 个 collection 命名）

| 命名模式 | 数量 |
| --- | --- |
| `X alternatives` | 16 |
| `best X` | 13 |
| `top X` | 10 |
| `free X` | 5 |

Collection 实例：`dark-sky-alternatives`、`expedia-api-alternative`、`best-notes-apis`、`top-scraper-api-tools`。

→ 买家是**带着已知产品来找替代品**，不是逛类别。这解释了为何新 API 会沉底：
既有产品已经占住了「替代品」这个搜索入口。

## 这份普查测不到的事

Sitemap 只暴露**供给与拥挤度**，不暴露每支 API 的收入或订阅数。
所以「哪类最赚」无法从这份数据排序 —— 只能说「哪类供给最多、哪里还有空位」。

例如：**OCR 只有 1 支**、pdf 29 支、`convert` 16 支。
发票抽取这种确定性产出在供给侧几乎是空的 —— 但这可能是机会，也可能是需求不足，两者这份数据分不出来。
