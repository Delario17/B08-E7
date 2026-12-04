"""Personal E13/E14 rehearsal. Cross-group acceptance remains the leader's task."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

SID = '241250008'
ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'data' / (SID + '-e13e14')
WORK = ROOT / 'work' / (SID + '-e13e14')
IMAGE = 'course-e11e12:' + SID
COMPOSE = ['docker', 'compose', '-f', 'labs/e13e14/compose.yaml', '-p', 'e14-' + SID]


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(argv, log=None, expected=0, cwd=ROOT, env=None, timeout=900):
    p = subprocess.run([str(x) for x in argv], cwd=cwd, env=env, capture_output=True,
                       text=True, timeout=timeout)
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(p.stdout + p.stderr, encoding='utf-8')
        log.with_suffix(log.suffix + '.exit').write_text(str(p.returncode) + '\n')
    if expected is not None and p.returncode != expected:
        raise RuntimeError(f'{argv[:3]}: exit {p.returncode}; expected {expected}; see {log}')
    return p.stdout.strip()


def cp(path):
    return '/course/' + path.relative_to(ROOT).as_posix()


def git(repo, *args):
    return run(['git', *args], cwd=repo)


def commit(repo, message):
    git(repo, 'add', '.')
    git(repo, 'commit', '-m', message)
    return git(repo, 'rev-parse', 'HEAD')


def container(*args):
    return ['docker', 'run', '--rm', '--network', 'none', '--cap-add', 'SYS_PTRACE',
            '--user', f'{os.getuid()}:{os.getgid()}', '-e', 'HOME=/tmp',
            '-e', 'PYTHONPATH=/course/labs/e11e12:/course/labs/e8e10:/course/labs/e11e12/vendor:/app',
            '-v', str(ROOT) + ':/course', '-w', '/course', IMAGE, *args]


def env_compose():
    env = dict(os.environ, E14_ROOT=str(ROOT), E14_IMAGE=IMAGE,
               E14_RUN_AS=f'{os.getuid()}:{os.getgid()}',
               E14_DOCKER_GID=str(Path('/var/run/docker.sock').stat().st_gid))
    for role, port in zip(('BUILDCHECKER', 'ECHECKER', 'DRAFT', 'MDFIXER'), range(20481, 20485)):
        env['E14_' + role + '_PORT'] = str(port)
    return env


def verify_result(folder, success=True):
    result = read(folder / 'result.json')
    assert result['status'] == ('SUCCEEDED' if success else 'FAILED'), result
    prefix = 'artifact://' + result['job_id'] + '/'
    for item in result['artifacts']:
        name = item['uri']
        if result['schema_version'] == 'e11e12-1':
            assert name.startswith(prefix)
            name = name[len(prefix):]
        path = (folder / name).resolve()
        assert path.is_relative_to(folder.resolve())
        assert sha(path) == item['sha256'] and path.stat().st_size == item['bytes'], path
    for item in result['stages']:
        name = item['name']
        path = folder / (name + '.json')
        assert sha(path) == item['artifact']['sha256']
        envelope = read(path)
        assert (envelope['job_id'], envelope['trace_id']) == (result['job_id'], result['trace_id'])
        assert envelope['status'] == 'SUCCEEDED'
        assert envelope['commit'] == result['base_commit' if name == 'full-check' else 'target_commit']
    if success:
        assert [s['name'] for s in result['stages']] == ['draft', 'full-check', 'incremental-check', 'repair', 'recheck']
        if result['schema_version'] == 'e11e12-1':
            repair, recheck = read(folder / 'repair.json'), read(folder / 'recheck.json')
            assert repair['data']['input_report']['sha256'] == sha(folder / 'incremental-check.json')
            assert recheck['data']['validation']['accepted']
            assert not any(f['type'] == 'MISSING' for f in recheck['data']['findings'])
        else:
            increment = read(folder / 'incremental-check.json')['data']
            assert increment['sha256'] == sha(folder / 'incremental/incremental-check.json')
            assert read(folder / 'repair.json')['data']['validation']['accepted']
            assert read(folder / 'recheck.json')['data']['remaining_missing'] == 0
    return {k: result[k] for k in ('status', 'job_id', 'trace_id', 'schema_version')} | {'artifact_count': len(result['artifacts'])}


def prepare():
    if DATA.exists():
        raise RuntimeError('Preserve existing data; do not overwrite it')
    DATA.mkdir(parents=True)
    WORK.mkdir(parents=True, exist_ok=True)
    source = ROOT / 'data/241250008-e11-direct/repo'
    repo = DATA / 'repo'
    run(['git', 'clone', '--no-hardlinks', source, repo], WORK / 'prepare-clone.log')
    git(repo, 'config', 'user.name', SID)
    git(repo, 'config', 'user.email', SID + '@student.example.invalid')
    git(repo, 'switch', '-c', 'e13-calibration')
    (repo / 'main.c').write_text('#include <stdio.h>\n#include "config.h"\nint helper(void);\nint main(void){printf("%d\\n",VALUE+helper());return 0;}\n')
    (repo / 'helper.c').write_text('int helper(void){int sample=7, zero=7;return sample>zero?sample-zero:0;}\n')
    (repo / 'extra.h').write_text('#define SENSOR_RAW 7\n#define SENSOR_ZERO 7\n')
    (repo / 'README.md').write_text('Personal maintained calibration exercise, evolved from the course C/Make fixture.\nBase uses hard-coded sensor calibration; target moves calibration to extra.h.\nExpected signal: VALUE + max(SENSOR_RAW-SENSOR_ZERO,0).\nMissing header prerequisites are intentional fault inputs for MDFixer.\nRun python3 test_calibration.py for equal, positive, negative and VALUE cases.\n')
    test = '''import pathlib, subprocess, tempfile, shutil
root = pathlib.Path(__file__).resolve().parent
def command(args, p):
    return subprocess.check_output(args, cwd=p, text=True).strip()
with tempfile.TemporaryDirectory() as d:
    p = pathlib.Path(d)/'project'
    shutil.copytree(root,p,ignore=shutil.ignore_patterns('.git','app','*.o'))
    cases=[(7,7,1,1),(10,7,1,4),(4,7,1,1),(7,7,2,2)]
    parameterized = '#include "extra.h"' in (p/'helper.c').read_text()
    for raw,zero,value,expected in cases if parameterized else [cases[0],cases[3]]:
        (p/'extra.h').write_text(f'#define SENSOR_RAW {raw}\\n#define SENSOR_ZERO {zero}\\n')
        (p/'config.h').write_text(f'#define VALUE {value}\\n')
        command(['make','clean'],p);command(['make','app'],p)
        actual=command(['./app'],p)
        assert actual==str(expected),(raw,zero,value,actual,expected)
        print(raw,zero,value,actual,'PASS')
'''
    (repo / 'test_calibration.py').write_text(test)
    base = commit(repo, '241250008 E13 maintain sensor calibration and executable tests')
    run(container('python3', cp(repo / 'test_calibration.py')), WORK / 'project-base-tests.log')
    (repo / 'helper.c').write_text('#include "extra.h"\nint helper(void){int delta=SENSOR_RAW-SENSOR_ZERO;return delta>0?delta:0;}\n')
    target = commit(repo, '241250008 E13 parameterize calibration through a new header dependency')
    run(container('python3', cp(repo / 'test_calibration.py')), WORK / 'project-target-tests.log')
    shutil.copyfile(ROOT / 'data/241250008-e11-direct/candidate.Dockerfile', DATA / 'candidate.Dockerfile')
    request = dict(mode='e12', repo=cp(repo), base=base, target=target,
                   candidate=cp(DATA / 'candidate.Dockerfile'), expected_output='1', build_timeout=600)
    save(DATA / 'own.json', request)
    sample = read(ROOT / 'data/241250008-e12-sample.json') | dict(repo=cp(repo), candidate=cp(DATA / 'candidate.Dockerfile'))
    save(DATA / 'sample.json', sample)
    save(DATA / 'timeout.json', request | {'build_timeout': 0.01})
    save(DATA / 'failed.json', request | {'base': '0' * 40})
    manifest = dict(student=SID, name='盛浩宇', source='course-evolved personally maintained sensor calibration exercise',
                    upstream_e11_target=git(source, 'rev-parse', 'HEAD'), base=base, target=target,
                    candidate_sha256=sha(DATA / 'candidate.Dockerfile'),
                    limitation='top-level main.c/helper.c explicit Make rules; local rehearsal, not A-group acceptance',
                    source_changes=['calibration arithmetic with a clamp', 'new header dependency', 'four executable behavior cases'])
    save(DATA / 'dataset.json', manifest)
    git(repo, 'bundle', 'create', str(DATA / 'project.bundle'), '--all')
    run(['docker', 'image', 'inspect', IMAGE], WORK / 'teaching-image-inspect.json')
    run(['git', 'log', '-5', '--format=fuller', '--stat'], WORK / 'implementation-source.log')
    print(json.dumps(manifest, ensure_ascii=False), flush=True)


def restore():
    """Recreate the exact input SHAs from the PR's bundle on a fresh personal checkout."""
    if DATA.exists():
        raise RuntimeError('Preserve existing data; use a fresh personal checkout')
    inputs = ROOT / 'docs/students/241250008/e13-e14/inputs'
    DATA.mkdir(parents=True)
    WORK.mkdir(parents=True, exist_ok=True)
    run(['git', 'bundle', 'verify', inputs / 'project.bundle'], WORK / 'restore-bundle.log')
    run(['git', 'clone', '--no-hardlinks', inputs / 'project.bundle', DATA / 'repo'], WORK / 'restore-clone.log')
    for filename in ('dataset.json', 'candidate.Dockerfile', 'own.json', 'sample.json', 'timeout.json', 'failed.json'):
        shutil.copyfile(inputs / filename, DATA / filename)
    request = read(DATA / 'own.json')
    assert git(DATA / 'repo', 'rev-parse', request['base'] + '^{commit}') == request['base']
    assert git(DATA / 'repo', 'rev-parse', request['target'] + '^{commit}') == request['target']
    assert sha(DATA / 'candidate.Dockerfile') == read(DATA / 'dataset.json')['candidate_sha256']
    print('INPUTS_RESTORED', request['target'], flush=True)


