import sys
sys.path.insert(0, r'D:\AINOC')

from agent.factory import build_connectors
conns = build_connectors()
for key in ['siem', 'identity', 'endpoint', 'intel', 'ticketing', 'alert_source']:
    print(f"{key}: {type(conns[key]).__name__}")