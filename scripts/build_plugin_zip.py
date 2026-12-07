#!/usr/bin/env python3
"""
Valida sintaxis PHP (si PHP está instalado) y empaqueta el plugin
WordPress/WooCommerce en dist/pey-codi-woocommerce.zip listo para instalar.
"""

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = ROOT / "wordpress-plugin" / "pey-codi-woocommerce"
DIST_DIR = ROOT / "dist"
ZIP_PATH = DIST_DIR / "pey-codi-woocommerce.zip"


def find_php() -> str | None:
    for candidate in (shutil.which("php"), r"E:\XAMPP\php\php.exe"):
        if candidate and Path(candidate).exists():
            return str(candidate)
    return None


def main() -> int:
    php_bin = find_php()
    php_files = sorted(PLUGIN_DIR.rglob("*.php"))
    if php_bin:
        for php_file in php_files:
            res = subprocess.run([php_bin, "-l", str(php_file)], capture_output=True, text=True)
            if res.returncode != 0:
                print(res.stdout, res.stderr, file=sys.stderr)
                return res.returncode
            print(res.stdout.strip())
    else:
        print("PHP CLI not found; skipping php -l")

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(PLUGIN_DIR.rglob("*")):
            if file_path.is_file():
                arcname = Path("pey-codi-woocommerce") / file_path.relative_to(PLUGIN_DIR)
                zf.write(file_path, arcname.as_posix())

    print(f"Built plugin package: {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