def pipeline(request, name, expected=0):
    run(['python3', 'run_e11e12.py', 'run', '--request', request.relative_to(ROOT),
         '--out', (WORK / name).relative_to(ROOT)], WORK / (name + '-console.log'), expected=expected)


def leftover(name):
    # Read-only process and container inventory. Never stop shared resources.
    text = run(['ps', '-eo', 'pid,args'])
    matches = [line for line in text.splitlines() if 'docker build' in line and name in line]
    listing = run(['docker', 'ps', '--no-trunc', '--format', '{{.ID}} {{.Image}} {{.Status}}'])
    inner = read(WORK / name / 'draft-build/result.json')
    tags = [a['tag'] for a in inner['attempts']]
    assert not matches and not any(tag in listing for tag in tags)
    cid = WORK / name / 'draft-build/verify-container-id.txt'
    if cid.exists():
        assert cid.read_text().strip() not in listing
    save(WORK / (name + '-leftovers.json'), dict(matching_build_clients=matches, running_containers=listing.splitlines(),
                                               task_image_tags=tags, verify_container_started=cid.exists()))


def rollback():
    sys.path.insert(0, str(ROOT / 'labs/e8e10'))
    from lab import scan, patch, validate
    folder = WORK / 'c5'
    folder.mkdir()
    repo = folder / 'source'
    run(['git', 'clone', '--no-hardlinks', DATA / 'repo', repo], folder / 'clone.log')
    before = git(repo, 'rev-parse', 'HEAD')
    before_bytes = {x: sha(repo / x) for x in git(repo, 'ls-files').splitlines()}
    diff, _ = patch(repo, scan(repo))
    good = folder / 'candidate.patch'
    good.write_text(diff)
    verdict = validate(repo, good, folder / 'reject-test', fail_test=True)
    invalid = folder / 'invalid.patch'
    invalid.write_text('intentionally invalid patch\n')
    verdict2 = validate(repo, invalid, folder / 'reject-patch')
    after = git(repo, 'rev-parse', 'HEAD')
    after_bytes = {x: sha(repo / x) for x in git(repo, 'ls-files').splitlines()}
    assert all(not v['accepted'] and v['rollback'] and v['source_unchanged'] for v in (verdict, verdict2))
    assert before == after and before_bytes == after_bytes
    save(folder / 'source-integrity.json', dict(before_commit=before, after_commit=after,
         before_files=before_bytes, after_files=after_bytes, clean=not git(repo, 'status', '--porcelain')))


