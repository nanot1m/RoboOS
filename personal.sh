#!/bin/zsh
set -eu
cd "${0:A:h}"
app="$PWD/work/RoboPersonal.app"
mkdir -p "$app/Contents/MacOS"
cat > "$app/Contents/Info.plist" <<'PLIST'
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>RoboPersonal</string>
<key>CFBundleIdentifier</key><string>local.roboos.personal</string>
<key>CFBundleName</key><string>RoboPersonal</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>LSUIElement</key><true/>
<key>NSAppleEventsUsageDescription</key><string>Робо проверяет число непрочитанных входящих Gmail в Почте по вашему запросу.</string>
<key>NSCalendarsFullAccessUsageDescription</key><string>Робо читает время и названия ближайших событий по вашему запросу.</string>
</dict></plist>
PLIST
swiftc -O core/Personal.swift -o "$app/Contents/MacOS/RoboPersonal"
codesign --force --sign - "$app"
