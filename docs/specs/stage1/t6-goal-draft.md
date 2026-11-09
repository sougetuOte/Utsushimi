> **これは下書きの控えである。**2026-10-09 に起草し、主人の承認を受けていない T6 の `goal.md` を、2026-11-10 の並べ替え（`tasks.md`）で T6 の順番が後ろへ移ったため、ここへ移した。
> T6 を始めるときは、これを材料に面接（G0）をやり直す。基準コミットと、前のフェーズの締めを確かめる行（V9）は、その時点の物に書き直す。
> **消滅条件**：T6 の G0 が承認されたら消す。

# goal.md — 段1 T6「主人について・関係の変化・点検」

**状態：主人の承認待ち（2026-10-09 起草）**
種別：feature（G0 あり）。材料は `docs/specs/stage1/`（tasks の T6 と共通の完了条件、design §2・§3・§4.2 の 2〜6・§4.4・§4.5・§5 の保護指定4・§7）、`docs/lessons.md` の Bug-2・L-1・L-5・B-10、ADR 0003・0004。モデルは Opus 5.5（D8）。
基準コミット（着手前）= `0c36871`。前身 = `C:\work5\Kage-Shiki`（以下 `K/`）。

範囲：根っこ以外が歴史で変わる入口を、T5 までの本体に足す。中身は `tasks.md` の T6 の記述どおりで、
主人についての更新判断と履歴（BH-18）、「自分について…」の小窓（BH-20）、関係の変化の提案と承認・見送り（BH-22・BH-19）、人格のぶれの定期点検（BH-23）の4つを、
返事の後に裏で動かし（design §4.2 の 6）、記録した物を次の返事の文脈に入れる（design §4.2 の 2 の 3 と 5）。

design が決めていない所は、次のとおりにする。

- **裏の仕事**：返事を `utterances` に足した後、主人について・関係の変化・点検の3つを、1つの仕事（asyncio のタスク）で順に行う（API を同時に3つ叩かない）。
  主人の入力では取り消さない（自律のふるまいではなく返事の後始末であり、取り消すと記録が落ちる）。終了処理では取り消す（発言は残っているので、失うのは判定だけ）。
  走っている最中に次の入力が来ても、次の返事はそれを待たない。次の返事の裏の仕事は別のタスクになり、同時に走ってよい。
- **主人について**（design §4.4）：主人の最後の発言1つを対象に、構造化出力（項目・値・根拠の発言）を低い effort で求める。項目名は自由文（例「好きな飲み物」）。
  同じ項目名があれば、古い値を `master_facts_history` に移してから上書きする。値が同じなら何もしない。消す口は作らない。
  表は `master_facts`（項目・値・出どころ＝conversation／master・根拠の発言の番号・更新時刻）と `master_facts_history`（項目・古い値・古い出どころ・古い更新時刻・置き換えた時刻）。
- **「自分について…」の小窓**：トレイのメニューに足す。項目と値の一覧、項目と値の入力行、「足す／直す」の押しボタン。一覧の行を選ぶと入力行に写る。出どころは master。
  会話の記録と日記を書き換える操作は置かない（T1 から無い。`memory` に `utterances`・`diaries` を書き換える口も無い）。
- **関係の変化**（design §4.5）：その日の提案（保留・承認・見送りのどれでも）が無いときだけ、低い effort で候補を1つ求める（多くても1日1件）。種類は感情の傾向・新しい口癖・習慣で、呼び方（C3）は対象から外す（BH-39 は主人の判断待ち）。
  候補は `trend_proposals` に保留で足し、欄の下に帯（本文と「承認」「見送る」）で出す。承認で `trends` に足して帯を消し、見送るで状態を見送りにして帯を消す。
  保留のまま終了したら、次の起動で帯を出し直す。表は `trend_proposals`（日付・本文・状態＝pending／approved／dismissed・作った時刻・決めた時刻）と `trends`（提案の番号・本文・承認した時刻）。
- **文脈の 3**：`master_facts` の全件と `trends` の全件（承認した順）を、固定の指示と人格の後、記憶の前に入れる。削らない（design §4.2 の 3。上限の計算では固定の側に数える）。
- **点検**（BH-23）：起動ごとに主人の発言（`send`）を数え、`config.toml` の `[inspection] interval`（既定 15）に達するたびに、その間の会話と根っこ・口調の見本を渡して、
  ぶれの有無と直しの指示を低い effort で求める。ぶれありなら、点検の後の最初の返事1回だけ、文脈の 5 に直しの指示を入れる。点検の結果で人格のファイルを書かない。
- **偽物の呼び先**（`fake`）：主人についての判定は0件、関係の変化は固定の提案を1つ（その日の提案が無いとき）、点検は必ず「ぶれあり」と固定の直しの指示を返す。
  承認・見送りの経路とぶれありの経路は偽物で決定的に確かめ、本物では判定が走ることと、主人についての記録（1）を確かめる。
