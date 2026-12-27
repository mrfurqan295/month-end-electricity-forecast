# Turns the AVI file of join.py into an MP4 (H.264 picture, AAC sound). Windows does this itself, so nothing has to be installed.
param([Parameter(Mandatory)][string]$From, [Parameter(Mandatory)][string]$To, [int]$Kbit = 2500)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
foreach ($name in 'Windows.Storage.StorageFile,Windows.Storage', 'Windows.Storage.StorageFolder,Windows.Storage', 'Windows.Media.Transcoding.MediaTranscoder,Windows.Media.Transcoding',
    'Windows.Media.Transcoding.PrepareTranscodeResult,Windows.Media.Transcoding', 'Windows.Media.MediaProperties.MediaEncodingProfile,Windows.Media.MediaProperties') {
    [void][Type]::GetType("$name,ContentType=WindowsRuntime")
}

# Windows works in the background. These lines wait until it is done.
$waits = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
$withResult = $waits | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
$withProgress = $waits | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncActionWithProgress`1' } | Select-Object -First 1
function Wait-Result($job, $type) { $task = $withResult.MakeGenericMethod($type).Invoke($null, @($job)); $task.Wait(); $task.Result }

$source = Wait-Result ([Windows.Storage.StorageFile]::GetFileFromPathAsync($From)) ([Windows.Storage.StorageFile])
$folder = Wait-Result ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync((Split-Path $To))) ([Windows.Storage.StorageFolder])
$target = Wait-Result ($folder.CreateFileAsync((Split-Path $To -Leaf), [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])
$format = [Windows.Media.MediaProperties.MediaEncodingProfile]::CreateMp4([Windows.Media.MediaProperties.VideoEncodingQuality]::HD1080p)
$format.Video.Bitrate = $Kbit * 1000; $format.Audio.Bitrate = 192000; $format.Video.FrameRate.Numerator = 30; $format.Video.FrameRate.Denominator = 1
$plan = Wait-Result ((New-Object Windows.Media.Transcoding.MediaTranscoder).PrepareFileTranscodeAsync($source, $target, $format)) ([Windows.Media.Transcoding.PrepareTranscodeResult])
if (-not $plan.CanTranscode) { throw "Windows cannot convert this file: $($plan.FailureReason)" }
$withProgress.MakeGenericMethod([double]).Invoke($null, @($plan.TranscodeAsync())).Wait()
"$To is ready: $([math]::Round((Get-Item $To).Length / 1MB, 1)) MB"
