# my-skills

新しい開発プロジェクトに、Codex用の短い共通指示と5つのスキルを持ち込むテンプレートです。

## プロジェクトを作る

`my-skills` で次を実行します。必要なものは Python 3.8 以降と Git です。

```sh
./new ../my-app
cd ../my-app
codex
```

`./new` は実行した場所を基準に作成先を解決します。別の場所からは `/path/to/my-skills/new ./my-app` と呼べます。デスクトップ版を使う場合は、作成先を開いて新しいセッションを始めてください。

- `template/` の中身を隠しファイルごと複製し、空の Git リポジトリを初期化します。ステージ、コミット、リモート設定は行いません。
- 既に存在するパスと、テンプレート内への作成は拒否します。
- `.git`、`.DS_Store`、`__pycache__` は除外します。それ以外は複製するため、秘密情報を含む `.env` などは原本に置かないでください。
- この README、`new`、`tools/` はコピー先に入りません。原本の変更は次回の新規作成から反映されます。

## 最初の依頼例

| スキル | Codexへの入力例 |
| --- | --- |
| `$brainstorm` | `$brainstorm 読書記録アプリを週末に作りたい。初版の機能を一緒に絞ろう。` |
| `$implement` | `$implement 本のタイトルと読了日を保存したい。空のタイトルは拒否して。` |
| `$debug` | `$debug 再起動すると読了日が1日ずれる。原因を調べて修正して。` |
| `$review` | `$review 今回の差分を確認して。既存の記録を読めなくなるケースが特に気になる。` |
| `$commit` | `$commit 今回の変更を目的ごとに分けて英語でコミットして。` |

ブレストだけの依頼ではファイルを変更せず、同じ軸で案を比較し、推し案と判断が変わる条件を示して質問を1つ返します。実装まで頼む場合は、どこまで進めてよいかも依頼文に含めます。

### 英語で小さくコミットする

[`$commit`](template/.agents/skills/commit/SKILL.md) はこのリポジトリと複製先の両方で、変更を伴う作業が完了するたびに自動で使われます。対象はその作業で変更した箇所だけです。「コミットしないで」と指定すれば、変更を未コミットのまま残します。件名は英語の命令形で書き、必要な本文も英語にします。分割案だけを頼むと、ステージやコミットは行いません。

[原本](AGENTS.md)と[複製先](template/AGENTS.md)の指示に従い、Codexはコミットごとに現在のブランチをpushします。追跡先がなければ `origin` の同名ブランチを使います。リモートが未設定の場合やpushに失敗した場合は報告し、強制pushは行いません。ローカルだけで作業したい場合は「pushしないで」と指定してください。

1コミットにつき目的は1つです。同じファイルでも無関係な変更は差分ごとに分け、途中のコミットもビルドが通るように依存順に並べます。例えば、日付の修正とその回帰テストは一緒にし、独立した文言修正は別にします。

```text
Fix date shifts when reopening saved books
Clarify the empty library message
```

## B2の関数形式とCの短縮命令

Codexが [各スキル](template/.agents/skills) の本文を直接読みます。コンパイルやランタイムは不要です。[AGENTS.md](template/AGENTS.md) に編集条件と検証の共通ルールをまとめています。

[不具合修正](template/.agents/skills/debug/SKILL.md) の例です。

```text
seq(expected,actual,minRepro)
when(reproduced,firstDiff,testCause)
when(noRepro,trace,flagUncertainty)
when(fixRequested,red,fixCause,green,nearbyTests)
out(evidence,cause,gaps)
```

上から順に読みます。調査だけの依頼では修正行を実行しません。再現できない場合は証拠をたどり、不確実な点を明示します。

