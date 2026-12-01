import sys
sys.path.insert(0, "/home/haodong/gait_sim")
from gaitsim.kinesis_walker import KinesisWalker
from gaitsim.sim import FSRSensor
from gaitsim.controller import StreamingGaitDetector, BalanceController, BalanceConfig
from gaitsim.patient import Impairment, AdaptivePatient

walker = KinesisWalker()                       # the walking model
walker.reset(seed=0)
sensor = FSRSensor(noise_n=8.0, seed=0)        # insole model: adds noise to the true forces
weak = Impairment(walker, side="left")         # left calf muscles
weak.set(0.5)                                  # 50 % strength
patient = AdaptivePatient(weak)                # assumed response to a cue

detector = StreamingGaitDetector(walker.body_weight_n)                       # <- our logic, part 1
balance = BalanceController(BalanceConfig(ref_si=-4.2, threshold=10.0, window=3))   # <- our logic, part 2

for k in range(3000):                          # 30 s at 100 Hz
    now = k * walker.dt
    patient.update(now)                        # apply any response that is due
    frame = sensor.read(walker.step())         # {"Time", "left_forefoot", "left_heel", "right_forefoot", "right_heel"} in N
    for step in detector.process(frame):       # steps completed on this frame (usually none)
        cue = balance.update(step, frame["Time"])
        if cue is not None:
            print(f"t={cue['time']:.2f}s  {cue['action']}  (deviation {cue['deviation']:+.0f})")
            patient.receive(cue, frame["Time"])
    if walker.fallen:
        break
print("left calf strength at the end:", round(weak.strength, 2))
