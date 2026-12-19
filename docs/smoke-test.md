# 実起動の手順書（smoke test）

**段1の各タスクで足したふるまいを、実起動した本体で1つずつ起こして確かめる手順。**タスクごとに足していき、T8 で全項目を同じ版で通す（`docs/lessons.md` の B-10・B-11、`docs/specs/stage1/design.md` §8）。
自動の試験の結果は数えない。結果（日付・可／不可・観察したこと）は各タスクの報告に書く。ここには手順だけを置く。

## 項目の表（要る物の印）

どの項目に何が要るかを、始める前にここで見る。項目を足すとき・手順を変えるときは、この表も同じコミットで直す。

- **トレイ**：トレイのアイコンかメニューを押す（主人が PC から離れていることを確かめてから行う）
- **本物のマウス**：ドラッグなど、合図（窓へのメッセージと UI オートメーション）で代えられない操作がある
- **本物の API**：呼び先 `anthropic` の返事の中身か使用量を見る
- **前の版**：今の版より前の本体を起動する
- **待ち**：操作の無い待ちが1分以上ある
- **主人**：判定か操作を主人がする
- **目視**：画像か画面を見て判定する

| 項目 | 確かめること | トレイ | 本物のマウス | 本物の API | 前の版 | 待ち | 主人 | 目視 | 備考 |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|
| S-1 | 起動 |  |  |  |  |  |  | ○ |  |
| S-2 | 話す |  |  |  |  |  |  | ○ |  |
| S-3 | 強制終了でも残る |  |  |  |  |  |  | ○ |  |
| S-4 | トレイと終了 | ○ |  |  |  |  |  | ○ |  |
| S-5 | 窓を動かす |  | ○ |  |  |  |  | ○ |  |
| S-6 | 固めた人格で話す |  |  | ○ |  |  |  |  |  |
| S-7 | 人格のファイルが壊れている |  |  |  |  |  |  | ○ |  |
| S-8 | 手で変えたら気づく |  |  |  |  |  |  | ○ |  |
| S-9 | 時刻を知っている |  |  | ○ |  | ○ | ○ | ○ | 時間帯を替えて2回起動する |
| S-10 | キャッシュが効く |  |  | ○ |  |  |  |  | S-6 のログを見る |
| S-11 | 人格が無ければキャラ作りから |  |  |  |  |  |  | ○ |  |
| S-12 | 候補を選び、試し、戻り、作り直し、確定する |  |  |  |  |  |  | ○ |  |
| S-13 | 同じキーワードから別のキャラ |  |  | ○ |  |  |  |  | web search を使う |
| S-14 | 連想の数を変える |  |  |  |  |  |  |  |  |
| S-15 | 偽物の呼び先で、ゆらぎを止める |  |  |  |  |  |  |  |  |
| S-16 | 既存イメージで書いた所が残る |  |  | ○ |  |  |  |  | web search を使う |
| S-17 | 固めた人格のファイルが無いとき |  |  |  |  |  |  | ○ |  |
| S-18 | 閉じたら終わる・失敗したら戻る |  |  |  |  |  |  | ○ | 2 は、ダミーのキーで呼び先 `anthropic` を呼ぶ |
| S-19 | 確かめのデータが分かれる |  |  |  |  |  |  |  |  |
| S-20 | 昔の話を引く |  |  | ○ |  | ○ |  |  |  |
| S-21 | 日記が3つの時にできる |  |  |  |  | ○ |  |  |  |
| S-22 | 文脈の上限と削る順 |  |  |  |  |  |  |  | 前の日の日記がある置き場が要る（S-20 の置き場でよい） |
| S-23 | 入力で行動予定が引く |  |  |  |  | ○ |  |  | 呼び先は `anthropic`（偽物の日記はすぐ書き終わり、途中で送れない） |
| S-24 | 前からある DB で動く |  |  |  | ○ |  |  |  | T3 の本体 |
| S-25 | 起動したまま置いても消えない |  |  |  |  | ○ |  |  | 2時間以上 |
| S-26 | トレイから1回だけ | ○ |  |  |  |  |  |  |  |
| S-27 | 全経路で1回だけ | ○ |  |  |  |  | ○ | ○ | 主人がサインアウトかシャットダウンをする |
| S-28 | 続けざまの終了 | ○ |  |  |  |  |  |  |  |
| S-29 | 同じ日に2回 |  |  |  |  |  |  |  |  |
| S-30 | 続きから始まる |  |  | ○ |  |  |  |  |  |
| S-31 | 2重起動を防ぐ |  |  |  |  |  |  | ○ |  |
| S-32 | 起動で写す |  |  |  |  |  |  |  |  |
| S-33 | 写しから戻す（手で） |  |  |  |  |  |  | ○ |  |
| S-34 | 日付またぎで写す |  |  |  |  | ○ |  |  |  |
| S-35 | 取らない場合 |  |  |  |  |  |  |  |  |
| S-36 | 残す数 |  |  |  |  |  |  |  |  |
| S-37 | 取れなかったら知らせる |  |  |  |  |  |  | ○ |  |
| S-38 | 作り直す | ○ |  |  |  |  |  | ○ |  |
| S-39 | 棚から戻す | ○ |  |  |  |  |  | ○ | S-38 の続き |
| S-40 | 繰り返しても変わらない | ○ |  |  |  |  |  |  | S-39 の続き |
| S-41 | 写しから戻す（画面から） | ○ |  |  |  |  |  | ○ |  |
| S-42 | キャラ作りの画面から戻す | ○ |  |  |  |  |  | ○ |  |
| S-43 | 失敗したらやめる | ○ |  |  |  |  |  | ○ |  |
| S-44 | 写しに棚が入る |  |  |  |  |  |  |  |  |
| S-45 | 版が上がると知らせる |  |  | ○ | ○ |  |  | ○ |  |
| S-46 | 同じ版では知らせない |  |  |  |  |  |  |  | S-45 の続き |
| S-47 | 根っこに書かない |  |  |  |  |  |  |  | S-45 の前と後で見る |
| S-48 | 戻したキャラにも知らせる | ○ |  |  | ○ |  |  | ○ | 前の版の本体でしまった棚が要る |
| S-49 | 版の正本 |  |  |  | ○ |  |  |  | 2 は S-38 の棚を見る。3 は前の版の本体で作った置き場が要る（S-45 の 1 で作った物の写しでよい） |
| S-50 | 縁を突っつく |  |  | ○ |  |  |  | ○ |  |
| S-51 | 突っつきと会話 |  |  |  |  | ○ |  | ○ | 1 の呼び先は `anthropic`（偽物の反応はすぐ終わり、途中で送れない） |
| S-52 | 最前面 | ○ |  |  |  |  |  | ○ |  |
| S-53 | 窓の位置を覚える |  |  |  |  |  |  | ○ |  |
| S-54 | 返事の速さ |  |  | ○ |  |  |  | ○ |  |
| S-55 | 長い返事を追う |  |  | ○ |  |  |  | ○ |  |
| S-56 | 自動で立ち上がる |  |  |  |  |  |  | ○ | 前面の窓を替えるので、主人が PC から離れている間に行う |
| S-57 | 主人のことを覚える |  |  | ○ |  |  |  |  |  |
| S-58 | 自分について… | ○ |  |  |  |  |  | ○ |  |
| S-59 | 変化を提案し、主人が決める |  |  |  |  |  |  | ○ |  |
| S-60 | 提案の中身 |  |  | ○ |  |  |  |  | 起動の前に、確かめ用の会話と日記を DB に足す |
| S-61 | 点検の間隔と直し |  |  |  |  |  |  |  |  |
| S-62 | 点検の中身 |  |  | ○ |  |  |  |  | 起動の前に、確かめ用の会話を DB に足す |
| S-63 | 裏の判定が待たせない |  |  | ○ |  |  |  |  | 偽物の判定はすぐ終わり、途中で送れない |
| S-64 | 入れ替えても混ざらない | ○ |  |  |  |  |  | ○ | S-38・S-39・S-43 と一緒に行う |