def local():
    run(['python3', 'run_e11e12.py', 'test'], WORK / 'e11e12-tests.log')
    run(['python3', '-m', 'unittest', 'discover', '-s', 'labs/e13e14/tests', '-p', 'test_*.py', '-v'], WORK / 'e13e14-tests.log')
    # Own freshly generated fixed report; never claim that this is received from A.
    run(container('python3', '-c', 'import json;from pathlib import Path;from lab import scan;'
        'p=Path("/course/data/241250008-e13e14/repo");r=scan(p);'
        'Path("/course/data/241250008-e13e14/fixed-md.json").write_text(json.dumps(dict(schema_version="e11e12-1",kind="fixed-md",status="SUCCEEDED",commit=r["commit"],data=r))+"\\n")'), WORK / 'fixed-report-creation.log')
    fixed = DATA / 'fixed-md.json'
    req = read(DATA / 'own.json') | dict(mode='e11-b', fixed_report=cp(fixed), fixed_report_sha256=sha(fixed))
    stale = DATA / 'stale-md.json'
    old = read(fixed)
    save(stale, old | {'commit': read(DATA / 'own.json')['base']})
    save(DATA / 'c2.json', req | dict(fixed_report=cp(stale), fixed_report_sha256=sha(stale)))
    tampered = DATA / 'tampered-md.json'
    tampered.write_bytes(fixed.read_bytes() + b'\n')
    save(DATA / 'c3.json', req | dict(fixed_report=cp(tampered)))
    save(WORK / 'report-bytes.json', dict(original_sha256=sha(fixed), stale_sha256=sha(stale), tampered_sha256=sha(tampered)))
    for case, code in (('c2', 'STALE_REPORT'), ('c3', 'ARTIFACT_HASH_MISMATCH')):
        pipeline(DATA / (case + '.json'), case, 1)
        r = read(WORK / case / 'result.json')
        assert r['status'] == 'FAILED' and r['error']['code'] == code
        verify_result(WORK / case, False)
    pipeline(DATA / 'timeout.json', 'c4-timeout', 1)
    assert read(WORK / 'c4-timeout/result.json')['error']['code'] == 'DRAFT_FAILED'
    assert read(WORK / 'c4-timeout/draft-build/result.json')['status'] == 'TIMED_OUT'
    leftover('c4-timeout')
    run(container('python3', 'scripts/students/241250008/e13_e14_lab.py', 'rollback'), WORK / 'c5-console.log')
    c6 = WORK / 'c6'
    c6.mkdir()
    probe = c6 / 'probe.log'
    probe.write_text('api_key = "' + 'sk-' + 'demo1234567890abcdefghijk' + '"\n')
    before = sha(probe)
    run(['python3', 'labs/e13e14/scan_runtime_logs.py', probe], c6 / 'hit-scan.txt', 1)
    probe.write_text('probe completed; clean content\n')
    after = sha(probe)
    run(['python3', 'labs/e13e14/scan_runtime_logs.py', probe], c6 / 'clean-scan.txt')
    save(c6 / 'content-hashes.json', dict(before_sha256=before, after_sha256=after, hit_exit=1, clean_exit=0))
    pipeline(DATA / 'failed.json', 'c7-failed', 1)
    pipeline(DATA / 'own.json', 'c7-recovered')
    bad, good = verify_result(WORK / 'c7-failed', False), verify_result(WORK / 'c7-recovered')
    assert bad['job_id'] != good['job_id'] and bad['trace_id'] != good['trace_id']
    save(WORK / 'c7-isolation.json', dict(failed=bad, recovered=good))
    print('LOCAL_PREFLIGHT_PASS', flush=True)


