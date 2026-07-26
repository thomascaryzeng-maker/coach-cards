# coach-cards

一个 [Claude Code](https://claude.com/claude-code) skill：跟你聊一轮目标、伤病、时间和器械，
然后给你一份训练方案，和一个可以放进手机主屏的单文件网页。

不需要账号，不需要服务器，不需要装 app。网页就是一个 HTML 文件，离线可用。

## 你会得到什么

- **吃你约束条件的方案。** 肩不好、一周三练、家里一对哑铃加一把椅子——方案是照着这些条件搭的，
  不是拿模板改的。
- **能在器械前用的动作卡。** 每个动作写清楚做多少、做对了是什么感觉、出现什么信号就该停。
- **40 / 60 / 90 三档筛选。** 进健身房时选一次，页面直接隐藏超出的动作，中途不用再做判断。
  40 档是一次完整的训练，不是残缺版。
- **组间休息计时**，锁屏切后台也不会少算时间。
- **重量记录**：同一重量连续两次做满，页面提醒你加重。数据存在浏览器里，可导出 JSON，
  不上传任何地方。

## 安装

```bash
git clone https://github.com/YOUR_USERNAME/coach-cards.git ~/.claude/skills/coach-cards
```

需要 Python 3.9+ 和 PyYAML（`pip3 install pyyaml`；macOS 自带的 Python 已经有了）。

## 怎么用

在 Claude Code 里直接说：

> 帮我做一份训练方案，家里有哑铃，一周四练，每次 45 分钟左右。

它会分批问你目标、训练史、伤病、时间和器械——每批最多四个问题，不是甩给你一张问卷——
然后生成 `profile.yaml`、`plan.yaml` 和 `build/coach.html`。

用手机打开那个 HTML，添加到主屏即可。想要一个真正的网址，跑 `bash scripts/publish.sh`
发布到 GitHub Pages。

之后要改（「这个重量已经太轻了」「健身房关了」「膝盖有点不舒服」）就改方案重新生成。
页面会更新，你的训练记录不会丢。

## 它是怎么串起来的

```
访谈  ->  profile.yaml  ->  plan.yaml  ->  build/coach.html
          你是谁           你练什么       你带进健身房的
```

`plan.yaml` 是唯一事实源。HTML 是产物，改了也没用——下次生成就覆盖掉了。

真正干活的是 `scripts/lint.py`：方案违反自己的规则就不让生成。每个肌群每周至少练两次、
周组数落在合理区间、动作顺序从热身到核心收尾（最多允许一条显式声明的例外）、
40 档必须能独立成课、伤病禁忌零命中。模型负责出方案，机器负责算账。

## 安全边界

访谈里有五个筛查问题——胸痛、眩晕、近期急性伤、夜间痛、医嘱禁运动。任何一项命中就停止，
建议你去找专业人士。这不是免责声明，是实际行为：命中之后不会生成任何方案。

这是通用健身信息，不是医疗建议、不是诊断、不是康复处方。伤病信息只用来
**规避、替换和限制**动作，不用来治疗任何东西。

## 素材

仓库里没有任何图片或动图。动作卡默认给 YouTube 搜索链接。
需要动图可以用 `scripts/fetch_media.py` 拉到本地——版权属于
[Gym visual](https://gymvisual.com/)，不可再分发，详见
[references/media.md](references/media.md)。

## 参与贡献

动作库是 `library/exercises/` 下的中英双语 YAML。先读
[references/exercise-authoring.md](references/exercise-authoring.md)——
「红旗」的标准（你会注意到什么 + 你该怎么做）才是动作卡比一张动作清单值钱的地方。

```bash
bash tests/acceptance.sh   # lint、fixture、构建，以及泄漏检查
```

MIT 协议。