- **ログ**：主人についての値はログに書く（design §7。`data/` の外には出ない）。提案と直しの指示の本文はログに書かず、DB で見る。

## 完了条件

1. 主人について（BH-18）：実起動して「好きな飲み物はコーヒー」「今日は眠い」と言うと、前者だけが `master_facts` に入り、後者は入らなかった。後で「やっぱり紅茶が好き」と言うと、
   同じ項目の値が紅茶に変わり、`master_facts_history` にコーヒーの行が残っていた。記録の後の返事の文脈に主人についてが入っていた（ログ）。
2. 自分について（BH-20）：実起動してトレイの「自分について…」の小窓から項目を足し、同じ項目を直せ、出どころが master で、直した方は履歴に残った。
   会話の記録と日記を書き換える操作は画面のどこにも無く、`memory` にも `utterances`・`diaries` を書き換える口が無い。
3. 関係の変化（BH-22・BH-19）：実起動して、関係の変化の提案が欄に「承認／見送る」つきで出た。「見送る」では `trends` に何も加わらず、「承認」では `trends` に1件加わり、次の返事の文脈に入っていた（ログ）。
   保留のまま終了して起動し直すと、帯が出し直された。終了後、人格のファイル（`core.md`・`style.md`）のハッシュが `persona_seal` と同じだった。
4. 点検（BH-23）：実起動して点検の間隔を超えて話すと、ログに点検の実行と結果が1回記録された。ぶれありのとき、次の返事の文脈に直しの指示が入っていた（ログ）。
5. 裏が返事を待たせない（Bug-2・L-1）：実起動して3往復以上対話し、裏の仕事が走っている最中に次の入力をして、その返事が待たされずに返り、ログに `ERROR` が1件も無かった。
6. 手順書（B-10・共通）：`docs/smoke-test.md` に 1〜5 の確かめ方がある。その全項目と、文脈の組み方とトレイのメニューが変わったことで通し直す S-2・S-4・S-6・S-10・S-15・S-22・S-23・S-26・S-30 を、
   T6 の本体で実起動して通した日付と結果が報告に書かれている。
7. 目視（L-5・共通）：`src/utsushimi/ui.py` を変えるので、小窓と帯を実起動して目で確かめ、はみ出し・重なり・操作できない部分が無かったことが報告に書かれ、スクリーンショットがある。
8. 秘密が漏れない：API キーがコミットにもログにも出ていない。人格のファイルと `data/` がコミットに無い。
9. 前のフェーズの締めの主張が事実と合っている：検収を通っていない `0c36871`（T5 の締め）が書いた主張が、それが指す場所の事実と合っている。

### ログの語（検収はこの語で数える）

T1〜T5 の語はそのまま使う。足すのは次の語。

| 出来事 | 語 |
|---|---|
| 裏の仕事の始まりと終わり | `after begin kind=<fact\|proposal\|inspect> id=<返事の番号>`／`after done kind=<同> ms=<n>`／終了で取り消したとき `after cancelled kind=<同>` |
| 主人についての判定 | `fact judged id=<主人の発言の番号> n=<件数>`。書いたとき `fact set key=<項目> old=<旧か -> new=<新> source=<conversation\|master>`。同じ値 `fact same key=<項目>` |
| 関係の変化 | `proposal skipped reason=today_exists`／`proposal none id=<返事の番号>`／`proposal created id=<提案の番号>`／`proposal approved id=<提案の番号> trend=<傾向の番号>`／`proposal dismissed id=<提案の番号>`／起動で出し直した `proposal pending id=<提案の番号>` |
| 点検 | `inspect run n=<数えた発言> drift=<yes\|no>`。直しを入れた返事で `inspect fix applied id=<主人の発言の番号>` |
| 文脈 | 既存の `context kind=…` の行に `facts=<件数> trends=<件数> fix=<0\|1>` を足す |

## 検証方法

検収役が見る。採点範囲は本フェーズの成果コミット（本フェーズの G0 コミットより後で、報告に列挙したもの）に限る。
実起動の証拠は git の外にある：確かめの置き場 `data/smoke/t6/<名前>/`（`UTSUSHIMI_DATA` で渡す。D14）の `logs/utsushimi.log` と `utsushimi.db`、報告とスクリーンショット（`data/smoke/t6/`）。
報告に、各完了条件を確かめた起動のプロセス番号・時刻・置き場・呼び先（anthropic／fake）を書く。検収役はその番号でログを引き、DB を読み取り専用で開いて突き合わせる。確かめで作るキャラは使い捨てなので、報告に会話の中身を写してよい。