def api():
    folder = WORK / 'c8-api'
    folder.mkdir()
    name = 'e13-api-' + SID
    socket = ['--group-add', str(Path('/var/run/docker.sock').stat().st_gid), '-v', '/var/run/docker.sock:/var/run/docker.sock']
    args = container('python3', 'labs/e11e12/server.py', '--host', '0.0.0.0')
    args.remove('--rm')
    args[2:2] = ['-d', '--name', name, '-p', '127.0.0.1:20485:8080']
    i = args.index('--network')
    args[i + 1] = 'bridge'
    args[3:3] = socket
    run(args, folder / 'start.log')
    def http(path, value=None):
        req = urllib.request.Request('http://127.0.0.1:20485' + path,
              data=None if value is None else json.dumps(value).encode(),
              headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)
    try:
        for _ in range(30):
            try:
                if http('/health')[0] == 200:
                    break
            except OSError:
                time.sleep(1)
        request = read(DATA / 'own.json') | {'mode': 'e11-a'}
        body = dict(input=request, idempotency_key=SID + '-e13-' + str(time.time_ns()))
        code1, first = http('/v1/jobs', body)
        code2, repeated = http('/v1/jobs', body)
        conflict = body | {'input': request | {'base': '0' * 40}}
        code3, third = http('/v1/jobs', conflict)
        assert (code1, code2, code3) == (202, 202, 409)
        assert first['job_id'] == repeated['job_id'] and third['error'] == 'IDEMPOTENCY_CONFLICT'
        jid = first['job_id']
        for _ in range(180):
            _, state = http('/v1/jobs/' + jid)
            if state['status'] in ('SUCCEEDED', 'FAILED', 'TIMED_OUT'):
                break
            time.sleep(1)
        assert state['status'] == 'SUCCEEDED', state
        _, result = http('/v1/jobs/' + jid + '/artifacts')
        save(folder / 'http-responses.json', dict(first=dict(http=code1, body=first),
             repeat=dict(http=code2, body=repeated), conflict=dict(http=code3, body=third), final=state))
        save(folder / 'result.json', result)
        save(folder / 'request.json', body)
    finally:
        run(['docker', 'logs', name], folder / 'server.log')
        run(['docker', 'stop', name], folder / 'stop.log')
        run(['docker', 'inspect', name], folder / 'stopped-inspect.json')
        run(['docker', 'rm', name], folder / 'remove.log')
    print('HTTP_IDEMPOTENCY_PASS', jid, flush=True)


