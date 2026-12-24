# Maintainer: Snake Neon Contributors
pkgname=snake-neon
pkgver=1.0.0
pkgrel=1
pkgdesc="Native GTK3 + Cairo Snake game with integrated GUI, Neon/Classic themes, and synth audio"
arch=('any')
url="https://github.com/realbylat3241/snake-neon-arch"
license=('MIT')
depends=(
    'python'
    'python-gobject'
    'python-cairo'
    'gtk3'
    'hicolor-icon-theme'
)
optdepends=(
    'pipewire-audio: sound effects via pw-play (default on Arch Linux)'
    'libpulse: sound effects via paplay'
    'alsa-utils: sound effects via aplay'
)
source=()

check() {
    cd "$startdir"
    PYTHONPATH=src python3 -m unittest discover -s tests -v
}

package() {
    cd "$startdir"
    make DESTDIR="$pkgdir" PREFIX=/usr install
    install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
}
