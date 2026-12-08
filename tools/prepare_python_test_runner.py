"""Prepare a project-local copy of embedded Python that honors PYTHONPATH.

No package installation or system configuration changes are made.
"""
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'development_baseline/python-3.13.15'
TARGET = ROOT / 'development_baseline/python-test-runner'
if not TARGET.exists():
    shutil.copytree(SOURCE, TARGET, ignore=shutil.ignore_patterns('*._pth', '__pycache__'))
if list(TARGET.glob('*._pth')):
    raise RuntimeError('Test interpreter unexpectedly has isolated _pth configuration')
subprocess.run([str(TARGET / 'python.exe'), '-S', '-c',
    'import sys; assert not sys.flags.isolated; print("Local test interpreter ready; isolated=0")'], check=True)