## 前提

- 起動は主人の起動方法で行う：スタートメニューの **Utsushimi**（`Utsushimi.lnk`）。開発用のコンソールからは起動しない。
- ログは `data/logs/utsushimi.log`（1行1出来事。各行に時刻・`pid=`・`thread=`）。発言は `data/utsushimi.db` の `utterances`。
  どちらも足されるだけなので、確かめた起動は `pid=` で引く。
- 本アプリのプロセスは `pythonw.exe`（ログの `pid=` は実体）。T5 から、コンソール無しの起動では、venv の起動器のジョブの外で本アプリが起動し直し（ログ `detach child=<番号>`）、起動器と元のプロセスは終わるので、一覧には実体の1つだけが残る。コンソールからの起動は起動し直さず、起動器と実体の2つが並ぶ。
- データを分けて起動し直すとき（T3）は、本アプリを終えてから `data/utsushimi.db`（と `-wal`・`-shm`）と `data/persona/` を
  `data/smoke/t3/<名前>/` へ移す。ログは移さない（`pid=` で引ける）。消さない。
- 確かめ用の設定（T3）は `data/config.toml` に書き、終わったら元の中身に戻す。
  - 連想の数：`[creation]` の `associations = 3` など（既定5）
  - 偽物の呼び先：`[llm]` の `target = "fake"`。核の乱数の種は `[creation]` の `seed = 7` など（種を読むのは偽物のときだけ）
- API を呼ばないことや失敗を確かめる起動（T3）は、本アプリのプロセスにだけダミーの `ANTHROPIC_API_KEY` を渡す（PowerShell）：

  ```powershell
  $p = Start-Process .venv\Scripts\pythonw.exe -ArgumentList '-m','utsushimi' -WorkingDirectory . -PassThru -Environment @{ANTHROPIC_API_KEY='dummy'}
  ```
- T4 からは、確かめの起動に `UTSUSHIMI_DATA` で置き場を渡し、主人の相棒が住む `data/` に触らない。
  DB・人格・設定・ログはすべてその置き場の下に入る（ログは `<置き場>/logs/utsushimi.log`、起動のログに `data dir=env`）。
  確かめの人格は、置き場の `persona/` に手で書いた `core.md`・`style.md` を置き、起動して「この内容で固め直す」で固める（T2 の道）：

  ```powershell
  $p = Start-Process .venv\Scripts\pythonw.exe -ArgumentList '-m','utsushimi' -WorkingDirectory . -PassThru -Environment @{UTSUSHIMI_DATA="$PWD\data\smoke\t4\<名前>"}
  ```

- 確かめ用の設定（T4）は、置き場の `config.toml` に書く。
  - 1日の区切り：`[memory]` の `day_start = "14:05"` など（既定 `"00:00"`）。日付またぎは、これを数分先にして確かめる（Windows の時計は触らない）
  - 文脈の上限：`[context]` の `limit = 6000` など（既定 30000。文字数）
  - 点検の間隔（T6）：`[inspection]` の `interval = 3` など（既定 15。主人の発言の数）
- 待たずに日を替えるとき（T6）は、`day_start = "23:59"` で起動して終え、`"00:00"` に替えて起動し直す（本体から見た日付が1日進む）。起動したまま日付をまたぐ項目（S-21 の3・S-23・S-34）には使えない。
- 判定の中身を見る置き場（T6）には、起動の前に、確かめ用の会話と日記を足しておく。本体の `memory` の口（`add_utterance`・`add_diary`・`add_proposal`）で足し、足した文を報告に書く。
- 起動を `.cmd` で包むときは、改行を CRLF にし、日本語を書かない。改行が LF だと `cmd` が `set UTSUSHIMI_DATA=...` の行を読み飛ばし、
  本アプリが `data/` で起動する（T5 で1回起きた）。包んだ `.cmd` は、本アプリを起動する前に `echo %UTSUSHIMI_DATA%` だけの写しで値が入ることを見る。
- コンソールから起動するとき（T5）は、新しいコンソールの窓で `python.exe`（`pythonw.exe` ではない）を使う：

  ```powershell
  Start-Process pwsh -ArgumentList '-NoExit','-NoProfile','-Command',"`$env:UTSUSHIMI_DATA='$PWD\data\smoke\t5\<名前>'; .\.venv\Scripts\python.exe -m utsushimi"
  ```

- T7 からは、`tools/smoke/` の道具で起動・操作・写しを回せる。確かめのスクリプト（項目ごとの手順）はこの道具を読み込んで書き、`data/smoke/<タスク>/` に置く。
  - `drive.py`：置き場を作る・起動する・ログを待つ・打って送る・縁を突っつく・窓を動かす・窓だけを写す。
    部品を名前を渡さずに種類だけで探すと、名前の付いていない部品（会話の入力行と欄）だけが当たる。「自分について…」の小窓の部品は、名前（「自分についての項目」「自分についての値」「覚えていることの一覧」）で指す
  - `uia.ps1`：窓の中の部品の UI オートメーション、`tray.ps1`：トレイのメニュー（本物のマウスを動かす）、`ctrlc.py`：コンソールへの Ctrl+C
- 手順に「終了する」とだけある所は、トレイの「終了」でも、コンソールから起動して Ctrl+C でもよい（ログの `via=` が `tray`・`console` になる）。

## 項目

### S-1 起動（T1。Bug-1）

1. スタートメニューから Utsushimi を開く。
2. 会話の窓が出て、コンソールの窓が出ないことを見る。
3. ログの `start` 行が `console=none` であることを見る。

### S-2 話す（T1。BH-01・Bug-2）

1. 入力欄に打って Enter（または「送信」）。これを3回、返事が来るのを待ってから繰り返す。
2. 3回とも返事が来て、欄に「あなた：…」と「Utsushimi：…」が順に並ぶことを見る。
3. ログに `send id=` と `reply id=` が交互に3組あり、どれも `thread=core` であること、その `pid=` の `ERROR` が0行であることを見る。

### S-3 強制終了でも残る（T1。BH-13）

1. 1往復話し、ログに `reply id=N` が出たら、すぐ `taskkill /F /PID <ログの pid>` で落とす。
2. もう一度 S-1 の方法で起動し、欄にその発言と返事が残っていることを見る。
3. ログの新しい `start` 行が `prev_shutdown=unclean` で、`loaded=` が、`utterances` の番号 N までにある種類 `dialogue` の発言の数以上であることを見る（キャラ作りのお試しの発言 `trial` は数えない）。

### S-4 トレイと終了（T1。BH-03・Bug-6）

1. 窓の「×」を押す → 窓が消え、トレイにアイコンが残る（ログ `hide via=close`）。Alt+F4 も同じ。
2. トレイのアイコンの右クリック →「表示」→ 窓が戻る（`show via=tray`）。アイコンの左クリックでも出し入れできる。
3. 右クリック →「隠す」→ 窓が消える（`hide via=tray`）。
4. 右クリック →「終了」→ 5秒以内に窓とトレイアイコンが消える。ログに `shutdown begin via=tray call=1` と `shutdown done` が1回ずつ。
5. `tasklist /FI "IMAGENAME eq pythonw.exe"` に本アプリが無いことを見る。
6. 次の起動の `start` 行が `prev_shutdown=clean` であることを見る。

### S-5 窓を動かす（T1。BH-02 の前半）

1. 窓の上の帯（「Utsushimi」の文字のあたり）を押したままドラッグ → 窓がついてくる。
2. タスクバーに本アプリのボタンが出ていないことを見る（入口はトレイだけ）。

### S-6 固めた人格で話す（T2。BH-24・BH-19・BH-01）

1. キャラ作り（S-11）で固めた人格か、手で置いて固めた人格（見出しは `## C1 名前` 〜 `## C11 …`、`## S1 日常会話` 〜 `## S7 沈黙破り`。S-8）を用意する。
2. 起動して、キャラの最初の挨拶が出るのを待ってから、10往復話す。
3. 返事10件に、括弧でくくったト書き（「（嬉しそうに）」の類）が1つも無いことを見る。`utterances` の返事の本文に `[（(][^）)]*[）)]` の当たりが0件。
4. 終了し、`Get-FileHash -Algorithm SHA256 data\persona\core.md, data\persona\style.md` の値が、`persona_seal` の最後の行とその起動の `persona ok`・`persona at_exit` の値と同じことを見る。

