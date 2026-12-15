$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$locator=[Windows.Devices.Geolocation.Geolocator,Windows.Devices.Geolocation,ContentType=WindowsRuntime]::new()
$locator.DesiredAccuracyInMeters=5000
$method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'} | Select-Object -First 1
$operation=$locator.GetGeopositionAsync([timespan]::FromMinutes(5),[timespan]::FromSeconds(7))
$position=$method.MakeGenericMethod([Windows.Devices.Geolocation.Geoposition,Windows.Devices.Geolocation,ContentType=WindowsRuntime]).Invoke($null,@($operation)).GetAwaiter().GetResult()
$point=$position.Coordinate.Point.Position
@{latitude=[Math]::Round($point.Latitude,2);longitude=[Math]::Round($point.Longitude,2)} | ConvertTo-Json -Compress
