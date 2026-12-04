# TNE30009 LoRa mine case study: simulation and Delphi code

Supporting code for the case study report *Securing a LoRa-Based Linear Sensor Network for Underground Mine Emergencies: Risk Analysis, Policy and Implementation* (TNE30009, Swinburne University of Technology, 2026). It reproduces two sets of results in the report:

| Script | Reproduces | Report location |
|---|---|---|
| `rejoin_sim.py` | Channel-rejoin simulation: 1,000 runs, median 5.5 min, worst 12.4 min; the neighbour-based rule never reconnects | Section V-D |
| `delphi.py` | Delphi medians, IQRs and Kendall's W (0.59, 0.79); countermeasure effectiveness × cost scores | Section III-C, Tables II, IV, V and VII |

## How to run

Requires Python 3.8 or later. `rejoin_sim.py` uses only the standard library; `delphi.py` needs NumPy.

```
pip install -r requirements.txt
python rejoin_sim.py
python delphi.py
```

`delphi.py` also writes `delphi_results.json`. Both scripts use fixed data or a fixed random seed (1), so the output should match `expected_output.txt` exactly.

## Simulation model (`rejoin_sim.py`)

- A chain of 20 relays with the headend at one end; a pre-provisioned list of 3 channels.
- A narrowband jammer blocks channel 0 at relays 8–12 from the start.
- Time advances in 1 s steps. Start times are staggered: each relay's timer starts at a random phase, and the gateway's jamming alarm comes 60–120 s after the jamming starts.
- **Neighbour rule** (earlier design): a relay changes channel when its channel stays busy for 30 s or it hears no neighbour for 120 s, waiting 60 s on each channel.
- **Beacon rule** (report design): the headend sends a signed beacon every 30 s naming its channel. On the alarm, it sends a signed move notice, heard by the unjammed relays between it and the jammer, and moves to channel 1. A relay changes channel when its channel stays busy for 30 s or no beacon arrives for 60 s, waiting a random 30–45 s on each channel until it hears a beacon.
- Recovery time is the first beacon that reaches every relay.

**Limits.** The model has no packet loss, collisions or forwarding delay, and it does not model tags. A beacon reaches every relay instantly once they are all on the headend's channel. The results therefore show relay reconnection under these assumptions only, not end-to-end recovery in a real mine.

## Delphi data (`delphi.py`)

The ratings are **illustrative**: the author produced them from six role perspectives (emergency manager, OT engineer, security analyst, RF engineer, mine-rescue leader, compliance officer), as the report states (assumption AS7). They are not data from real experts.

- Scales: likelihood (L) and impact (I) from 1 to 5. A panellist's score is L × I. The group score is the median of these products.
- IQRs use linear interpolation between quartiles (NumPy's default).
- Kendall's W uses each panellist's own ranking by L × I, with tied ranks averaged and the tie correction applied.
- Consensus requires every L and I IQR to be at most 1, and W of at least 0.7.
- Countermeasures are scored by median effectiveness (E) times median relative cost (C, where 5 is cheapest).

## Citation

> [Your Name], "Rejoin simulation and Delphi analysis code for the TNE30009 LoRa mine case study," GitHub repository, 2026. [Online]. Available: https://github.com/[username]/tne30009-lora-sim

## Licence

MIT; see `LICENSE`.
