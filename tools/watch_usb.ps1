param([int]$Seconds=1800,[string]$LogPath)
$ErrorActionPreference='Stop'
if (-not $LogPath) {$LogPath=Join-Path (Get-Location) ('usb_events_'+(Get-Date -Format 'yyyyMMdd_HHmmss')+'.jsonl')}
$utf8=New-Object System.Text.UTF8Encoding($false)
$sourceId='AlienSandboxUsb_'+[guid]::NewGuid().ToString('N')
function Snapshot-Usb {
    @(Get-CimInstance Win32_PnPEntity | Where-Object {$_.PNPDeviceID -match 'VID_0403.*PID_6010'} | Select-Object Name,Status,PNPDeviceID,ConfigManagerErrorCode)
}
function Record-Usb([string]$Kind,$Devices,$EventTime) {
    $record=[ordered]@{time=(Get-Date).ToString('o');event=$Kind;event_time=$EventTime;event_scope='system device notification with FTDI snapshot; event may concern another device';devices=@($Devices | Where-Object {$null -ne $_});serial_opened=$false}
    [IO.File]::AppendAllText($LogPath,($record|ConvertTo-Json -Depth 5 -Compress)+[Environment]::NewLine,$utf8)
}
$subscription=Register-CimIndicationEvent -Query 'SELECT * FROM Win32_DeviceChangeEvent' -SourceIdentifier $sourceId
try {
    Record-Usb 'initial_snapshot' (Snapshot-Usb) $null
    $watch=[Diagnostics.Stopwatch]::StartNew()
    while($watch.Elapsed.TotalSeconds -lt $Seconds) {
        $event=Wait-Event -SourceIdentifier $sourceId -Timeout 1
        if($event) {
            $kind=switch([int]$event.SourceEventArgs.NewEvent.EventType){2 {'arrival'} 3 {'removal'} default {'configuration_changed'}}
            $stamp=[DateTime]::FromFileTimeUtc([long]$event.SourceEventArgs.NewEvent.TIME_CREATED).ToString('o')
            Record-Usb $kind (Snapshot-Usb) $stamp
            Remove-Event -EventIdentifier $event.EventIdentifier
        }
    }
    Record-Usb 'monitor_finished' (Snapshot-Usb) $null
} finally {
    Unregister-Event -SourceIdentifier $sourceId -ErrorAction SilentlyContinue
}
Write-Output ('USB event log: '+$LogPath)
