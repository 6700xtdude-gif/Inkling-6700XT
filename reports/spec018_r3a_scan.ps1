$ErrorActionPreference = 'Stop'
$dm = New-Object -ComObject WIA.DeviceManager
foreach ($d in $dm.DeviceInfos()) { $dev = $d.Connect() }
$item = $dev.Items().Item(1)
$item.Properties('Horizontal Resolution').Value = 300
$item.Properties('Vertical Resolution').Value = 300
$item.Properties('Horizontal Start Position').Value = 0
$item.Properties('Vertical Start Position').Value = 0
$item.Properties('Current Intent').Value = 4
$item.Properties('Data Type').Value = 3
$item.Properties('Horizontal Extent').Value = 2550
$item.Properties('Vertical Extent').Value = 3300
foreach ($p in $item.Properties()) { Write-Host "$($p.Name) = $($p.Value)" }
try {
    $img = $item.Transfer()
    Write-Host "img type: $($img.GetType().FullName)"
    $img.SaveFile('C:\Users\6700XT\Documents\scan.bmp')
    Write-Host 'saved'
} catch {
    Write-Host "ERROR: $($_.Exception.Message)"
}
