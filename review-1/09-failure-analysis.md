# 9. Preliminary failure analysis

## (i) Failures in the safety problem

| What can go wrong | Impact | What we do about it | Status |
|---|---|---|---|
| Someone turns back before camera 2 | Unnecessary alert | Alert says "please check". A similar person seen again at camera 1 is mentioned | Tested, synthetic |
| Someone walks slowly or stops to talk | Early alert | Waiting time is set per route, plus 2 s. A later sighting changes it to "Late arrival" | Tested, synthetic |
| Another person arrives instead, in a crowd | **A real problem is missed** | Use few walkers for now. CORE-10 will compare appearance | Known limit |
| Detector misses the person | False alert or no alert | Keep walkers at least a quarter of the picture height, in good light | Measured on 150 labelled photographs: 83% found at that size. Poor light pending |
| Two people leave and one arrives | One could be forgotten | Each arrival completes only one expected person | Tested, synthetic |
| Operator ignores alerts | Help is late | Unanswered alerts stay on top, with a sound if wanted. Reviews measure false alarms | Tested, synthetic |
| People object to being filmed | Loss of trust | Consent, no face recognition. Pictures stay in the laptop's memory for 10 minutes at most, and Ghost View shows movement without a picture | Design rule |

## (ii) Failures in the edge system

| What can go wrong | Impact | What we do about it | Status |
|---|---|---|---|
| Phone loses Wi-Fi or its battery dies | One camera lost | Reconnects by itself. Waiting arrivals become "could not be checked", never "missing" | Tested, local streams |
| Configured camera never joins | A silent blind spot could look healthy | Retain configured camera in coverage denominator. Show the worker to check or flag missing registration | CORE-09 fixtures |
| Browser loses event updates | Operator could trust an old all-clear | Mark last known state, pause coverage and await a fresh snapshot | CORE-09 reconnect tests |
| Laptop program restarts | Its next visitor could look like an old one and raise a false alert | Every start gives its tracks new names | Found in review and fixed, tested |
| Someone waits at the exit | One person could be expected several times | One open expectation per person and route | Found in review and fixed, tested |
| Laptop stops | Its cameras are not analysed | Marked offline after 6 s, lines turn red, excluded from scheduling | Tested |
| Laptop overloaded | Delay grows | Analyse only the newest picture, move new work using the forecast | Tested, synthetic |
| Head stops | Alerts and map pause | Laptops keep analysing and save records for later | **Tested for 35 s, 0 lost** |
| Head restarts during a wait | That person is no longer expected | Alerts and reviews are kept. Waits will be saved in INT-05 | Known limit |
| Quiet camera is too slow | Someone is missed | Twice a second when quiet, full speed after one sighting or without the Head | Tested, synthetic |
| Head stops for good | No coordination | Restart it by hand. Automatic election is CORE-12 | Planned |
| Network is split | Records delayed | Outbox keeps up to 10,000 records | **Tested with a real 30 s network cut between containers, 0 lost** |
| NanoMQ broker restarts | Confirmed records can vanish | The live system uses HTTP, which the Head itself confirms | Tested: 2 of 1,500 lost over NanoMQ |
| Outbox becomes full | New records may be lost | Size limit with a count of losses | Tested |
| Laptop clocks differ | Wrong order and false alerts | Workers use the Head's time | Unit tested. Two-laptop run pending |
| Unknown laptop tries to join | False data | Secret tokens. A laptop can only report its own cameras | Tested |
| Someone listens on the network | Records are exposed | Private network now, TLS later | Known limit |

## What we will show live

1. A wrong token is refused.
2. A laptop is stopped and the map changes after about 6 seconds.
3. The Head is stopped, then restarted, and the waiting records arrive.
