$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$dir="bundle/Notices"
New-Item -ItemType Directory -Path $dir | Out-Null
foreach($pkg in "react","react-dom","scheduler","three","avr8js"){
 Copy-Item "node_modules/$pkg/LICENSE" "$dir/$pkg.txt"
}
$nuget="$HOME/.nuget/packages/microsoft.web.webview2/1.0.3537.50"
Get-ChildItem $nuget -Filter '*LICENSE*' | Copy-Item -Destination $dir
Get-ChildItem "$env:ProgramFiles/dotnet" -Filter '*.txt' | Copy-Item -Destination $dir
Copy-Item THIRD_PARTY.md "$dir/Third-party.md"
python desktop/wheel_audit.py bundle/worker "$dir/worker-wheels.json"
Get-ChildItem bundle/worker -Directory -Filter "*.dist-info" | ForEach-Object {
 $dest=New-Item -ItemType Directory "$dir/$($_.Name)"
 Get-ChildItem $_.FullName -Filter "LICENSE*" -Recurse -File | Copy-Item -Destination $dest
}
foreach($pair in @(@("KiCad/kicad-source-mirror","9.0.2","KiCad"),@("freerouting/freerouting","v2.6.0","Freerouting"))){
 $repo,$tag,$name=$pair
 curl.exe -fsSL --retry 3 "https://raw.githubusercontent.com/$repo/$tag/LICENSE" -o "$dir/$name.txt"
 curl.exe -fsSL --retry 3 "https://github.com/$repo/archive/refs/tags/$tag.tar.gz" -o "out/$name-$tag-source.tar.gz"
}
Copy-Item firmware/avr-libc-notices.txt "$dir/avr-libc.txt"
# Inventory the exact unpacked payload, including nested runtime files.
$base=(Resolve-Path bundle).Path
Get-ChildItem bundle -Recurse -File | ForEach-Object {
 $stream=[IO.File]::OpenRead($_.FullName)
 try {
  [PSCustomObject]@{
    File=[IO.Path]::GetRelativePath($base,$_.FullName)
    Bytes=$stream.Length
    SHA256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream))
  }
 } finally { $stream.Dispose() }
} | Export-Csv out/PAYLOAD.csv -NoTypeInformation -Encoding utf8
