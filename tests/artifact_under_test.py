"""Select the explicit trial artifact while retaining stable-test defaults."""
import os
from pathlib import Path


def package_path(root, stable_version):
    selected = os.environ.get('AWQATI_TEST_PACKAGE')
    path = Path(selected).resolve() if selected else root / 'dist' / f'awqati-{stable_version}.nvda-addon'
    if not path.is_file():
        raise FileNotFoundError('Build or select the package before testing: ' + str(path))
    return path
