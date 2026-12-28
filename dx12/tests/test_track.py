"""Compile and run the native track timing regression test offline, without editing the checkout."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SHARED = Path('src/engine/client/library/clientSkeletalAnimation/src/shared')
TRACK = 'TrackAnimationController_Track.cpp'
# The three original files in the public SWG 2.0 client bundle, normalized to CRLF.
PINS = {
    TRACK: '67d5c646370a64fe84860b15ccde3015cc3e450cf4c20784d37bcd3575c3d8fd',
    'KeyframeSkeletalAnimation.cpp': '3dfd90e8af42f9cd01e47418efcaef1c87f7279afeaa2c621d6c5d89cd96dc33',
    'CompressedKeyframeAnimation.cpp': '2597365cf63759b4232465304c1181966fc6df1a62fe82b8f509e687b42e26a9',
}
OLD_GATE = 'else if (deltaTime >= cs_minTimeToApply)'
NEW_GATE = 'else if (deltaTime > 0.0f)'


def pinned(path):
    data = path.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
    if sha256(data).hexdigest() != PINS[path.name]:
        raise ValueError('Original source drift. Review the checkout and pin for '+path.name)
    return data.decode('latin1').replace('\r\n','\n')


def method(text, signature):
    # The source's top-level functions end with a brace in column 1.
    pattern = r'^' + re.escape(signature) + r'\([^\n]*\)\n\{\n.*?^\}'
    found = re.findall(pattern,text,re.MULTILINE|re.DOTALL)
    if len(found) != 1:
        raise ValueError('Expected one source definition of '+signature)
    return found[0]+'\n'


def without_comments(text):
    return '\n'.join(line.split('//',1)[0].rstrip() for line in text.splitlines()
                     if line.split('//',1)[0].strip())


def prepare(client, candidate, work):
    root = client/SHARED
    data = subprocess.check_output(['git','-C',str(client),'show',
        '0dc21e65c213a429628aaf3d51f2a6625c108737:'+(SHARED/'controller'/TRACK).as_posix()])
    data = data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
    if sha256(data).hexdigest() != PINS[TRACK]:
        raise ValueError('Original source mismatch')
    original = data.decode('latin1').replace('\r\n','\n')
    signature = 'void TrackAnimationController::Track::alter'
    before = method(original, signature)
    if before.count(OLD_GATE) != 1:
        raise ValueError('Missing original remaining-time check')
    after = before.replace(OLD_GATE,NEW_GATE)
    cap = 'int const cs_maxAnimationUpdatesPerFrame = 4;'
    minimum = 'float const cs_minTimeToApply = 0.005f;'
    if cap not in original or minimum not in original:
        raise ValueError('Unexpected original track limits')
    if candidate:
        data = candidate.read_bytes()
        source = data.decode('latin1').replace('\r\n','\n')
        body = method(source,signature)
        if cap not in source or without_comments(body) != without_comments(after):
            raise ValueError('Candidate must retain the retry cap and change only the remaining-time gate in alter()')
        after = body
        print('Candidate file SHA-256', sha256(data).hexdigest(),flush=True)
    else:
        print('Candidate generated in memory by replacing one condition',flush=True)
    for name,text in [('original',minimum+'\n'+cap+'\n'+before), ('candidate',cap+'\n'+after)]:
        (work/(name+'.inc')).write_text(text,encoding='latin1')
    for cls in ['KeyframeSkeletalAnimation','CompressedKeyframeAnimation']:
        text = pinned(root/'animation'/(cls+'.cpp'))
        body = method(text,'bool '+cls+'::alterSingleCycle') + method(text,'void '+cls+'::startNewCycle')
        (work/(cls+'.inc')).write_text(body,encoding='latin1')


def run(client):
    with TemporaryDirectory(prefix='track-test-') as tmp:
        work=Path(tmp)
        track=client/SHARED/'controller'/TRACK
        prepare(client,track,work)
        (work/'test.cpp').write_bytes((HERE/'test.cpp').read_bytes())
        subprocess.run(['cl','/nologo','/std:c++17','/EHsc','/W4','/WX','/MT','/O2','/fp:precise',
                        'test.cpp','/Fe:test.exe'],cwd=work,check=True,timeout=60)
        subprocess.run([work/'test.exe'],cwd=work,check=True,timeout=10)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('client',type=Path,help='Patched DX12 checkout')
    run(parser.parse_args().client.resolve())
