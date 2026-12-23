"""First EcoTwin Gymnasium environment: one SUMO traffic light.

Actions: 0=keep timing, 1=extend active green by 5s, 2=shorten active
green by 5s. SUMO's yellow/all-red phases are never skipped.
"""
import os
import sys
from pathlib import Path

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from ecotwin_core import EcoTwinEnvironment, VehicleData
from reward_function import calculate_reward

CONFIG = Path("2026-12-19-12-11-58/osm.sumocfg")
TLS_ID = "cluster_10287056976_10287057006_25664779_25664841_#4more"


class EcoTwinEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, config_path=CONFIG, tls_id=TLS_ID,
                 control_interval=5, episode_seconds=600, gui=False):
        super().__init__()
        self.config_path = Path(config_path)
        self.tls_id = tls_id
        self.control_interval = int(control_interval)
        self.episode_seconds = int(episode_seconds)
        self.gui = gui
        if not self.config_path.is_file():
            raise FileNotFoundError(f"SUMO config not found: {self.config_path}")

        self.action_space = spaces.Discrete(3)
        # 5 scalar traffic features + 100 grid cells + 8 phase flags + timer.
        self.observation_space = spaces.Box(0, 1, shape=(114,), dtype=np.float32)
        home = os.environ.get("SUMO_HOME")
        if not home:
            raise RuntimeError("SUMO_HOME is not set.")
        sys.path.append(str(Path(home) / "tools"))
        import traci
        self.traci = traci
        self.core = EcoTwinEnvironment()
        self.started = False
        self.elapsed = 0

    def _start(self, seed=None):
        if self.started:
            self.traci.close()
        binary = "sumo-gui" if self.gui else "sumo"
        cmd = [binary, "-c", str(self.config_path), "--no-step-log", "true"]
        if seed is not None:
            cmd += ["--seed", str(int(seed))]
        self.traci.start(cmd)
        self.started = True
        if self.tls_id not in self.traci.trafficlight.getIDList():
            raise ValueError(f"Traffic light not found: {self.tls_id}")
        logics = self.traci.trafficlight.getAllProgramLogics(self.tls_id)
        if not logics or not logics[0].phases:
            raise ValueError(f"No usable phases for {self.tls_id}")

    def _vehicles(self):
        result, speeds, stopped = [], [], 0
        for vid in self.traci.vehicle.getIDList():
            x, y = self.traci.vehicle.getPosition(vid)
            speed = self.traci.vehicle.getSpeed(vid)
            result.append(VehicleData(
                vid, x, y, speed, self.traci.vehicle.getWaitingTime(vid),
                self.traci.vehicle.getCO2Emission(vid)))
            speeds.append(speed)
            stopped += int(speed < 0.1)
        return result, speeds, stopped

    def _obs(self, vehicles, speeds, stopped):
        n = len(vehicles)
        wait = np.mean([v.waiting_time for v in vehicles]) if n else 0.0
        phase = self.traci.trafficlight.getPhase(self.tls_id)
        phases = self.traci.trafficlight.getAllProgramLogics(self.tls_id)[0].phases
        onehot = np.zeros(8, dtype=np.float32)
        if 0 <= phase < min(8, len(phases)):
            onehot[phase] = 1.0
        remaining = max(0.0, self.traci.trafficlight.getNextSwitch(self.tls_id)
                        - self.traci.simulation.getTime())
        scalars = np.array([
            min(n / 50, 1), min((np.mean(speeds) if speeds else 0) / 20, 1),
            min(wait / 60, 1), stopped / max(n, 1),
            min(sum(v.co2_mg_per_second for v in vehicles) / 5000, 1)
        ], dtype=np.float32)
        grid = np.clip(self.core.pollution.grid / 1000, 0, 1).astype(np.float32).ravel()
        return np.concatenate([scalars, grid, onehot,
                               [min(remaining / 100, 1)]]).astype(np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self._start(seed)
        self.core.reset()
        self.elapsed = 0
        self.traci.simulationStep()
        self.elapsed += 1
        vehicles, speeds, stopped = self._vehicles()
        self.core.update(vehicles, timestep=1.0)
        return self._obs(vehicles, speeds, stopped), {
            "simulation_time_s": self.traci.simulation.getTime(),
            "vehicle_count": len(vehicles),
            "phase": self.traci.trafficlight.getPhase(self.tls_id)}

    def step(self, action):
        if not self.started:
            raise RuntimeError("Call reset() before step().")
        if not self.action_space.contains(action):
            raise ValueError(f"Invalid action: {action}")

        phase = self.traci.trafficlight.getPhase(self.tls_id)
        logic = self.traci.trafficlight.getAllProgramLogics(self.tls_id)[0]
        state = logic.phases[phase].state
        green = ("G" in state or "g" in state) and "y" not in state.lower()
        if green and action in (1, 2):
            remaining = max(1.0, self.traci.trafficlight.getNextSwitch(
                self.tls_id) - self.traci.simulation.getTime())
            duration = remaining + 5 if action == 1 else max(1, remaining - 5)
            self.traci.trafficlight.setPhaseDuration(self.tls_id, duration)

        co2_g, waits = 0.0, []
        n, stopped = 0, 0
        for _ in range(self.control_interval):
            self.traci.simulationStep()
            self.elapsed += 1
            vehicles, speeds, stopped = self._vehicles()
            m = self.core.update(vehicles, timestep=1.0)
            co2_g += m["step_co2_g"]
            waits.append(m["average_waiting_time"])
            n = len(vehicles)
            if self.elapsed >= self.episode_seconds:
                break

        avg_wait = float(np.mean(waits)) if waits else 0.0
        queue_fraction = stopped / max(n, 1)
        hotspot = self.core.pollution.get_hotspot()["pollution_load_mg"]
        reward, parts = calculate_reward(avg_wait, co2_g, hotspot, queue_fraction)
        vehicles, speeds, stopped = self._vehicles()
        obs = self._obs(vehicles, speeds, stopped)
        info = {"simulation_time_s": self.traci.simulation.getTime(),
                "vehicle_count": n, "step_co2_g": co2_g,
                "average_waiting_time_s": avg_wait,
                "queue_fraction": queue_fraction,
                "hotspot_load_mg": hotspot,
                "traffic_light_phase": self.traci.trafficlight.getPhase(self.tls_id),
                **parts}
        truncated = self.elapsed >= self.episode_seconds
        return obs, reward, False, truncated, info

    def close(self):
        if self.started:
            self.traci.close()
            self.started = False


if __name__ == "__main__":
    env = EcoTwinEnv(episode_seconds=60)
    try:
        obs, info = env.reset(seed=42)
        print("Observation shape:", obs.shape, info)
        done = False
        while not done:
            obs, reward, terminated, truncated, info = env.step(env.action_space.sample())
            done = terminated or truncated
            print(f"t={info['simulation_time_s']:.0f}s phase={info['traffic_light_phase']} "
                  f"vehicles={info['vehicle_count']} CO2={info['step_co2_g']:.4f}g "
                  f"reward={reward:.4f}")
    finally:
        env.close()