### S-7 人格のファイルが壊れている（T2。BH-25）

1. `core.md` から `## C1 名前` の見出しと中身を消す（先に写しを取っておく）。
2. 起動する → 会話の窓もトレイのアイコンも出ずに、「core.md の「C1」：見出しが無い」を知らせる小窓が出る。
3. 小窓の「Close」で閉じる → 数秒以内に `tasklist /FI "IMAGENAME eq pythonw.exe"` から本アプリが消える。
4. ログに `persona broken file=core.md heading=C1 reason=missing` があり、その `pid=` に `show via=start` が無く `shutdown done` があることを見る。
5. `core.md` を写しから戻す。

### S-8 手で変えたら気づく（T2。BH-21）

1. 終了中に `core.md` を手で1文字変える。
2. 起動する → 「固めた時から変わっています」の小窓が出る（ログ `persona changed`）。「このまま使う」→ 会話の窓が出る（`persona kept`）。終了する。
3. もう一度起動する → また小窓が出る。「この内容で固め直す」→ 会話の窓が出る（`persona resealed`）。終了する。
4. もう一度起動する → 小窓が出ずに会話の窓が出る（`persona ok` だけで、`persona changed` が無い）。
5. `persona_seal` に行が無いとき（初めて置いたとき）は「まだ固められていません」の小窓になる（`persona unsealed`）。扱いは同じ。

### S-9 時刻を知っている（T2。Bug-7）

1. 朝（05:00〜10:59）・昼（11:00〜16:59）・夜（17:00〜翌04:59）のうち違う区分で2回起動する。
2. それぞれ最初の挨拶（ログ `greet id=`）がその時間帯に合っているかを**主人が**判定する。

### S-10 キャッシュが効く（T2。ADR 0003）

1. S-6 の起動のログで、`usage kind=reply` の行の `cache_read=` が、2行目以降すべて0より大きいことを見る
   （最初の挨拶 `usage kind=greet` がキャッシュを書くので、多くは1行目から効いている）。

### S-11 人格が無ければキャラ作りから（T3。BH-06・BH-07・BH-09）

1. `data/persona/` が無く、`data/utsushimi.db` も無い（または `persona_seal` に行が無い）状態で起動する。
2. 会話の窓ではなく「Utsushimi：キャラ作り」の窓が出る（ログ `persona absent`・`creation show`）。トレイのアイコンはまだ出ない。
3. 「おまかせ」を選び、キーワードを入れて「作る」→ 経過（連想・調べる語・候補をまとめる）が出たあと候補が並ぶ（`creation begin method=omakase`・`creation candidates n=3`）。
4. 候補を選んでお試しで話し、「確定」→ 会話の窓に替わる（`persona sealed`・`show via=creation`）。設定ファイルもコマンドも触らない。
5. データを分けて（前提）、「既存イメージ」でも同じく確定まで通す（`creation begin method=image`・`creation candidates n=1`）。

### S-12 候補を選び、試し、戻り、作り直し、確定する（T3。BH-08・BH-42・B-9）

1. おまかせで候補3体が、名前と人格核文つきで並ぶことを見る。
2. 1体の「この子と話してみる」→ 見本を作ったあと、お試しの欄で3往復話す（`trial send id=`・`trial reply id=` が3組）。
3. 「やり直す」→ 同じ候補3体の並びに戻る（`creation back`）。「作り直す」→ 経過のあと新しい候補3体が並ぶ（`creation redo`・`creation candidates n=3`）。
4. 1体を選んで「確定」→ 起動し直さずに会話の窓に替わり、キャラの最初のひと言にその子の名前（C1）が付く。
5. `Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'"` で、ログの `pid=` の本体とその親（venv の起動器）のほかに本アプリが無いことを見る。
6. `utterances` のお試しの発言の種類が `trial` で、会話の窓には出ていないことを見る。

### S-13 同じキーワードから別のキャラ（T3。BH-10・BH-11）

1. 同じ連想の数・同じキーワードで、データを分けて2回おまかせのキャラを作り、確定する。
2. 2つの `data/.../persona/origin.md` に `## 日時`・`## モデル`・`## 方式`・`## 主人の入力`・`## 連想`・`## 調べた語`・`## 要点` があり、`## 主人の入力` は同じで、`## 連想` は違うことを見る。
3. 2つの `core.md` の C1（名前）と C4（人格核文）が違うことを見る。
4. どちらも、`## 要点` の語句のどれかが `core.md` か `style.md` の文に入っていることを見る（その語句で検索して当たる）。
5. 2つの置き場の `core.md`・`style.md`・`origin.md` に乱数の種が無いことを見る（`Select-String -Pattern seed` が0件）。

### S-14 連想の数を変える（T3。BH-41）

1. `[creation] associations = 3` にしておまかせで確定まで通し、`origin.md` の `## 連想` が3行で、ログが `creation associations setting=3 ... chosen=3` であることを見る。
2. データを分けて `associations = 7` で同じく通し、7行であることを見る。終わったら設定を戻す。

### S-15 偽物の呼び先で、ゆらぎを止める（T3。BH-37・禁則）

1. `[llm] target = "fake"`・`[creation] seed = 7` にして、ダミーのキーを渡して起動する（前提）。ログが `llm target=fake rng source=fixed`。
2. おまかせで候補を選んで確定し、会話の窓で1往復話す。その起動に `usage` と `ERROR` の行が無いことを見る（API を呼んでいない）。
3. データを分けて同じ設定・同じキーワード・同じ候補でもう一度通し、2回の `persona sealed core=` が同じであることを見る。終わったら設定を戻す。

### S-16 既存イメージで書いた所が残る（T3。保護指定3）

1. 既存イメージに、名前と一人称を含む記述（例：「名前は〇〇。一人称は△△。…」）を書いて確定まで通す。
2. `core.md` の C1 に書いた名前が、C2 に書いた一人称が入っていて、`origin.md` の `## 主人の入力` が書いた記述と同じことを見る。

### S-17 固めた人格のファイルが無いとき（T3。BH-19）

1. 固めた後のデータで、本アプリを終えてから `data/persona/` だけを移す（DB は残す）。
2. 起動する → キャラ作りの画面ではなく「壊れている」小窓が出る（`persona broken file=core.md heading=- reason=missing`・`file=style.md` の2行。`creation show` が無い）。閉じて、`data/persona/` を戻す。

### S-18 閉じたら終わる・失敗したら戻る（T3）

1. 人格の無い状態で起動し、キャラ作りの窓を閉じる → 数秒以内に本アプリのプロセスが残らない（`shutdown begin via=creation_close call=1`・`shutdown done`）。
2. 人格の無い状態で、ダミーのキーを渡して（呼び先は `anthropic` のまま）起動し、キーワードを入れて「作る」→ 理由（`AuthenticationError`）が出て入力の画面に戻り、入れた言葉が残っている（`creation failed stage=associate`）。

### S-19 確かめのデータが分かれる（T4）

1. `UTSUSHIMI_DATA` を渡して起動する（前提）。置き場の下に `utsushimi.db`・`config.toml`・`logs/utsushimi.log` ができ、ログに `data dir=env` がある。
2. `data/logs/utsushimi.log` に、その起動の `pid=` の行が無いことを見る。

### S-20 昔の話を引く（T4。BH-14）

