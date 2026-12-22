import cProfile
import pstats
import sys

sys.path.insert(0, "src")
import avatar_ui as a

api = a.AvatarControlApi()
profiler = cProfile.Profile()
profiler.enable()
api.get_state(False)
profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats("cumulative").print_stats(25)
