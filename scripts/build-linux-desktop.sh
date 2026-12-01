#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$root"
target=x86_64-unknown-linux-gnu
python_version=3.11.16
config=src-tauri/tauri.package-linux.conf.json
desktop="$root/apps/desktop"
engine="$root/services/pdf-engine"

die() { printf '%s\n' "$*" >&2; exit 1; }

[[ $# == 0 || ( $# == 1 && $1 == --deb-only ) ]] || die "Usage : $0 [--deb-only]"

for tool in lsb_release node npm rustc cargo uv pkg-config cc ld objdump dpkg-deb sha256sum; do
    command -v "$tool" >/dev/null || die "Outil de compilation manquant : $tool"
done
[[ $(lsb_release -si) == Ubuntu && $(lsb_release -sr) == 22.04 && $(uname -m) == x86_64 ]] ||
    die "Le build de distribution doit être exécuté sur Ubuntu 22.04 x86_64."
[[ $(rustc --print host-tuple) == "$target" ]] || die "La cible Rust hôte doit être $target."
node -e 'const [major, minor] = process.versions.node.split(".").map(Number); process.exit(major >= 24 || (major === 22 && minor >= 13) ? 0 : 1)' ||
    die "Node.js 22.13+ est requis."
pkg-config --exists gtk+-3.0 webkit2gtk-4.1 librsvg-2.0 openssl ||
    die "Bibliothèques de compilation manquantes : GTK 3, WebKitGTK 4.1, librsvg ou OpenSSL."

export UV_CACHE_DIR="$root/.uv-cache"
export PYINSTALLER_CONFIG_DIR="$engine/build/pyinstaller-cache"
export CARGO_TARGET_DIR="$desktop/src-tauri/target"
export npm_config_cache="$root/.cache/npm"
mkdir -p "$CARGO_TARGET_DIR"
npm --prefix apps/web ci
npm --prefix apps/desktop ci
uv run --project "$engine" --locked --python "$python_version" python -m scripts.build-backend-sidecar

cd "$desktop"
bundles="$CARGO_TARGET_DIR/$target/release/bundle"
stamp=$(mktemp "$CARGO_TARGET_DIR/.linux-build.XXXXXX")
trap 'rm -f -- "$stamp"' EXIT

report_bundle() {
    local bundle_dir=$1 extension=$2 kind=$3
    local -a paths=()
    if [[ -d $bundle_dir ]]; then
        mapfile -d '' -t paths < <(find "$bundle_dir" -maxdepth 1 -type f -name "*.$extension" -newer "$stamp" -print0)
    fi
    [[ ${#paths[@]} == 1 ]] || return 1
    local path=${paths[0]}
    printf '%s — %s (%s octets)\n' "$kind" "$path" "$(stat -c %s "$path")"
    if [[ $kind == DEB ]]; then
        dpkg-deb --show --showformat='${Package} ${Version} ${Architecture}\n' "$path"
    else
        printf 'Version %s, cible %s\n' "$(node -p "require('./$config').version ?? require('./src-tauri/tauri.conf.json').version")" "$target"
    fi
    sha256sum "$path"
}

npm run tauri -- build --ci --target "$target" --config "$config" --bundles deb -- --locked
report_bundle "$bundles/deb" deb DEB || die "Le build n'a pas produit de nouveau paquet DEB."

if [[ ${1:-} != --deb-only ]]; then
    if ! npm run tauri -- bundle --ci --target "$target" --config "$config" --bundles appimage ||
        ! report_bundle "$bundles/appimage" AppImage AppImage; then
        printf '%s\n' "AppImage indisponible. Le paquet DEB est disponible au chemin indiqué ci-dessus." >&2
    fi
fi