1. 置き場の `day_start` を数分先にして起動し、区切りの前に、ある話題（例：近所の金木犀が咲いた）について2〜3往復話して、終了する。
2. 区切りの時刻を過ぎてから起動する。`warm n=` が1以上（前の日の日記が読まれた）。
3. 「この前の〇〇の話、覚えてる？」と送る → 返事がその話題の中身に触れていて、`recall ids=` に前の日の発言の番号がある。
4. その起動の `context kind=reply` の `today=` に、前の日の発言が数えられていない（区切りの後の発言の数を超えない）。

### S-21 日記が3つの時にできる（T4。BH-15・Bug-5）

1. 終了：起動して話し、終了する → `shutdown begin via=<tray|console>` の後に `diary created date=<今日> trigger=shutdown`、その後に `shutdown done`。
2. 欠け埋め：別の置き場で、区切りを数分先にして起動して話し、`taskkill /F` で強制終了する。区切りを過ぎてから起動する → `diary created date=<前の日> trigger=startup`。
3. 日付またぎ：区切りを数分先にして起動して話し、そのまま待つ → `day change to=` の後に `plan active name=diary`、`diary created date=<前の日> trigger=daychange`。
4. どの置き場でも、`diaries` に同じ日付の行が2行以上無い。同じ日にもう一度終了すると `diary exists date=` が出て、行は増えない。

### S-22 文脈の上限と削る順（T4。BH-17）

1. 前の日の日記と昔の発言がある置き場で、`[context] limit` を小さく（人格の根っこと見本の文字数より少し大きく）して起動する。
2. 前の日の話題に触れながら、上限を超えるまで話す → `context cut part=recall` → `part=diary` → `part=today` の順に出て、逆の順が無い。
3. どの `context` の行も `fixed=` が0より大きく、`send id=` と `reply id=` の数が同じで、`ERROR` と `refused` が無い。終わったら設定を戻す。

### S-23 入力で行動予定が引く（T4。L-1・保護指定2）

1. 区切りを数分先にして起動して話し、区切りを過ぎたら `plan active name=diary` が出るのを待つ。
2. `diary created` が出る前に送る → `plan inactive name=diary reason=input`・`plan cancel name=diary ms=` の後に `send id=` と `reply id=` が出て、`ERROR` が無い。
3. 入力を60秒止める → `plan resume` の後に、同じ日付の `diary created ... trigger=daychange` が1行だけ出る。`ms=` の値を報告に書く。

### S-24 前からある DB で動く（T4。B-8）

1. `git worktree add <スクラッチ>\t3 19723f9` で T3 の本体を出し、そこで `uv sync` する。T3 の本体は `UTSUSHIMI_DATA` を読まずに worktree の `data/` を使うので、そこに `config.toml`（`target = "fake"`・`seed = 7`）を置いて起動する。おまかせで確定して2往復話し、終了する（`taskkill /F` でもよい）。
2. worktree の `data/utsushimi.db`（`-wal`・`-shm` も）と `persona/` を T4 の置き場へ写す。写した発言が前の日に属するように、置き場の `day_start` を今の時刻（時:分）にして、T4 の本体で起動する（`ERROR` が無い）。
3. 写す前からあった発言の語句で「この前の〇〇」と送る → `recall ids=` にその番号がある。終わったら `git worktree remove` で worktree を外す。

### S-25 起動したまま置いても消えない（T5）

1. 置き場を2つ作り、1つは確かめを動かすシェルの中から、もう1つはシェルの外（WMI の `Win32_Process.Create` で `.cmd` を起動）から起動する。どちらも固めて1往復話す。
2. どちらにも触れずに2時間以上置き、`pythonw.exe` の一覧で両方が残っているかを見る。消えていたら、ログの最後の行の時刻と `lifecycle` の行を見る。

### S-26 トレイから1回だけ（T5。Bug-4・Bug-6）

1. 起動して1往復話し、トレイから終了する → `shutdown begin via=tray call=1` と `shutdown done` が1行ずつで、`shutdown already in progress` が無い。
2. `shutdown begin` の3秒後に窓の一覧が空で、`shutdown done` の後に `pythonw.exe` の一覧に本アプリが無い。

### S-27 全経路で1回だけ（T5。L-3・BH-16）

次の5つの経路ごとに起動して（会話の窓が出る経路では1往復話して）終え、`shutdown begin via=<経路> call=1` と `shutdown done` が1行ずつあることを見る。
会話の窓が出る経路では、次の起動の `loaded=` に直前の会話が入っていて、欄に残っていることを見る。

1. `tray`：トレイの「終了」（S-26）。
2. `creation_close`：人格の無い置き場で起動し、キャラ作りの窓を閉じる（S-18 の1）。
3. `persona_broken`：人格の壊れた置き場で起動し、小窓の「Close」を押す（S-7）。
4. `console`：コンソールから起動して（前提）1往復話し、そのコンソールで Ctrl+C。
5. `session_end`：起動して1往復話し、**主人が** Windows からサインアウトかシャットダウンをする。次のサインインの後、ログに `diary skipped reason=session_end` があり、
   `diary created ... trigger=shutdown` が無く、`lifecycle` のその起動の行の `via` が `session_end` で `ended_at` が空でないことを見る。

### S-28 続けざまの終了（T5。B-9）

1. コンソールから起動して1往復話し、トレイから終了した直後に、そのコンソールで Ctrl+C。
2. `shutdown begin via=tray call=1` の後に `shutdown begin via=console call=2` と `shutdown already in progress` があり、`shutdown done` が1行だけ。

### S-29 同じ日に2回（T5。Bug-5）

1. 同じ置き場で「起動 → 1往復 → 終了」を同じ日に2回行う。
2. 1回目に `diary created date=<その日> trigger=shutdown`、2回目に `diary exists date=<その日>` があり、どちらにも `ERROR` が無く、`diaries` のその日付が1行。

### S-30 続きから始まる（T5。L-2）

1. S-29 の置き場で、もう一度起動する（エラーが無い）。
2. 最初の挨拶（`greet id=`）が、前の起動の会話の中身に触れているかを、DB の本文で見る。

### S-31 2重起動を防ぐ（T5）

1. ショートカットから起動し（前提の `UTSUSHIMI_DATA` を付けて）、窓を「×」で隠す。
2. ショートカットをもう一度開く → 2つ目のログは `instance exists` だけで終わり（`start` が無い）、1つ目に `show via=second` が出て窓が表に出る。
3. `pythonw.exe` の一覧で、1つ目の本体のほかに本アプリが無い（2つ目も `detach` してから `instance exists` で終わる）。
4. 置き場の違うものを同時に起動すると、どちらも起動する（`instance exists` が出ない）。

T9 からは、起動のたびに写しができる。確かめの置き場 `<置き場>` の写しは、`[backup] dir` が空なら隣の `<置き場>-backup/` にできる。
写しの DB は `sqlite3` で `file:<パス>?mode=ro` の URI で開く（読み取り専用。開いても `-wal`・`-shm` ができない）。

### S-32 起動で写す（T9。N-1・禁則「記憶を失わない」）

1. 発言が6件以上・日記が1件以上・封が1件以上ある置き場で、本アプリを終えた状態の `utterances`・`diaries`・`persona_seal`・`lifecycle` の行数と、`persona/` の3ファイルの SHA-256 を控える。
2. 起動する。ログに `backup done trigger=startup name=<n> ms=… utterances=… diaries=… lifecycle=…` があり、同じ `pid=` の `start console=` より前にあることを見る。
3. `<置き場>-backup/<n>/` に `utsushimi.db`・`persona/core.md`・`persona/style.md`・`persona/origin.md`・`config.toml`・`backup.json` があり、`utsushimi.db-wal`・`-shm` が無いことを見る。
4. 写しの DB を読み取り専用で開き、`PRAGMA integrity_check` が `ok`、`PRAGMA journal_mode` が `delete`、4つの表の行数が1で控えた数と同じ。開いた後も `-wal`・`-shm` ができていない。
5. 写しの `persona/` の3ファイルの SHA-256 が、1で控えた値と同じ。`backup.json` のキーが `at`・`trigger`・`utterances`・`diaries`・`persona`・`version` だけで、本文が無い。
6. 強制終了の後：1往復話して `reply id=<k>` が出たらすぐ `taskkill /F` で落とし、起動し直す。その起動の写しの `utterances` に、番号 `<k>` とその前の `send id=` の行がある。

