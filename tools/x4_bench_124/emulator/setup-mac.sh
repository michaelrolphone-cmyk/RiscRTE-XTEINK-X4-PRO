#!/bin/bash
# Run from a checkout, pointing at an extracted X4 Pro offline kit.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
home=${X4_UI_HOME:-"$HOME/Developer/RiscRTE-X4-UI"}
kit=${1:-"$home/input"}
test "$(uname -sm)" = "Darwin arm64" || { echo 'Requires Apple silicon macOS'; exit 1; }
test -f "$kit/verify_x4.py" || { echo 'Pass the extracted 0.1.124 kit directory'; exit 1; }
kit=$(cd "$kit" && pwd)
mkdir -p "$home"/{runs,input/evidence}
home=$(cd "$home" && pwd)
cd "$home"
if [ "$(cd "$kit" && pwd)" != "$PWD/input" ]; then
    cp "$kit"/{factory-candidate-erases-data-0x0.bin,X4-0.1.124-Complete-SD-Keep-Existing.zip} input/
    cp "$kit"/evidence/*.json input/evidence/
    cp "$kit/verify_x4.py" input/
fi
echo "595195647a24a54db70b1ace8655bf53093305ea3a348dcf208d9dce1be98b0a  input/verify_x4.py" | shasum -a 256 -c -
python3 -B input/verify_x4.py
if [ "$here" != "$PWD" ]; then
    cp "$here"/{*.patch,x4_ui.py,run-ui,README.md} .
fi
checkout() {
    if [ ! -d "$2/.git" ]; then
        git init -q "$2"
        git -C "$2" fetch -q --depth=1 "https://github.com/$1.git" "$3"
        git -C "$2" checkout -q --detach FETCH_HEAD
    fi
    test "$(git -C "$2" rev-parse HEAD)" = "$3" || { echo "Unexpected revision in $2"; exit 1; }
}
checkout PewPewzxc/reader-simulator reader-simulator 1a931dd72427ef0ca96d757d77a588ac14b0f52e
checkout serialx/eink-qemu engine-src 08ab82fc6a74e6dbde3aac9cd118f7191b543261
if ! test -x eink-qemu.app/Contents/MacOS/eink-qemu; then
    curl -fLsS --retry 2 https://github.com/serialx/eink-qemu/releases/download/0.9.3/eink-qemu-desktop-0.9.3-aarch64-apple-darwin.dmg -o desktop.dmg
    echo '7889e989ed953df6a55c8e192c29ba7b4693439d2a761bb78f305715675e4734  desktop.dmg' | shasum -a 256 -c -
    mkdir -p mount
    hdiutil attach -nobrowse -readonly -mountpoint "$PWD/mount" desktop.dmg
    trap 'hdiutil detach "$PWD/mount"' EXIT
    ditto mount/eink-qemu.app eink-qemu.app
fi
test -x buildenv/bin/python3 || python3 -m venv buildenv
. buildenv/bin/activate
python3 -m pip install -q ninja meson pycotap packaging Pillow
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALL_CLEANUP=1
for formula in pkgconf glib pixman libpng libgcrypt; do
    test -d "/opt/homebrew/opt/$formula" || brew install --formula "$formula"
done
export PKG_CONFIG_PATH="/opt/homebrew/lib/pkgconfig:/opt/homebrew/share/pkgconfig:/opt/homebrew/opt/libgcrypt/lib/pkgconfig:/opt/homebrew/opt/libgpg-error/lib/pkgconfig:/opt/homebrew/opt/glib/lib/pkgconfig:/opt/homebrew/opt/libffi/lib/pkgconfig"
for patch in x4-gpio.patch cw2017.patch; do
    if ! git -C engine-src apply --reverse --check "$home/$patch" 2>/dev/null; then
        git -C engine-src apply "$home/$patch"
    fi
done
mkdir -p engine-src/build
cd engine-src/build
../configure --target-list=xtensa-softmmu --enable-gcrypt --enable-png --disable-slirp --disable-sdl --disable-gnutls --disable-strip --disable-user --disable-capstone --disable-vnc --disable-gtk --disable-docs --disable-werror --disable-tools --python="$home/buildenv/bin/python3"
ninja -j6 qemu-system-xtensa
cd "$home"
chmod +x run-ui
echo "Installed at $home. Run ./run-ui"
