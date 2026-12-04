"""Channel-rejoin simulation for a 20-relay chain (1 s steps, 1,000 runs, seed 1).

A jammer blocks channel 0 at relays 8-12 (mid-chain) from t = 0; channels 0-2
form the pre-provisioned list. Start times are staggered: each relay's timer
starts at a random phase, and the gateway's jamming alarm comes 60-120 s after
onset.

  'neighbour' (old text): a relay steps when its channel is busy for 30 s or it
      hears no neighbour for 120 s, dwelling 60 s per channel.
  'beacon' (report, Sec. V-D): the headend floods a signed beacon every 30 s
      naming its channel; on the alarm it sends a signed move notice (heard by
      the unjammed relays between it and the jam) and moves to channel 1. A
      relay steps when its channel is busy for 30 s or no beacon arrives for
      60 s, dwelling 30-45 s (random) per channel and settling on a beacon.
Recovery = first beacon (or moment) at which every relay reaches the headend.
Tags are not modelled.
"""
import random, statistics as st
N, K, JAM = 20, 3, range(8, 13)

def run(rng, rule):
    beacon = rule == "beacon"
    period, dwell_rng, timeout = (30, (30, 45), 60) if beacon else (60, (60, 60), 120)
    ch = [0] * (N + 1); busy = [0] * (N + 1)
    silent = [rng.randint(0, period - 1) for _ in range(N + 1)]
    scanning = [False] * (N + 1); dw = [0] * (N + 1)
    alarm = rng.randint(60, 120); bph = rng.randint(0, period - 1)
    for t in range(7200):
        if beacon and t == alarm:
            for i in range(1, N + 1):          # move notice on the old channel
                if i in JAM or ch[i] != 0:
                    break
                ch[i] = 1; silent[i] = 0
            ch[0] = 1
        heard = [False] * (N + 1)
        if beacon:
            if (t - bph) % period == 0:
                ok = True
                for i in range(1, N + 1):
                    ok = ok and ch[i] == ch[0] and not (ch[0] == 0 and i in JAM)
                    heard[i] = ok
                if all(heard[1:]):
                    return t
        else:
            if all(ch[i] == ch[0] and not (ch[0] == 0 and i in JAM) for i in range(1, N + 1)):
                return t
            for i in range(1, N + 1):
                if (t + i) % 60 == 0:
                    for j in (i - 1, i + 1):
                        if 0 <= j <= N and ch[j] == ch[i] and not (ch[i] == 0 and (i in JAM or j in JAM)):
                            heard[i] = True
        for i in range(1, N + 1):
            busy[i] = busy[i] + 1 if (ch[i] == 0 and i in JAM) else 0
            silent[i] = 0 if heard[i] else silent[i] + 1
            if scanning[i]:
                if heard[i]:
                    scanning[i] = False
                else:
                    dw[i] -= 1
                    if dw[i] <= 0:
                        ch[i] = (ch[i] + 1) % K; dw[i] = rng.randint(*dwell_rng)
            elif busy[i] >= 30 or silent[i] >= timeout:
                scanning[i] = True; ch[i] = (ch[i] + 1) % K
                busy[i] = silent[i] = 0; dw[i] = rng.randint(*dwell_rng)
    return None

if __name__ == "__main__":
    for rule in ("neighbour", "beacon"):
        rng = random.Random(1)
        ok = sorted(r for r in (run(rng, rule) for _ in range(1000)) if r is not None)
        msg = f"{rule:9s}: {len(ok)}/1000 reconnected within 2 h"
        if ok:
            msg += f"; median {st.median(ok)/60:.1f} min, worst {ok[-1]/60:.1f} min"
        print(msg)
