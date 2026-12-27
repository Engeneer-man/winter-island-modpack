param(
    [string]$Launcher = "$env:APPDATA\ElyPrismLauncher",
    [string]$Profile = "1.21.1"
)
$ErrorActionPreference = 'Stop'
$jdk = Join-Path $Launcher 'java/java-runtime-delta/bin'
$lib = Join-Path $Launcher 'libraries'
$mods = Join-Path $Launcher "instances/$Profile/minecraft/mods"
$deps = @(
    "$mods/geckolib-neoforge-1.21.1-4.9.6.jar"
    "$mods/bettercombat-neoforge-2.4.0+1.21.1.jar"
    "$mods/better_mob_combat_reimagined-1.1.24.jar"
    "$lib/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-client.jar"
    "$lib/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar"
    "$lib/net/minecraft/client/1.21.1-20240808.144430/client-1.21.1-20240808.144430-srg.jar"
)
foreach ($component in @('net.neoforged/21.1.268','net.minecraft/1.21.1','org.lwjgl3/3.3.3')) {
    $metadata = Get-Content -LiteralPath "$Launcher/meta/$component.json" -Raw | ConvertFrom-Json
    foreach ($item in $metadata.libraries) {
        $g,$a,$v,$cls = $item.name.Split(':')
        $ext = if ($cls) {"-$cls"} else {''}
        $path = "$lib/$($g.Replace('.','/'))/$a/$v/$a-$v$ext.jar"
        if (Test-Path -LiteralPath $path) { $deps += $path }
    }
}
$resources = "$PSScriptRoot/src/main/resources"
$classes = "$PSScriptRoot/build/classes-$([Guid]::NewGuid().ToString('N'))"
$dist = "$PSScriptRoot/dist"
New-Item -ItemType Directory -Force -Path $classes,$dist | Out-Null
$javaFiles = (Get-ChildItem -LiteralPath "$PSScriptRoot/src/main/java" -Recurse -Filter "*.java" -File).FullName
$classpath = ($deps | Select-Object -Unique) -join ';'
$files = @('geo/entity/bell_knight.geo.json','textures/entity/bell_knight.png','animations/entity/bell_knight.animation.json',
           'geo/entity/candle_warrior.geo.json','animations/entity/candle_warrior.animation.json')
foreach ($color in 'blue','red','green') {
    foreach ($suffix in '.png','.png.mcmeta','_glowmask.png') {
        $files += "textures/entity/candle_warrior_$color$suffix"
    }
}
foreach ($file in $files) {
    if (!(Test-Path -LiteralPath "$resources/assets/bellknight/$file")) {throw "Missing $file"}
}
& "$jdk/javac.exe" -encoding UTF-8 -proc:none --release 21 -classpath $classpath -d $classes $javaFiles
if ($LASTEXITCODE) {throw "javac failed: $LASTEXITCODE"}
$jar = "$dist/bellknight-0.3.0-neoforge-1.21.1.jar"
& "$jdk/jar.exe" --create --file $jar -C $classes . -C $resources .
if ($LASTEXITCODE) {throw "jar failed: $LASTEXITCODE"}
Get-Item -LiteralPath $jar | Select-Object FullName,Length
