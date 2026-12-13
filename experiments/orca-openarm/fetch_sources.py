from pathlib import Path
import json
import subprocess

HERE = Path(__file__).resolve().parent

def fetch():
    folder = HERE.parents[1] / 'work/orca-openarm/upstream'
    folder.mkdir(parents=True, exist_ok=True)
    for name, spec in json.loads((HERE / 'sources.lock.json').read_text())['repositories'].items():
        if name == 'piano_reference':
            continue
        target = folder / name
        existing=target.exists()
        if not existing:
            subprocess.run(['git', 'clone', '--no-checkout', spec['url'], str(target)], check=True)
        else:
            dirty = subprocess.check_output(['git', '-C', str(target), 'status', '--porcelain'], text=True)
            if dirty:
                raise RuntimeError(f'Upstream checkout has local changes: {target}')
        subprocess.run(['git', '-C', str(target), 'checkout', '--detach', spec['commit']], check=True)
        print(name, spec['commit'])
    return folder

if __name__ == '__main__':
    fetch()
