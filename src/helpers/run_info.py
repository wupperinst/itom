"""
Record which ITOM version produced the files of a model run.

Each call of run.py appends one entry to output/<scenario>/run_info.yaml, so that results can be
traced back to the exact code version (release number and, where available, git commit).
"""
import datetime
import os
import platform
import subprocess
import sys

import yaml

from _version import __version__


def _git(repo_path, *args):
    '''Return the output of a git command in repo_path, or None if git or the repository is missing.'''
    try:
        out = subprocess.run(['git', '-C', repo_path] + list(args), stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, universal_newlines=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def write_run_info(output_path, repo_path, scope, config):
    '''
    Append the version information of this run to output_path/run_info.yaml.

    Code copied without its .git folder (e.g. to a server) has no commit information;
    the release number is always recorded.
    '''
    commit = _git(repo_path, 'rev-parse', 'HEAD')
    status = _git(repo_path, 'status', '--porcelain', '--untracked-files=no') if commit else None
    entry = {
        'itom_version': __version__,
        'git_commit': commit or 'unknown',
        'git_uncommitted_changes': (bool(status) if status is not None else 'unknown'),
        'scope': scope,
        'scenario': config.get('model_run_code'),
        'started': datetime.datetime.now().isoformat(timespec='seconds'),
        'python': platform.python_version(),
        'host': platform.node(),
    }
    path = os.path.join(output_path, 'run_info.yaml')
    runs = []
    if os.path.exists(path):
        with open(path) as f:
            runs = (yaml.safe_load(f) or {}).get('runs', [])
    runs.append(entry)
    with open(path, 'w') as f:
        yaml.safe_dump({'runs': runs}, f, sort_keys=False)
    return entry
