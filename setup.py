# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
"""Prepares Grimlore on this computer:  python setup.py
Makes a private Python in .venv, installs what the engine needs there, looks for the other programs and says what is missing.
Nothing outside this folder is changed. Run it again at any time."""
import os, subprocess, sys, venv
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, '.venv'); PY = os.path.join(V, *(('Scripts', 'python.exe') if os.name == 'nt' else ('bin', 'python')))
def run(c):
    if subprocess.call(c): sys.exit('\nThe download stopped. Check the internet connection and run  python setup.py  again; finished parts are kept.')
def main():
    if not (3, 10) <= sys.version_info[:2] <= (3, 13): sys.exit(f'Python 3.10 to 3.13 is needed, this one is {sys.version.split()[0]}. On Windows try:  py -3.12 setup.py')
    if not os.path.exists(PY): print('making a private Python in .venv', flush=True); venv.create(V, with_pip=True)
    print('installing the Python parts, about 1 GB on the disk, a few minutes', flush=True); pip = [PY, '-m', 'pip', 'install', '--disable-pip-version-check', '--timeout', '30', '--retries', '10']
    if sys.platform.startswith('linux'): run(pip + ['torch==2.8.0', 'torchaudio==2.8.0', '--index-url', 'https://download.pytorch.org/whl/cpu'])
    run(pip + ['-r', os.path.join(HERE, 'requirements.txt')])
    print(flush=True); sys.exit(subprocess.call([PY, os.path.join(HERE, 'engine', 'grimlore.py'), 'doctor']))
if __name__ == '__main__': main()