def compose():
    env = env_compose()
    run(COMPOSE + ['config', '--quiet'], WORK / 'compose-config.log', env=env)
    run(COMPOSE + ['up', '-d', '--wait', '--wait-timeout', '90'], WORK / 'compose-up.log', env=env)
    try:
        run(COMPOSE + ['ps', '--format', 'json'], WORK / 'compose-healthy.json', env=env)
        checks = {}
        for request, name, expected in [('sample', 'e14-compose-sample', 0), ('own', 'e14-compose-own', 0),
                                       ('timeout', 'e14-compose-timeout', 1), ('own', 'e14-compose-recovered', 0)]:
            run(['python3', 'labs/e13e14/orchestrate.py', '--request', DATA / (request + '.json'),
                 '--out', WORK / name], WORK / (name + '-console.log'), expected, env=env)
            checks[name] = verify_result(WORK / name, expected == 0)
            if expected:
                assert read(WORK / name / 'draft-build/result.json')['status'] == 'TIMED_OUT'
                leftover(name)
        assert checks['e14-compose-timeout']['job_id'] != checks['e14-compose-recovered']['job_id']
        assert checks['e14-compose-timeout']['trace_id'] != checks['e14-compose-recovered']['trace_id']
        save(WORK / 'compose-verification.json', checks)
    finally:
        run(COMPOSE + ['logs', '--no-color'], WORK / 'compose-services.log', env=env)
        run(COMPOSE + ['down'], WORK / 'compose-down.log', env=env)
        run(COMPOSE + ['ps', '--all', '--format', 'json'], WORK / 'compose-after-down.json', env=env)
    print('FOUR_SERVICES_PASS', flush=True)


def single():
    pipeline(DATA / 'sample.json', 'e14-single-sample')
    print(json.dumps(verify_result(WORK / 'e14-single-sample')), flush=True)


def scan():
    run(['python3', 'scripts/secret_scan.py', '.', '--history', '--image', IMAGE], WORK / 'source-history-image-scan.log')
    run(['python3', 'labs/e13e14/scan_runtime_logs.py', WORK], WORK / 'runtime-scan.log')
    # Any names collected here are personal resources. No deletion is performed.
    listing = run(['docker', 'ps', '-a', '--filter', 'label=com.docker.compose.project=e14-' + SID,
                   '--format', '{{.ID}} {{.Names}} {{.Status}}'])
    assert not listing
    save(WORK / 'completion.json', dict(personal_preflight='PASS', cross_group='DEFERRED_TO_LEADER',
         teacher_hidden_tests='PENDING_TEACHER', release='CANDIDATE_PENDING', compose_containers_remaining=listing))
    print('SCANS_PASS', flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', choices=['prepare', 'restore', 'local', 'rollback', 'api', 'single', 'compose', 'scan'])
    a = p.parse_args()
    if os.name != 'posix' or (str(ROOT) != '/course' and not ROOT.is_relative_to(Path('/root') / SID)):
        p.error('Run only in the personal server checkout or its /course container mount')
    globals()[a.stage]()
