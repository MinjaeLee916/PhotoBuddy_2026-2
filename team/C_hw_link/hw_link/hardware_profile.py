"""Current hardware facts and explicit bench-test scope; no sensor measurements."""
import json
import os
from pathlib import Path
# Shared with the firmware branch: <repo>/config/hardware-r21_4.json (PB_HW_PROFILE overrides, e.g. Plan B).
DEFAULT_PROFILE=Path(__file__).resolve().parents[1]/'config/hardware-r21_4.json'
PROFILE=json.loads(Path(os.environ.get('PB_HW_PROFILE') or DEFAULT_PROFILE).read_text(encoding='utf-8'))
AXES=frozenset(('pan','tilt','lift','lock','drive'))

def verified_axes():
    raw=os.environ.get('PB_VERIFIED_AXES','')
    values={x.strip() for x in raw.split(',') if x.strip()}
    if not values <= AXES:raise RuntimeError('PB_VERIFIED_AXES 축 이름 오류')
    return values

def require_axis(command):
    axis={'PAN':'pan','TILT':'tilt','Z':'lift','LOCK':'lock','UNLOCK':'lock','REFERENCE':'lift','DRIVE':'drive'}.get(command.split()[0])
    required={axis} if axis else set()
    if axis=='lift':required.add('lock')
    if required-verified_axes():raise RuntimeError('실물 축 시험 미확인: '+','.join(sorted(required-verified_axes())))

def snapshot():
    return {'revision':PROFILE['revision'],'package':PROFILE['package']['name'],'status':PROFILE['status'],
            'verified_axes':sorted(verified_axes()),'pins':PROFILE['pins'],
            'servo_supply':PROFILE['servo_supply'],'power_off_rule':PROFILE['power_loss']['power_off_rule'],
            'records':PROFILE['records'],'open_items':PROFILE['open_items']}
