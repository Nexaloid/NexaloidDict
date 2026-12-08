# NexaloidDict

Nexaloid 分词所用的词典：权威来源、编译成的格式，以及各语言绑定实际消费的发布产物。

[English](README.md) · **中文**

## 为什么单独建这个仓库

构建产物 `nexaloid.nxdict` 有 78 MB。它原先和源码一起提交在 `Nexaloid` 里，于是每次改词典
都会往那个仓库的历史里再塞一个 78 MB 的 blob，每次 clone 都要付这个代价——一个代码只有
几 MB 的仓库，历史却有 183 MB。

构建产物是**派生的**：可以从 `dict/` 里的源码复现，而且只在构建期需要，不需要进版本控制。
所以它搬到这里当发布产物：源码进 git，二进制放在 `releases/` 和每个词典版本的 GitHub
Release 里。

## 目录

| 路径 | 内容 |
|---|---|
| `dict/nexaloid.tsv` | 词典本体：词、分数、词性 |
| `dict/overlay.tsv` | 人工维护的修正，最后应用 |
| `dict/demote.tsv` | 在 overlay 之前先降分的基础词 |
| `dict/generated/traditional.generated.tsv` | 生成的繁体 overlay |
| `built/` | 构建输出，不入库 |
| `releases/<version>/` | 已发布词典的 manifest 与校验和 |
| `tools/` | 源码构建器与格式编译器 |
| `tests/` | 格式与拒绝用例测试 |
| `docs/format.md` | NXDICT3 布局，含声明的折叠方式 |

## 构建

```console
python tools/dict_builder.py            # 从 overlay 重新生成 dict/nexaloid.tsv
python tools/nxdict_builder.py dict/nexaloid.tsv built/nexaloid.nxdict
python tools/verify_dict.py built/nexaloid.nxdict
```

`dict_builder.py` 需要一份基础词表：传 `--jieba-dict`，或本机装有 `jieba`。

`tools/nxdict_builder.py` 是 `Nexaloid/tools/nxdict_builder.py` 的薄封装，通过 `NEXALOID_DIR`
或同级的 `Nexaloid/` 检出找到。写入器与加载它的运行时放在一起，这样头部、折叠声明和 trie
布局不会在两个仓库之间漂移。`tools/sync_to_checkout.py` 会拒绝拷贝「不是 NXDICT3，或折叠
方式与随包中文 profile 期望不符」的产物。

## 消费方怎么用它

Nexaloid 在构建期只需要一个文件：`nexaloid.nxdict`。查找顺序：

1. `NEXALOID_DATA_DIR` 或 `NEXALOID_DICT` 指向的目录或文件；
2. 检出里的 `data/dict/nexaloid.nxdict`（如果某次构建放在那里）；
3. 与锁定版本对应的已发布产物。

本仓库的 `tools/sync_to_checkout.py` 把已发布产物拷进 Nexaloid 检出，这正是本地构建想要的：

```console
python tools/sync_to_checkout.py --nexaloid ../Nexaloid
```

## 发布

发布在 <https://github.com/Nexaloid/NexaloidDict/releases>。每个 `dict-v<version>` 标签会在
CI 里构建词典、确认第二次构建产生同样的字节，然后附上产物、manifest 与 SHA-256：

```console
gh release download dict-v2026.1202.6 --repo Nexaloid/NexaloidDict
```

`https://github.com/Nexaloid/NexaloidDict/releases/latest/download/nexaloid.nxdict`
始终指向最新产物。

## 版本

词典版本与其它包一样按日期编号（`2026.1202.6`），并与核心版本相互独立：改一个词条不需要
发代码版本，发代码版本也不要求词典变动。`releases/<version>/manifest.json` 记录版本、条目数
与状态数，以及绑定将要加载的产物的 SHA-256。

## 许可

`dict/` 沿用其来源的许可条款，见 `dict/NOTICE.md`。工具链为 Apache-2.0，与项目其余部分一致。