| 命令 | 意味 |
| --- | --- |
| `seq(A,B)` | 左から順に実行する |
| `when(X,A,B)` | Xが成立した場合だけAとBを順に実行する。引数は可変長 |
| `pushPerAGENTS` | `AGENTS.md` に従ってpushする |
| `unless(any(X,Y),A)` | XとYのどちらにも該当しないときだけAを実行する |
| `each(unit,A,B)` | 分割した単位ごとにAとBを順に実行する |
| `out(A,B)` | AとBを報告する |
| `test(criteria,edge)` | 受け入れ条件と境界ケースを検証する |
| `minRepro` / `firstDiff` | 最小再現手順 / 期待と実際が最初に分岐する箇所 |
| `red,fixCause,green,nearbyTests` | 回帰テストの失敗を確認し、原因を修正して同じテストと周辺テストを実行する |
| `patch(min,compat)` | 互換性を保つ最小限の変更を加える |
| `switchIf` / `ask(1,key)` | 推し案が変わる条件 / 重要な質問を1つだけ返す |

1行に1つの呼び出しを書きます。空白を入れず、引数には英数字の短い名前、整数、入れ子の呼び出しを使います。命令名には意味を推測できる短い動詞や略語を選びます。

## 原本のスキルを圧縮する

このリポジトリを開き、例えば `$compact debug をさらに短縮できるか比較して` と依頼します。[$compact](.agents/skills/compact/SKILL.md) は原本の編集用スキルです。複製先には含めません。比較だけの依頼ならファイルを変更しません。

プロジェクト固有のテストコマンドや設計上の制約は、コピー先の `AGENTS.md` に追記できます。新しい共通スキルは原本の `template/.agents/skills/<名前>/SKILL.md` に追加し、冒頭の `name` をディレクトリ名に合わせ、`description` で使いどころを区別します。

Codex公式ガイドの [スキルの配置](https://developers.openai.com/codex/skills/) と [AGENTS.mdの読み込み順](https://developers.openai.com/codex/guides/agents-md/) も参照できます。

## 実際のLLMで圧縮前後を比較する

[評価ガイド](EVALUATION.md) の手順で、Codexに同じ課題を散文版とDSL版で解かせます。リモートのない一時リポジトリを毎回作成し、ファイル、Git履歴、回答の変化を採点します。

```sh
python3 tools/evaluate.py                      # 実行計画のみ
python3 tools/evaluate.py --run --case diagnose # 1課題を両方式で実行
python3 tools/evaluate.py --run                 # 全7課題、14回のモデル呼び出し
```

`--run` はCodexの利用枠を消費します。結果は `eval-results/` のMarkdownとJSONに保存します。実際の圧縮前の原稿を使うには `--baseline` で保存済みのテンプレートを指定します。

## 検証と計測

```sh
python3 tools/check_dsl.py
python3 tools/test_new.py
python3 tools/test_evaluate.py
uv run --no-project --with tiktoken python tools/measure.py
```

`check_dsl.py` は括弧や引数などの構文を確認します。未知の命令や意味の取り違えは検出しません。

計測だけに `tiktoken` を使います。比較対象は [比較用の原稿](tools/prompts.py) の `PLAIN` に記載した英語の散文です。どちらも同じYAMLヘッダーを使います。散文版では読み取り専用の指示を個別スキルに、DSL版では共通指示に含めています。スキル追加や仕様変更時には比較用の文章も更新してください。

| 計測範囲（o200k_base） | 散文 | DSL |
| --- | ---: | ---: |
| AGENTS.md と全 SKILL.md | 455 | 403 |
| 共通部分とブレスト本文 | 199 | 195 |
| 共通部分と実装本文 | 197 | 195 |
| 共通部分と不具合修正本文 | 221 | 215 |
| 共通部分とレビュー本文 | 204 | 200 |
| 共通部分とコミット本文 | 258 | 246 |

共通部分は各方式の `AGENTS.md` と全5件のYAMLヘッダーです。全ファイルで散文比11.4%減です。UI用メタデータ、Codex側の整形、会話やツール出力は含みません。実際のセッションでの課金量や応答品質は、この表からは分かりません。
