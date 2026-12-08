import sys
sys.path.insert(0, r'D:\AINOC')
sys.path.insert(0, r'D:\AINOC\agent')

from agent.mode_guard import check_mode, enforce_mode, get_mode_description

# Test valid modes
print("mock valid:", check_mode("mock"))
print("shadow valid:", check_mode("shadow"))
print("live_readonly valid:", check_mode("live_readonly"))
print("live valid:", check_mode("live"))
print("unknown valid:", check_mode("invalid"))

# Test mode enforcement
print()
print("enforce mock + isolate:", enforce_mode("mock", "isolate_host"))
print("enforce shadow + isolate:", enforce_mode("shadow", "isolate_host"))
print("enforce live_readonly + isolate:", enforce_mode("live_readonly", "isolate_host"))
print("enforce live + isolate:", enforce_mode("live", "isolate_host"))
print("enforce unknown:", enforce_mode("unknown", "isolate_host"))

# Test mode descriptions
print()
print("mock desc:", get_mode_description("mock"))
print("live desc:", get_mode_description("live"))