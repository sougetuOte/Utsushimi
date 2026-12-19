# 確かめの本アプリ（プロセス番号 ProcId）のトレイを押す。drive.py が呼ぶ。pwsh（7）で走らせる。
# 本物のマウスを動かすので、主人が PC から離れている間だけ使う。名前「Utsushimi」のアイコンがちょうど1つでなければ押さない。
#   open：アイコンを右クリックしてメニューを開き、項目を「item|名前|チェック」で出す
#   click：アイコンを左クリックする
#   invoke：開いているメニューの、名前が Label の項目を押す（ProcId の物でなければ押さない）
param([int]$ProcId, [ValidateSet("open", "click", "invoke")][string]$Action, [string]$Label = "")
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class Mouse {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(int f, int x, int y, int d, int e);
  [DllImport("shcore.dll")] public static extern int SetProcessDpiAwareness(int v);
}
'@
[Mouse]::SetProcessDpiAwareness(2) | Out-Null
$A = [System.Windows.Automation.AutomationElement]
$T = [System.Windows.Automation.TreeScope]
$C = [System.Windows.Automation.ControlType]
$root = $A::RootElement
function Cond($prop, $value) { New-Object System.Windows.Automation.PropertyCondition($prop, $value) }

function Icons {
  foreach ($cls in 'Shell_TrayWnd', 'TopLevelWindowForOverflowXamlIsland') {
    foreach ($top in $root.FindAll($T::Children, (Cond $A::ClassNameProperty $cls))) {
      $top.FindAll($T::Descendants, (Cond $A::ControlTypeProperty $C::Button)) |
        Where-Object { $_.Current.Name.Trim() -eq "Utsushimi" -and -not $_.Current.IsOffscreen }
    }
  }
}

function MenuItems {
  $both = New-Object System.Windows.Automation.AndCondition(
    (Cond $A::ControlTypeProperty $C::MenuItem), (Cond $A::ProcessIdProperty $ProcId))
  $root.FindAll($T::Descendants, $both)
}

function Press($r, $down, $up) {
  [Mouse]::SetCursorPos([int]($r.X + $r.Width / 2), [int]($r.Y + $r.Height / 2)) | Out-Null
  Start-Sleep -Milliseconds 150
  [Mouse]::mouse_event($down, 0, 0, 0, 0); Start-Sleep -Milliseconds 50; [Mouse]::mouse_event($up, 0, 0, 0, 0)
}

function Toggle($item) {
  $p = $null
  if ($item.TryGetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern, [ref]$p)) { $p }
}

if ($Action -eq "invoke") {
  $item = @(MenuItems) | Where-Object { $_.Current.Name -eq $Label } | Select-Object -First 1
  if (-not $item) { "notfound $Label"; exit 2 }
  # マウスで押す（UI オートメーションの Invoke では、押した後もメニューが開いたまま残ることがある）
  Press $item.Current.BoundingRectangle 2 4
  "invoked $Label"
  exit 0
}

$icons = @(Icons)
if ($icons.Count -eq 0) {  # あふれ領域を開いて探す
  $over = $root.FindFirst($T::Descendants, (Cond $A::ClassNameProperty 'SystemTray.NormalButton'))
  if ($over) { $over.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); Start-Sleep -Milliseconds 900 }
  $icons = @(Icons)
}
if ($icons.Count -ne 1) { "refused: $($icons.Count) Utsushimi icons"; exit 2 }
$down, $up = if ($Action -eq "click") { 2, 4 } else { 8, 16 }
Press $icons[0].Current.BoundingRectangle $down $up
if ($Action -eq "click") { "clicked"; exit 0 }
for ($i = 0; $i -lt 20; $i++) {
  Start-Sleep -Milliseconds 200
  $items = @(MenuItems)
  if ($items.Count -gt 0) { break }
}
if ($items.Count -eq 0) { "no menu of pid $ProcId"; exit 3 }
foreach ($it in $items) { $g = Toggle $it; "item|{0}|{1}" -f $it.Current.Name, $(if ($g) { $g.Current.ToggleState } else { "-" }) }