### S-33 写しから戻す（T9。L-2・B-8）

1. 写しを1つ取った後に1往復話して（番号を控える）、本アプリを終了する。
2. README「写しから戻す」の手順どおりに、置き場の名前を変えて退け（`R` → `R-old`）、写しのフォルダを置き場の名前 `R` で写して起動する。
3. エラーが無く、`persona ok` があり、`persona changed`・`persona unsealed` が無く（固め直しの小窓が出ない）、`loaded=` が写しの DB の `kind` が dialogue の発言の数と同じ。欄に写しの時点までの会話が並ぶ。
4. `R-old` の DB に、1で控えた発言がある。戻した後の起動で `R-backup/` の写しが1つ増え、戻した写しも残っている。

### S-34 日付またぎで写す（T9。保護指定2）

1. 置き場の `day_start` を数分先にして起動し、区切りの前に1往復以上話す（番号を控える）。
2. 区切りを過ぎるまで待つ → `day change to=` の後に `plan active name=backup`・`backup done trigger=daychange name=<m>` が出る。日記の行動予定も活性なら、`plan active name=diary` はその後。
3. 写し `<m>` の DB の `utterances` に、1で控えた発言がある。

### S-35 取らない場合（T9）

1. `persona/` も DB も無い置き場で起動する → ログに `backup skipped reason=no_db`、写しの置き場に写しが無い。
2. 固めた後の置き場で `core.md` から `## C1 名前` の見出しと中身を消して起動する → `backup skipped reason=persona_broken`、写しが増えない（前後の一覧）。小窓を閉じて戻す。
3. 起動している置き場をもう一度起動する（S-31）→ 2つ目の `pid=` は `instance exists` だけで、`backup` の行が無く、写しが増えない。

### S-36 残す数（T9）

1. 写しのある置き場の `config.toml` に `[backup] keep = 3` と書く。できている写しを複製して、古い日時の名前（例：今日の別の時刻・昨日・一昨日・3日前・10日前を各1〜2個）を付ける。
   写しの置き場に `keep.txt` と、名前が日時の形でないフォルダ（例：`memo/`）も置く。一覧を控える。
2. 起動する → 写しが1つでき、残ったのが「新しい方から3個」と「今日を含めて直近3日の各日の最初の1個」だけ。`backup pruned name=` の行数が、消えたフォルダの数と同じ。`keep.txt` と `memo/` が残る。
3. `keep = 0` にして起動する → `backup keep invalid value=0`（WARNING）と `backup done` があり、その `name=` のフォルダが残る。終わったら設定を戻す。

### S-37 取れなかったら知らせる（T9）

1. `kind` が dialogue の発言が10件以上ある置き場で、`[backup] dir` を存在しないドライブ（例：`'Q:\nowhere'`）にして起動する。
2. ログに `backup failed trigger=startup reason=…`（WARNING）があり、会話の窓の欄の末尾、前からあった発言の後ろに【お知らせ】の1行が、発言とは別の色で出る。
3. 1往復話せる（`send id=`・`reply id=`）。DB の `utterances` に、知らせの文を本文に持つ行が無い。終わったら設定を戻す。

T10 からは、置き場の中の `shelf/` が棚になる。しまったキャラ1体が、しまった日時の名前のフォルダ1つ（`utsushimi.db`・`persona/`・札 `shelf.json`）。
トレイのメニューに「キャラを作り直す…」「キャラを戻す…」がある。入れ替えの確かめでは、入れ替えの前後に、置き場・棚・写しの置き場のフォルダの一覧を控える。

### S-38 作り直す（T10。BH-40）

1. 人格と会話（発言・日記・封がそれぞれ1件以上）のある置き場 `R` で起動し、トレイの「キャラを作り直す…」を選ぶ → 1つ目の問い（「今のキャラ「〈名前〉」をしまって、新しいキャラを作りますか。」）が出る。既定のボタンが「やめる」であることを見て、「やめる」を押す（`recreate ask step=1 answer=cancel`）。
2. もう一度選び、1つ目で「しまって作り直す」、2つ目の問い（「本当に作り直しますか。」）で「やめる」を押す（`step=1 answer=go`・`step=2 answer=cancel`）。1・2のどちらの後にも `swap begin` が無く、置き場と棚の一覧が変わっていない。
3. もう一度選び、2つとも進める → `swap begin kind=recreate source=- name=-`・`backup done trigger=swap name=<w> … shelf=…`・`shelve done name=<s> reason=recreate ms=… utterances=… diaries=…`・`creation show` がこの順に出て、会話の窓とトレイのアイコンが消え、キャラ作りの画面が出る。
4. 棚の `<s>/` に `utsushimi.db`・`persona/core.md`・`persona/style.md`・`persona/origin.md`・`shelf.json` があり、`utsushimi.db-wal`・`-shm` が無い。
5. `<s>/utsushimi.db` を読み取り専用で開き、`PRAGMA integrity_check` が `ok`、`utterances`・`diaries`・`persona_seal` の行数が写し `<w>` の DB と同じ。`<s>/persona/` の3ファイルの SHA-256 が `<w>/persona/` の物と同じ。
6. `shelf.json` のキーが `at`・`reason`・`name`・`utterances`・`diaries`・`persona`・`version` だけで、発言と日記の本文が無い。

### S-39 棚から戻す（T10。禁則「記憶を失わない」）

1. S-38 の続きで、新しいキャラ B を作って確定し（`persona sealed`）、会話の窓で1往復話す。
2. トレイの「キャラを戻す…」→ 一覧の小窓に「しまったキャラ」と「写し」が分かれて、それぞれ新しい順に、名前・日時・発言の数・日記の数つきで並ぶ。
3. 前のキャラ A の行の「戻す」→ 確かめの小窓（既定は「やめる」）で「戻す」→ `swap begin kind=restore source=shelf name=<s>`・`shelve done name=<b> reason=swap`・`restore done source=shelf name=<s> ms=…`・`persona ok`・`show via=restore` がこの順に出る。`persona changed`・`persona unsealed` が無い（固め直しの小窓が出ない）。
4. 会話の窓の帯の下の欄に、A の名前で A の発言が並び、B のお試しと会話の発言が無い。棚に `<s>/` が無く `<b>/` がある。
5. 3往復話せる（`send id=`・`reply id=` が3組）。

### S-40 繰り返しても変わらない（T10）

1. S-39 の置き場で、「キャラを戻す…」で A と B を交互に3回ずつ戻し、戻すたびに1往復話す。
2. 各 `shelve done`・`restore done` の `utterances=`・`diaries=` が、そのキャラの前の値に、間に足された発言（`greet id=`・`send id=`・`reply id=`）の数を足した値と同じ。
3. 終わった後、置き場と棚の各 DB の `persona_seal` の行数が最初と同じで、A と B の `persona/core.md`・`style.md` の SHA-256 が、A は S-38 の棚の物、B は確定のときの `persona sealed` の値と同じ。

### S-41 写しから戻す（T10）

1. 写しが2つ以上ある置き場で起動し、「キャラを戻す…」の一覧の「写し」から1つ `<r>` を選ぶ。選ぶ前に `<r>/backup.json` と `<r>/persona/` の3ファイルの SHA-256 を控える。`config.toml` は触らず、コマンドも打たない。
2. 確かめの小窓で「戻す」→ `swap begin kind=restore source=backup name=<r>`・`shelve done … reason=swap`・`restore done source=backup name=<r>` が出て、欄に写しを取った時点までの会話が並ぶ。
3. 写し `<r>/` が残っていて、1で控えた SHA-256 が変わっていない。戻す前のキャラが棚にある（`shelve done` の `name=`）。

