import sys
import time

sys.path.insert(0, "src")
import avatar_ui as a

api = a.AvatarControlApi()
for i in range(3):
    started = time.perf_counter()
    state = api.get_state(False)
    print(f"get_state #{i + 1}: {time.perf_counter() - started:.2f}s, health={state['health']['status']}")

started = time.perf_counter()
bootstrap = api.get_bootstrap_state()
print(f"get_bootstrap_state: {time.perf_counter() - started:.2f}s, ready={bootstrap['ready']}")