| # | 完了条件 | 確かめ方 |
|---|---|---|
| V1 | 1 | 報告の起動（呼び先 anthropic）のログに、「コーヒー」の `send id=<a>` の後に `fact judged id=<a> n=1` と `fact set key=<項目> old=- new=コーヒー source=conversation`、「眠い」の `send id=<b>` の後に `fact judged id=<b> n=0` があり、`fact set` がその間に無い。「紅茶」の `send id=<c>` の後に `fact set key=<同じ項目> old=コーヒー new=紅茶 source=conversation`。その置き場の DB で、`master_facts` にその項目が1行（値が紅茶）、`master_facts_history` にその項目の行が1行（古い値がコーヒー）。`fact set` より後の `context kind=reply` の行の `facts=` が 1 以上 |
| V2 | 2 | 報告の小窓の起動のログに `fact set key=<項目> old=- new=<値> source=master` と、同じ項目の `fact set … old=<値> new=<別の値> source=master` がある。DB の `master_facts` のその項目の出どころが master で、`master_facts_history` にその項目の行が1行。`src/utsushimi/memory.py` に `utterances`・`diaries` を `UPDATE`／`DELETE` する文が無く、`src/utsushimi/ui.py` でやり取りの欄が読み取り専用で、`utterances`・`diaries` に触れる操作が無い（検収役がコードを読む）。小窓のスクリーンショットが `data/smoke/t6/` にある |
| V3 | 3 | 報告の2つの起動（呼び先 fake。見送りの起動と承認の起動）のログに、それぞれ `proposal created id=<p>` があり、見送りの起動に `proposal dismissed id=<p>`、承認の起動に `proposal approved id=<p> trend=<t>`。承認の `proposal approved` より後の `context kind=reply` の行の `trends=` が 1 以上。見送りの起動の DB で `trends` が0行、承認の起動の DB で `trends` が1行（本文が提案と同じ）。報告の出し直しの起動のログに `proposal pending id=` があり、その起動の DB でその提案の状態が pending。承認の置き場で、`persona/core.md`・`style.md` の SHA-256 が `persona_seal` の最後の行と同じ（検収役が計算する）。呼び先 anthropic の起動（V1 か V5）のログに `proposal none` か `proposal created` か `proposal skipped` が1行以上 |
| V4 | 4 | 報告の点検の起動（呼び先 anthropic）のログに、`send id=` が間隔（その置き場の `config.toml` の `[inspection] interval`）の数だけ出た後に `inspect run n=<間隔> drift=<yes\|no>` が1行。報告のぶれありの起動（呼び先 fake）のログに `inspect run … drift=yes` の後、次の `send id=<d>` に続いて `inspect fix applied id=<d>` と、その返事の `context kind=reply … fix=1` があり、さらに次の返事の `context` 行は `fix=0` |
| V5 | 5 | 報告の起動（呼び先 anthropic）のログに `send id=` と `reply id=` が3組以上あり、そのうち1組以上で、`send id=` の時刻が、直前の返事の `after begin kind=` と対応する `after done kind=` の時刻の間にある。その `send` に `reply id=` が続き、`send` から `reply` までの秒数が、同じ起動の他の往復と比べて裏の仕事の分だけ長くなっていない（報告に秒数の表がある）。報告の置き場のすべてのログに `ERROR` が0行 |
| V6 | 6 | `docs/smoke-test.md` に T6 の項目（1〜5 にあたるもの）がある。報告に、S-2・S-4・S-6・S-10・S-15・S-22・S-23・S-26・S-30 と T6 の全項目の実施日と結果（可／不可）がある |
| V7 | 7 | `data/smoke/t6/` に小窓と帯のスクリーンショットが1枚以上ずつあり（検収役が画像を見る）、報告に目視の結果がある |
| V8 | 8 | `git log -p 0c36871..<最後の成果コミット>` を `grep -E 'sk-ant-[A-Za-z0-9]'` で見て0件。報告の置き場のすべての `logs/utsushimi.log` に `sk-ant` が0件。成果コミットに `.env`・`data/`・`.venv/` のパスが無い |
| V9 | 9 | `git diff 0c36871^ 0c36871 --stat` が `SESSION_STATE.md` と `docs/specs/stage1/tasks.md` だけ。`git show 0c36871:docs/specs/stage1/tasks.md` で T5 が `[x]`、T6 が `[ ]`。`git show 0c36871:<パス> \| wc -l` が、`0c36871` の `SESSION_STATE.md` の「読む順序」の数と合う：`goal.md` 112、`docs/smoke-test.md` 262、`docs/concept.md` 681、`docs/behaviors.md` 140、`docs/lessons.md` 236、`docs/specs/stage1/` の requirements 96・design 214・tasks 87、`docs/research/2026-09-23-phase1-spike.md` 88、`docs/research/2026-09-23-overview-tools.md` 65。`0c36871` の `src/utsushimi/` の `.py` が8本で、行数の和が 1800〜1840。セッションの記録 `C:\Users\metral\.claude\projects\D--work8-Utsushimi\6aa8ac01-1d50-4a53-ba07-bc08267bb0cc.jsonl` のうち、`type` が `user` で `isSidechain` が false の行の、主人が打った本文（`tool_result` は除く）に「3つのことを承認します」があり、その時刻（UTC）が `0c36871` の時刻より前。同じフォルダの `subagents/*.meta.json` のうち、`agentType` が `seneschal:columba` で `description` が `T5「終わる」の検収` のものが1つだけで、その記録の判定が PASS で V1〜V16 がすべて PASS |
| V10 | 範囲 | `git diff --name-only <本フェーズの G0 コミット>..<最後の成果コミット>` が、`src/`・`docs/smoke-test.md`・`README.md`・`config.default.toml` の下だけ（`goal.md` の訂正節を足したときは `goal.md` も可） |
| V11 | やらないこと | 前身に書き込んでいない：`git -C C:\work5\Kage-Shiki rev-parse --short HEAD` が `39b030f`。成果コミットの `src/utsushimi/persona.py` の書く口が `seal` だけで、`core.py` から `core.md`・`style.md` へ書く文が無い（検収役がコードを読む） |
| V12 | 品質 | 成果の Markdown に制御文字 `[\x00-\x08\x0b\x0c\x0e-\x1f]` が無い |