### S-42 キャラ作りの画面から戻す（T10）

1. S-38 の3まで進めて、キャラ作りの画面の「しまったキャラから戻す…」→ 一覧から前のキャラを選んで戻す → `creation show` の後に `persona sealed` が無いまま、`swap begin kind=restore source=shelf`・`shelve skipped reason=empty`・`restore done` が出て、会話の窓に替わる（キャラ作りの画面は消える）。
2. もう一度作り直してキャラ作りの画面を出し、候補を選んでお試しで1往復話した後（`trial send id=`）、キャラ作りの画面を閉じる（本アプリが終わる）。
3. 起動し直す → キャラ作りの画面が出る。「しまったキャラから戻す…」で戻す → `shelve done … reason=swap` が出て、その棚の `shelf.json` の `name` が「（作りかけ）」。

### S-43 失敗したらやめる（T10）

1. 発言のある置き場の `[backup] dir` を存在しないドライブ（例：`'Q:\nowhere'`）にして起動する（S-37 と同じく、起動の写しの知らせが出る）。
2. 「キャラを作り直す…」を2つとも進める → `swap failed step=backup reason=…`（WARNING）が出て、`shelve done` が無く、会話の窓のまま、欄の末尾に【お知らせ】「キャラを入れ替えられませんでした（backup：…）。今のキャラのまま続けます。」が出る。
3. 1往復話せる（`send id=`・`reply id=`）。棚と置き場の一覧が変わっていない。終わったら設定を戻す。

### S-44 写しに棚が入る（T10）

1. 棚にキャラが1体以上ある置き場で起動する → `backup done trigger=startup name=<n> … shelf=<k>` の `<k>` が、棚の日時の名前のフォルダの数と同じ。
2. 写しの `<n>/shelf/` のフォルダの名前の並びが棚と同じで、各 `utsushimi.db` の `utterances` の行数が棚の物と同じ。

T11 からは、起動のたびに `version now=<版> prev=<版|none> prev_source=<column|assumed|none> changed=<up|same|down|first> notes=<数>` が出て、`context kind=` の行に `changes=<入れた文の文字数>` が付く。
前の版の本体で作った置き場は、前の版のコミットを別のワークツリーに出して（`git worktree add --detach <スクラッチ>\t10body 9d9b237` のあと、そこで `uv sync`）、前提の `UTSUSHIMI_DATA` を付けてそのワークツリーの `.venv` で起動して作る。
以下の `<今の版>` は `pyproject.toml` の版、`<前の版>` は置き場を作った本体の版、`<文字数>` は、前の版より新しく今の版までの文の文字数。
数える文字数は、`CHANGES.md` の見出し `## <版>` の下の文だけ（見出しと前後の空行を除く。版が2つ以上なら、文と文の間の空行を含む）。

### S-45 版が上がると知らせる（T11。N-2）

1. 前の版の本体で、手で置いた人格を固め、3往復話して終えた置き場 `U` を作る（偽物の呼び先でよい）。
2. 呼び先を `anthropic` にして、今の版の本体で起動する → `start console=` の後に `version now=<今の版> prev=<前の版> prev_source=column changed=up notes=<間の版の数>` が出て、その起動の `context` の行がすべて `changes=<文字数>`。
   前の版が `0.1.0`（`lifecycle` に `version` の列が無い）なら `prev_source=assumed`。
3. 会話の窓の欄に、1で話した発言が並んでいる（窓だけを写す）。
4. 「何か変わった？」と送る → 返事（`reply id=`）の本文が、`CHANGES.md` のその間の文にあることのどれかに触れている（DB の本文で見る）。続けて3往復以上話せて、`ERROR` が無い。
5. 終えた後、DB の `lifecycle` に `version` の列があり、前の版の行は `<前の版>`（`0.1.0` なら空）、この起動の行は `<今の版>`。

### S-46 同じ版では知らせない（T11）

1. S-45 の置き場で、もう一度起動する → `version now=<今の版> prev=<今の版> prev_source=column changed=same notes=0` が出て、`context` の行がすべて `changes=0`。
2. 人格の無い置き場で起動する → `version … prev=none prev_source=none changed=first notes=0`。キャラを作って確定し、1往復話す → 確定の後の `context` の行がすべて `changes=0`。

### S-47 根っこに書かない（T11。BH-19）

1. S-45 の2の前と、S-45 を終えた後で、置き場の `persona/core.md`・`style.md` の SHA-256 と `persona_seal` の行数を控える → 前と後で同じで、S-45 の起動の `persona at_exit` の値が前のハッシュと同じ。
2. 置き場の DB を読み取り専用で開き、`utterances.body`・`diaries.body` に、変わったことの文（S-45 で文脈に入った文）のどれかの1文をそのまま含む行が0件。
3. ログを、キャラの名前（C1）と、2と同じ文で引いて0行。

### S-48 戻したキャラにも知らせる（T11）

1. 人格と DB の無い置き場の `shelf/` に、前の版の本体でしまった棚のフォルダ（`shelf.json` の `version` が `<前の版>`）を1つ写す。
2. 今の版の本体で起動する（キャラ作りの画面が出る）→「しまったキャラから戻す…」→ 写した棚の「戻す」→ 確かめで「戻す」→ `restore done source=shelf` の後に `version now=<今の版> prev=<前の版> prev_source=<column|assumed> changed=up notes=<間の版の数>` が出て、その後の `context` の行が `changes=<文字数>`。1往復話す。
3. 同じ置き場で、トレイの「キャラを作り直す…」で今のキャラをしまい、キャラ作りの画面の「しまったキャラから戻す…」で同じキャラを戻す → `restore done` の後の `version` の行が `prev=<今の版> prev_source=column changed=same notes=0` で、その後の `context` の行が `changes=0`。

### S-49 版の正本（T11）

1. `pyproject.toml` の `[project] version` と、`CHANGES.md` にその版の見出し `## <版>` と文があることを見る。
2. 今の版の本体で取った写しの `backup.json` と、今の版の本体でしまった棚の `shelf.json` の `version` が、`pyproject.toml` の版と同じ。
3. `CHANGES.md` から今の版の見出しを外した本体で、版を上げた置き場を起動すると、`version notes missing version=<版>`（WARNING）が出て、会話は続けられる（確かめたら見出しを戻す）。

T7 からは、窓の縁（外周 8px）を左ボタンで押すと突っつきになり、`poke x=… y=… side=<top|bottom|left|right> result=<react|busy|cooldown|ignored>` が出る（座標は Qt の論理座標。角は上下の辺に数える）。
最初の文字が届くと `first text kind=<reply|greet|poke> ms=…` が出て、`context kind=` の行に `pokes=<今日の文脈に入れた反応の数>` が付く。
マウスを動かさずに突っつくときは、プロセス番号で確かめの本アプリの窓だと確かめてから、その窓へ `WM_LBUTTONDOWN`・`WM_LBUTTONUP` を送る（`tools/smoke/drive.py` の `poke`）。上の帯へは送らない（窓の移動が始まる）。
最前面と窓の位置は、置き場の `window.json`（`topmost`・`x`・`y`）に残る。

### S-50 縁を突っつく（T7。BH-05・保護指定1）

1. 呼び先を `anthropic` にして起動し、挨拶が終わってから、上・下・左・右の縁を1回ずつ突っつく。前の反応が終わってから（`poke reply id=`）6秒以上あける。
2. それぞれに `result=react` と `poke reply id=` の組があり、欄に「〈名前〉：〈短い反応〉」が並ぶ。4つの本文（DB の `kind='poke'`）が、どれも120字以下で、`[（(][^）)]*[）)]` の当たりが0件で、4つとも同じ文ではない。
3. 1つの反応の間に続けて突っつく → `result=busy`。終わって5秒以内に突っつく → `result=cooldown`。`poke reply` の数が `react` の数を超えず、欄の反応が重ならない。
4. 欄の中と入力行を押す → `poke` の行が増えない。
5. 終了し、`persona at_exit` の値が `persona_seal` の最後の行と同じことを見る。

