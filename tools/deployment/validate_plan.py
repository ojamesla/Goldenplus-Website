import json,sys
from planner import policy
def validate(d):
 if d.get('mode')!='offline-only' or d.get('execution_authorized') is not False or d.get('production_diff_verified') is not False:raise ValueError('offline gate')
 if d['rollback']['status']!='blocked-pending-current-production-snapshot':raise ValueError('rollback gate')
 for c in d['changes']:
  p=c['path']; a=c['action']; k=policy(p)
  if k=='reject' or (k=='protected' and a!='protected'):raise ValueError('protected path')
  if a in ('candidate-add','candidate-update') and (k!='allow' or c['after'] is None or c['after']['mode']!='100644'):raise ValueError('candidate gate')
  if a not in ('candidate-add','candidate-update','protected','review','review-delete'):raise ValueError('unknown action')
if __name__=='__main__':
 with open(sys.argv[1]) as f:validate(json.load(f))
 print('OFFLINE_RELEASE_GATE_PASS')