時間で壊れないように、証拠は足すだけの物（ログ・`utterances`・`master_facts_history`・`trend_proposals`・`trends`・`persona_seal`）、確かめの置き場に残した物、報告に書き写した値で見る。

## G1 の事前承認（この goal の承認に含む）

- `data/smoke/t6/` の下に確かめの置き場を作り、そこに手で書いた人格のファイルを置くこと。確かめの間、その置き場の `config.toml` を書き換えること。
- Anthropic API を実際に呼ぶこと（`.env` のキー、`claude-opus-5-5`）。呼び出しは目安150回以内（1往復で返事のほかに判定が最大3回入る）。web search は使わない。
- 偽物の確かめで、ダミーの `ANTHROPIC_API_KEY` を本アプリのプロセスにだけ渡して起動すること（主人の環境変数は変えない）。
- 確かめの間、合成入力で主人の PC のマウスとキーボードを動かすこと（主人に PC から離れてもらう）。スクリーンショットは本アプリの窓と小窓の範囲だけを撮る。
  本物の相棒（`data/`）が起動していたら、トレイを押す前に止まって主人に返す（トレイのアイコンの見分けがつかないため）。

## やらないこと

### このフェーズではやらない

- 突っつき・最前面・最初の文字までの秒数・長い返事の自動スクロール（T7）
- 呼び方（C3）を関係の変化で扱うこと（BH-39。主人の判断待ち）
- 主人が会話の記録・日記・主人についてを眺める画面（段2以降）。主人についての項目を消す口
- 提案の期限・再提案・1日2件以上。提案の種類（感情の傾向・口癖・習慣）を表の列で分けること（本文で持つ）
- 点検の結果で人格のファイルや口調の見本を直すこと。点検の間隔を発言数以外（時間）で決めること
- 1日に2回以上終了したときの日記の書き直し（SESSION_STATE の未決。主人の判断待ち）
- 本物の相棒を生むこと（主人が自分で生む）
- 自動テストを書くこと（完了は実起動で数える。確かめ用の使い捨てスクリプトはスクラッチに置き、コミットしない）
- `CLAUDE.md`・`SESSION_STATE.md`・`docs/specs/`・`docs/concept.md` の書き換え（`SESSION_STATE.md` と `tasks.md` の ☑ は検収後に別コミット）
- `data/smoke/t6/` をごみ箱へ移すこと（検収の後、主人の指示で）
- push（検収 PASS の後、主人の指示で）

### 起きてはならない

- 前身（`C:\work5\Kage-Shiki`）への書込。前身の `data/` と `.env` の読込（機構なし。検収でも見えない）
- 確かめの起動で `data/` の DB・人格・設定・ログに書くこと
- 核が `core.md`・`style.md` を書くこと（BH-19。書く口は `seal` だけ）。核が主人の承認なしに `trends` に足すこと（BH-22）
- API キー・`.env`・`data/`・`.venv/` のコミット。キーと人格・発言・日記・提案の本文をログに書くこと
- `data/` の下のファイルを消すこと（ごみ箱へ移すことも含む）
- `utterances`・`diaries`・`master_facts_history`・`trends` の行を書き換える・消すこと
- 主人に求めずに行うグローバル導入・処理系のインストール・Anthropic のアカウントや Console の設定の変更
- 承認後の `goal.md` の書き換え（誤りは訂正節で足す）
- 自分で検収を採点すること
- 成果コミットの amend・force push（検収の指摘は訂正コミットで直す）