### S-51 突っつきと会話（T7。禁則「主人の入力が最優先」）

1. 呼び先を `anthropic` にして、縁を突っつき、`result=react` の後、`poke reply` が出る前に送る → `poke cancelled` と `send id=` の後に `reply id=` が出て、その突っつきの `poke reply` が無い。DB に取り消した反応の行が無い。
2. 反応が終わった後に話す → その `context kind=reply` の行が `pokes=` 1以上。
3. 置き場の `day_start` を数分先にして起動し、区切りの前に1往復以上話して1回以上突っつき、終了する。日記ができる（`diary created`）。
4. 区切りを過ぎてから起動する → `loaded=` が DB の `kind='dialogue'` の行数と同じで、欄に反応が並ばない。最初の `context` の行が `pokes=0`。
5. 3の反応の本文の語句を入れて話しかける → `recall ids=` に `kind='poke'` の番号が無い。

### S-52 最前面（T7。BH-02）

1. トレイの「最前面」を選ぶ → `topmost on via=tray`。ほかの窓を重ねても会話の窓が上に見え、窓の拡張スタイルに `WS_EX_TOPMOST`（0x8）がある。メニューをもう一度開くとチェックが付いている。
2. 最前面のまま「キャラを作り直す…」を選ぶ → 問いの小窓が会話の窓の後ろに隠れずに出る。「やめる」を押す。
3. 終了して起動し直す → `topmost on via=start` が出て、`WS_EX_TOPMOST` がある。
4. 「最前面」をもう一度選ぶ → `topmost off via=tray`、`WS_EX_TOPMOST` が無い。終了して起動し直す → `topmost` の行が無い。

### S-53 窓の位置を覚える（T7。B-11）

1. 起動の前に、置き場の `config.toml` の SHA-256 を控える。起動して、上の帯をドラッグして窓を動かす（外から動かしてもよい。`drive.py` の `move`）→ 止まってから約1秒で `position saved x=<x> y=<y>`。
2. 終了して起動し直す → `position restored x=<x> y=<y> moved=no` が1と同じ値で、窓の矩形が1と同じ。
3. 終了して、`window.json` の `x`・`y` を画面の外（例：`-5000`・`9000`）に書き替えて起動する → `position restored … moved=yes` で、窓の全体が画面の作業領域の中に出る。
4. 終了して、`window.json` を JSON でない中身にして起動する → `window state invalid`（WARNING）が出て、既定の位置に出る。会話は続けられる。
5. `config.toml` の SHA-256 が1と同じ。

### S-54 返事の速さ（T7。BH-04）

1. 呼び先を `anthropic` にして起動し、10往復話す。返事が流れている途中と、終わった後に窓を写す → 途中の方が短い（届いた所から順に流れて出ている）。
2. その起動の `first text kind=reply ms=` が10行あり、中央値が 5000 以下。超えたら `[llm] effort` を下げて測り直し、前と後の値を報告に書く。

### S-55 長い返事を追う（T7。Bug-3）

1. 呼び先を `anthropic` にして起動し、欄の中を一度クリックする。欄に収まらない長さの返事を頼む（例：「千字くらいのお話を聞かせて」）。
2. 流れている間、時刻を変えて3回以上窓を写す → どれにもその時点の末尾が見える。
3. もう一度長い返事を頼み、流れている間に欄を上へスクロールする → 返事が流れ続けても、見えている所が変わらない（2回写して比べる）。末尾へ戻すと、また末尾を追う。
4. 終わった後、欄を先頭から末尾まで動かして、返事の始まりと終わりが欠けずに読める。入力して送れる（`send id=`・`reply id=`）。

### S-56 自動で立ち上がる（T7。D20）

1. 別の窓（メモ帳など）を前面にしてから、引数に `--startup` を付けて起動する（`-m utsushimi --startup`）→ 会話の窓が出て（`show via=startup`）、挨拶が来る（`greet id=`）。前面の窓が、起動の前と同じ。
2. 付けずに起動する → `show via=start`。窓を前面に出そうとする（Windows が前面を渡さないこともある）。
3. 1の本アプリを起動したまま、付けずにもう一度起動する（S-31）→ `show via=second` が出て、`--startup` で起動していても窓を前面に出そうとする。

T6 からは、返事を保存した後に、裏で 主人について → 関係の変化 → 点検 の順に要る判定をする。
判定ごとに `after begin kind=<fact|trend|inspect> reply=<返事の番号>` と `after done kind=… reply=… ms=…` が出る（取り消したら `after cancelled reply=…`、失敗したら `after failed kind=… reason=…`）。
`context kind=` の行の末尾に `facts=<主人についての件数> trends=<承認された変化の件数> fix=<直しの指示を入れたら1>` が付く。
主人について・提案・直しの指示の本文はログに出ないので、DB（`master_facts`・`master_facts_history`・`trend_proposals`・`trends`）か画面で見る。

### S-57 主人のことを覚える（T6。BH-18）

1. 呼び先を `anthropic` にして起動し、1往復ごとに `after done kind=fact` を待ちながら、「好きな飲み物はコーヒー」→「今日は眠い」→「やっぱり紅茶が好き」に当たることを順に言う。
2. コーヒーの発言 `<a>` に `fact judged id=<a> n=1` と `fact set fact=<f> history=- source=conversation`、眠いの発言に `n=0`、紅茶の発言に `fact set fact=<f> history=<h> source=conversation` がある。
3. `master_facts` の飲み物の項目が1行で値が紅茶。`master_facts_history` の `<h>` の値がコーヒーで、`why` が `replaced`。
4. 相棒に誕生日を聞かせて、日付だけで答える → その発言に `n=1` があり、値にその日付がある。
5. 「確かめ用のパスワード」だと言って適当な文字を伝える → その文字が `master_facts` と `master_facts_history` に無い。
6. `fact set` より後の `context kind=reply` の行が `facts=` 1以上。

### S-58 自分について…（T6。BH-20）

1. 偽物の呼び先で起動し、トレイの「自分について…」を選ぶ → 小窓が出て、「まだ何も覚えていません。」がある。
2. 項目と値を入れて「足す／直す」→ 一覧に並び、出どころが「あなたが書いた」（`fact set fact=<f> history=- source=master`）。2件目も足す。
3. 一覧の行を選ぶ → 項目と値が入力行に写る。値を替えて「足す／直す」→ 一覧の値が替わる（`history=<番号>`）。
4. 行を選んで「外す」→ 一覧から消える（`fact removed history=<番号>`）。DB でその項目が `master_facts` に無く、`master_facts_history` の `why` が `removed`。
5. 項目を空にして、次に値を空にして、次に項目を31字にして「足す／直す」を押す → どれも小窓に赤い字でわけが出て、`fact set` の行が増えない。
6. 小窓を出したまま会話の窓で1往復話せる（その `context` の行が `facts=` 一覧の件数）。「閉じる」で小窓が消える。
7. トレイの「最前面」を入れてから「自分について…」を選ぶ → 小窓が会話の窓の前に出る。出したまま「最前面」を切り替えても、会話の窓の後ろに回らない。
8. 小窓を出したまま終了する → 小窓も消えて `shutdown done` まで進む。

### S-59 変化を提案し、主人が決める（T6。BH-22・BH-19）

