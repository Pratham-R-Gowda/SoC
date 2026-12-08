import sys
sys.path.insert(0, r'D:\AINOC')

from agent.factory import build_connectors
from agent.models import NormalizedEvent, UserRisk, EndpointStatus, IntelVerdict, Ticket
from agent.sanitizer import wrap_untrusted_data, check_injection_suspected
from agent.rag.tfidf_store import TfidfVectorStore
from agent.rag.ingest import ingest_document
from agent.llm.fake import FakeLLM

conns = build_connectors()
print('=== All Stage 1 modules OK ===')
events = conns["siem"].search_events()
print(f'SIM events: {len(events)}')

u = conns["identity"].get_user_risk('alice')
print(f'User risk: {u.user} score={u.score}')

e = conns['endpoint'].get_status('1.2.3.4')
print(f'Endpoint: {e.host} online={e.online}')

v = conns['intel'].lookup('8.8.8.8')
print(f'Intel: {v.indicator} verdict={v.verdict}')

t = conns['ticketing'].create_ticket('test case', 'Test Ticket Title')
print(f'Ticket: {t.id}')

ev = conns['alert_source'].fetch()
print(f'Alerts fetched: {len(ev)}')

wrap = wrap_untrusted_data('test input', 'alert')
print(f'Untrusted data: {wrap[:50]}...')

print('=== All Stage 1 modules PASSED ===')