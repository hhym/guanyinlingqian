# 字段说明

一部签谱一个 JSON，放在 `data/series/`；出处集中在 `data/sources.json`。`tools/build.py` 把两者内联进 `index.html`。

## 签谱

```json
{
  "schema": "bixia-lingqian/series@1",
  "order": 1,
  "id": "guanyin-liutong-100",
  "title": "觀音靈簽",
  "title_simplified": "观音灵签",
  "short": "观音",
  "deity": "觀世音菩薩",
  "site": "民間流通本",
  "edition": "觀音靈簽一百簽（非特定宮廟）",
  "seal": "觀音",
  "extent": { "total_signs": 100, "verified_entries": 100 },
  "entries": []
}
```

| 字段 | 说明 |
|---|---|
| `id` | 唯一标识 |
| `order` | 签谱排序，数字小的在前 |
| `title` / `title_simplified` | 谱名；缺简体时页面回退原文 |
| `short` | 签谱条短名 |
| `deity` / `deity_full` | 主神 |
| `site` / `edition` | 宫庙与版本 |
| `seal` | 左上角印章文字，取前两字 |
| `extent.total_signs` | 全谱签数 |
| `extent.note` | 残卷或缺项说明 |
| `unit` / `unit_simplified` | 计量单位，`签`（缺省）或 `卦`；影响按钮、计数、检索框文案 |
| `labels` / `labels_simplified` | 字段名改写，可含 `allusion_prefix`（缺省「典故：」，置空则直出）、`meaning`（缺省「诗意」）、`hexagram`（缺省「此卦」） |

## 签条

```json
{
  "no": 1,
  "no_label": "第一签",
  "grade": "上签",
  "palace": "子宫",
  "allusion": "钟离成道",
  "poem": ["天开地辟结良缘，", "日吉时良万事全。", "若得此签非小可，", "人行中正帝王宣。"],
  "meaning": "此卦盘古初开天地之象。诸事皆吉也。",
  "explanation": "急速兆速。年未值时。观音降笔。先报君知。",
  "intents": [{ "topic": "家宅", "reading": "祈福" }],
  "gist": "天地初开、时机正好……",
  "tip": "顺的时候更要守正道。",
  "missing_fields": ["圣意"],
  "title_typo": "标题作「第十十签」，按签序订正为第100签",
  "source": "user-docx-guanyin"
}
```

| 字段 | 渲染位置 |
|---|---|
| `allusion` / `palace` | 题名下方一行；`allusion` 前默认冠「典故：」，可由 `labels.allusion_prefix` 置空（灵课一谱即用卦名） |
| `poem` | 签诗（竖排；句数 > 6 或单句 > 8 字时改横排） |
| `hexagram` | 「此卦」／「卦象」等（按 `labels.hexagram`） |
| `meaning` | 「诗意」／「断曰」（按 `labels.meaning`） |
| `explanation` | 「解曰」 |
| `intents` | 「圣意」表 |
| `gist` | 「白话大意」 |
| `tip` | 「提醒」 |
| `missing_fields` | 末尾提示「原书缺此项，此处不补写」 |
| `title_typo` | 末尾讹字说明 |
| `editorial_notes` | 「校记（N 条）」折叠块，逐条记底本原文与校改依据 |
| `collation_note` / `intents_note` | 文件级校勘说明，页面「出处」区展示 |

## 出处

```json
{ "type": "用户供稿", "citation": "…", "citation_simplified": "…", "note": "…", "url": "" }
```

## 新增一部签谱

1. 按上述结构写 `data/series/<id>.json`，`entries` 非空；
2. 在 `data/sources.json` 登记出处，`source` 字段填其键；
3. `python3 tools/build.py`（schema 不符或 entries 为空会报错退出）。

页面会自动出现签谱切换条；单部签谱时该条隐藏。