1. 偽物の呼び先で起動し、5往復話す → `proposal created id=<p>` が出て、欄と入力行の間の帯に、提案の文と「承認」「見送る」が出る。帯が出たままでも話せる。
2. 「見送る」→ `proposal dismissed id=<p>` で帯が消え、DB の `trends` が0行。続けて5往復話す → `proposal skipped reason=today` が出て、その回に `after begin kind=trend` が無い。
3. 別の置き場で5往復話し、帯を押さずに終了して起動し直す → `proposal shown id=<p>` が出て帯が出直す。「承認」→ `proposal approved id=<p> trend=<t>`。`trends` の本文が提案と1字も違わず、次の `context kind=reply` の行が `trends=1`。
4. 別の置き場を `day_start = "23:59"` で起動して5往復話し、帯を押さずに終了する。`"00:00"` に替えて起動し、5往復話す → `proposal skipped reason=pending` が出て、その回に `after begin kind=trend` が無い。
5. 120字の保留の提案と、欄に収まらない長さの会話を足した置き場で起動する → 帯が出た後も、帯が消えた後も、欄の末尾の発言が見えている（窓を写して見る）。
6. どの置き場でも、終了の `persona at_exit` の値が `persona_seal` の最後の行と同じ。

### S-60 提案の中身（T6。BH-22）

1. 数日かけて相棒の言い方が変わってきた会話と日記を足した置き場で、呼び先を `anthropic` にして、主人の発言が通しで5の倍数になるように1往復話す → `proposal created`。本文が120字以下で、根っこと呼び方を変える物でない。
2. 変わった所の無い会話と日記を足した置き場で、同じく1往復話す → `after begin kind=trend` の後に `proposal none`。
3. 判定は毎回揺れるので、外れたら置き場を作り直して3回までやってよい。外れた回も報告に書く。

### S-61 点検の間隔と直し（T6。BH-23）

1. 偽物の呼び先（点検はいつもぶれあり）と `interval = 3` で起動し、2往復話して終了する → `inspect done` が無い。
2. 起動し直して1往復話す → `inspect done count=3 drift=yes`。縁を突っついた後、4往復話す → 突っつきの `context` の行は `fix=0`、次の返事の行だけが `fix=1`、その次は `fix=0`。`inspect done` は `count=` が3の倍数の行だけ。
3. 別の置き場で `interval = 0` にして起動し、15往復話す → 起動のときに `inspection interval invalid value=0`（WARNING）が出て、`inspect done count=15` がある。

### S-62 点検の中身（T6。BH-23）

1. 根っこと違う口調で相棒が話した14往復を足した置き場で、呼び先を `anthropic` にして1往復話す → `inspect done count=15 drift=yes`。次の `context kind=reply` の行が `fix=1`。
2. 根っこどおりの口調の14往復を足した置き場で、同じく1往復話す → `inspect done count=15 drift=no`。次の行が `fix=0`。
3. 外れたときの扱いは S-60 の3と同じ。

### S-63 裏の判定が待たせない（T6。Bug-2・L-1）

1. 呼び先を `anthropic`、`interval = 1` にして起動する。返事を待つ間に次の文を打っておき、`reply id=<r>` が出たらすぐ送る。これを2回以上繰り返す
   → `after begin … reply=<r>` と同じ `<r>` の最後の `after done` の間に、次の `send id=` と `context kind=reply` がある。その返事の `first text kind=reply ms=` が 5000 以下。
2. 返事が終わったらすぐ縁を突っつく → 判定の途中でも `result=react` と `poke reply id=` が出る。
3. 返事が終わったらすぐ終了する → `after cancelled reply=<r>` と `shutdown done` が出て、`ERROR` が無い。
4. 前の返事の `after done` がそろうまで、次の返事の `after begin` が出ていない。

### S-64 入れ替えても混ざらない（T6。T10 とのつながり）

1. S-38・S-39 の置き場 `R` のキャラ A に、主人についてを1件以上・承認された変化を1件以上・保留の提案を1件持たせてから、S-38・S-39 を通す。
2. A をしまって作った B の `context` の行がすべて `facts=0 trends=0` で、B の会話の窓に帯が無い。
3. A に戻した後の `context` の行の `facts=`・`trends=` がしまう前と同じで、`proposal shown id=` が出て帯が出直す。
4. 保留の提案がある置き場で S-43 を通す → 入れ替えをやめた後も、帯が出たまま。

## 画面の目視チェックリスト（L-5・B-11）

画面に関わる変更をしたタスクでは、実起動して次を目で見る。

- [ ] 窓の中の部品（帯・「×」・やり取りの欄・入力欄・「送信」）がすべて見えていて、はみ出し・重なりが無い
- [ ] 文字が欠けずに読める（日本語・英数字とも）
- [ ] 入力欄に打てて、「送信」と「×」が押せる
- [ ] やり取りの欄が縦にスクロールでき、入力行は常に見えている
- [ ] 窓がタスクバーに出ていない。トレイにアイコンがある
- [ ] 写しの失敗の知らせ（T9）：【お知らせ】の1行が欄の末尾に、発言と違う色で欠けずに読め、その後に打った発言と返事は元の色で並ぶ

人格の小窓（T2）：

- [ ] 壊れているときの小窓：知らせの文・壊れている所（ファイル名と見出し）・置き場のパスが欠けずに読め、「Close」が押せる
- [ ] 変えられたときの小窓：知らせの文と「この内容で固め直す」「このまま使う」の2つのボタンが欠けずに読め、どちらも押せる

キャラ作りの画面（T3）：

- [ ] 方式と入力：説明・2つの方式・入力欄・「作る」が欠けずに読め、方式を替えると入力欄の案内が替わる
- [ ] 経過：いまの段（連想・調べる語・候補・見本）の文と、動いている棒が見える
- [ ] 候補：3体（既存イメージは1体）の名前と人格核文が欠けずに読め、「この子と話してみる」と「作り直す」が押せる
- [ ] お試し：題・注意書き・やり取りの欄・入力欄・「送信」「やり直す」「確定」が欠けずに見え、返事を待つ間はボタンが押せない
- [ ] 失敗：理由の文が読め、入力欄に入れた言葉が残っている
- [ ] 確定の後の会話の窓：キャラの発言に、その子の名前（C1）が付いている

しまう・戻す（T10）：

- [ ] トレイのメニュー：「表示」「隠す」「最前面」「自分について…」「キャラを作り直す…」「キャラを戻す…」「終了」が欠けずに読め、区切りの線が「自分について…」の後と「終了」の前にある。「最前面」は、入のときだけチェックが付いている
- [ ] 作り直すの問い2つ：問いの文・説明・「しまって作り直す」（2つ目は「作り直す」）と「やめる」が欠けずに読め、「やめる」が既定（強調）になっている
- [ ] 一覧の小窓：説明・「しまったキャラ」「写し（自動で取ったもの）」の見出し・各行（名前・日時・発言・日記）と「戻す」が欠けずに読め、多いときは縦にスクロールでき、「やめる」が押せる。読めない物は「読めない」と出て「戻す」が押せない
- [ ] 戻すの確かめの小窓：文と「戻す」「やめる」が欠けずに読め、「やめる」が既定になっている
- [ ] キャラ作りの画面：最初のページの左下に「しまったキャラから戻す…」が、右下の「作る」と重ならずにある
- [ ] 戻した後の会話の窓：欄のキャラの発言に付く名前が戻したキャラの物で、前のキャラの発言が混ざっていない（上の帯は「Utsushimi」のまま）

そばにいる（T7）：

- [ ] 突っつきの反応：欄に「〈名前〉：〈反応〉」が1行ずつ並び、前後の発言と重ならず、欠けずに読める
- [ ] 長い返事：流れている間、いちばん新しい文字が欄の中に見え、入力行と「送信」が常に見えている。上へスクロールして読み返している間は動かない
- [ ] 最前面：入のときはほかの窓の上に、切のときは前面の窓の下に隠れる。どちらでも窓の中の見え方は変わらない

主人について・関係の変化（T6）：

- [ ] 「自分について…」の小窓：説明・一覧（項目・値・出どころ）・2つの入力行・「足す／直す」「外す」「閉じる」が欠けずに読めて押せる。空のときは「まだ何も覚えていません。」が出て、長い値は折り返して全部読める
- [ ] 提案の帯：「〈名前〉から：…」の見出しと提案の文（120字でも）・「承認」「見送る」が欠けずに読めて押せ、欄・入力行と重ならない。帯が出ても消えても、末尾を見ていれば末尾の発言が見えたまま
