#!/bin/bash
# Build Zentrend.app and install it in ~/Applications, with a shortcut on the Desktop.
# Needs uv, pnpm and the Xcode command line tools. Options: --no-desktop, --dock (adds it to the Dock, which restarts).
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
out="$root/mac/build"
app="$out/Zentrend.app"
dest="$HOME/Applications/Zentrend.app"

command -v swiftc >/dev/null || { echo "swiftc is missing: run xcode-select --install"; exit 1; }
(cd "$root/backend" && uv sync --quiet)
(cd "$root/web" && pnpm install --silent --frozen-lockfile && pnpm build >/dev/null)

rm -rf "$out"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
swiftc -O -o "$out/icon" "$root/mac/icon.swift"
"$out/icon" "$root/web/public/icon.svg" "$out/Zentrend.iconset"
iconutil -c icns -o "$app/Contents/Resources/Zentrend.icns" "$out/Zentrend.iconset"
swiftc -O -swift-version 5 -o "$app/Contents/MacOS/Zentrend" "$root/mac/Zentrend.swift"

plist="$app/Contents/Info.plist"
cat > "$plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Zentrend</string>
  <key>CFBundleDisplayName</key><string>Zentrend</string>
  <key>CFBundleIdentifier</key><string>app.zentrend.desktop</string>
  <key>CFBundleExecutable</key><string>Zentrend</string>
  <key>CFBundleIconFile</key><string>Zentrend</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>2.0.0</string>
  <key>CFBundleVersion</key><string>2</string>
  <key>CFBundleLocalizations</key><array><string>fr</string><string>en</string></array>
  <key>LSMinimumSystemVersion</key><string>13.0</string>
  <key>LSApplicationCategoryType</key><string>public.app-category.business</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
P
plutil -insert ZentrendHome -string "$root" "$plist"
codesign --force --sign - "$app"

mkdir -p "$HOME/Applications"
rm -rf "$dest"
cp -R "$app" "$dest"
echo "Installed: $dest"

link="$HOME/Desktop/Zentrend.app"
if [[ " $* " != *" --no-desktop "* ]]; then
  if [[ -e "$link" && ! -L "$link" ]]; then echo "Desktop shortcut skipped: $link already exists"; else ln -sfn "$dest" "$link" && echo "Shortcut: $link"; fi
fi
if [[ " $* " == *" --dock "* ]] && ! defaults read com.apple.dock persistent-apps | grep -q "Zentrend.app"; then
  defaults write com.apple.dock persistent-apps -array-add "<dict><key>tile-data</key><dict><key>file-data</key><dict><key>_CFURLString</key><string>$dest</string><key>_CFURLStringType</key><integer>0</integer></dict></dict></dict>"
  killall Dock
  echo "Added to the Dock"
fi
