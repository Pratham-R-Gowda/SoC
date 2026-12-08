import sys
sys.path.insert(0, r'D:\AINOC')
from agent.config import AgentSettings
s = AgentSettings()
print(f'SHARED_SECRET: "{s.SHARED_SECRET}"')
print(f'MODE: {s.MODE}')