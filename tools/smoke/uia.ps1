# 確かめの本アプリ（プロセス番号 ProcId）の窓の中だけで、UI オートメーションを使う。drive.py が呼ぶ。pwsh（7）で走らせる。
param([int]$ProcId, [ValidateSet("exists", "invoke", "set", "select", "text", "closewin")][string]$Action,
      [string]$Name = "", [string]$Class = "", [string]$Value = "")
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]
$T = [System.Windows.Automation.TreeScope]
$mine = New-Object System.Windows.Automation.PropertyCondition($A::ProcessIdProperty, $ProcId)
$wins = $A::RootElement.FindAll($T::Children, $mine)
if ($Action -eq "closewin") {  # 題が Name の窓を閉じる（Alt+F4 と同じ）
  foreach ($w in $wins) {
    if ($w.Current.Name -eq $Name) {
      $w.GetCurrentPattern([System.Windows.Automation.WindowPattern]::Pattern).Close(); "closed"; exit 0
    }
  }
  "notfound"; exit 2
}
$found = $null
foreach ($w in $wins) {
  foreach ($e in $w.FindAll($T::Descendants, $mine)) {
    if ($Name -and $e.Current.Name -ne $Name) { continue }
    if ($Class -and $e.Current.ClassName -ne $Class) { continue }
    if ($Class -and -not $Name -and $e.Current.Name) { continue }  # 会話の入力行と欄には名前が無い（「自分について…」の小窓の入力行には有る）
    $found = $e; break
  }
  if ($found) { break }
}
if (-not $found) { "notfound"; exit 2 }
switch ($Action) {
  "exists" { "exists" }
  "invoke" { $found.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); "invoked" }
  "set" { $found.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($Value); "set" }
  "select" { $found.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Select(); "selected" }
  "text" { $found.GetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern).DocumentRange.GetText(-1) }
}
