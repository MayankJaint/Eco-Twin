"""Gymnasium environment controlling one SUMO traffic light with PPO."""
import os
import sys
from pathlib import Path

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from config_loader import load_config, resolve_project_path
from ecotwin_core import EcoTwinEnvironment, VehicleData
from reward_function import calculate_reward

class EcoTwinEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, config_path=None, tls_id=None, control_interval=None,
                 episode_seconds=None, gui=None):
        super().__init__()
        self.config = load_config(config_path)
        sim = self.config.get("simulation", {})
        obs_cfg = self.config.get("observation", {})
        signal_cfg = self.config.get("traffic_light", {})

        sumo_value = sim.get("sumo_config", "2026-12-19-12-11-58/osm.sumocfg")
        self.config_path = resolve_project_path(sumo_value)
        self.tls_id = tls_id or sim.get("tls_id")
        self.control_interval = int(
            sim.get("control_interval", 5) if control_interval is None else control_interval
        )
        self.episode_seconds = int(
            sim.get("episode_seconds", 600) if episode_seconds is None else episode_seconds
        )
        self.gui = bool(sim.get("gui", False) if gui is None else gui)
        self.step_length = float(sim.get("step_length_seconds", 1.0))
        self.obs_cfg = obs_cfg
        self.signal_cfg = signal_cfg

        if self.control_interval <= 0 or self.episode_seconds <= 0:
            raise ValueError("control_interval and episode_seconds must be positive.")
        if self.step_length <= 0:
            raise ValueError("step_length_seconds must be positive.")
        if not self.config_path.is_file():
            raise FileNotFoundError(f"SUMO config not found: {self.config_path}")

        self.action_space = spaces.Discrete(3)
        phase_slots = int(obs_cfg.get("phase_slots", 8))
        rows = int(self.config.get("pollution", {}).get("grid_rows", 10))
        cols = int(self.config.get("pollution", {}).get("grid_cols", 10))
        self.observation_space = spaces.Box(
            0, 1, shape=(5 + rows * cols + phase_slots + 1,), dtype=np.float32
        )

        home = os.environ.get("SUMO_HOME")
        if not home:
            raise RuntimeError("SUMO_HOME is not set.")
        tools_dir = str(Path(home) / "tools")
        if tools_dir not in sys.path:
            sys.path.append(tools_dir)
        import traci
        self.traci = traci
        self.core = EcoTwinEnvironment(config=self.config)
        self.started = False
        self.elapsed = 0

    def _start(self, seed=None):
        if self.started:
            self.traci.close()
        binary = "sumo-gui" if self.gui else "sumo"
        cmd = [binary, "-c", str(self.config_path), "--step-length",
               str(self.step_length), "--no-step-log", "true"]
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
        cfg = self.obs_cfg
        n = len(vehicles)
        wait = np.mean([v.waiting_time for v in vehicles]) if n else 0.0
        phase = self.traci.trafficlight.getPhase(self.tls_id)
        phases = self.traci.trafficlight.getAllProgramLogics(self.tls_id)[0].phases
        slots = int(cfg.get("phase_slots", 8))
        onehot = np.zeros(slots, dtype=np.float32)
        if 0 <= phase < min(slots, len(phases)):
            onehot[phase] = 1.0
        remaining = max(0.0, self.traci.trafficlight.getNextSwitch(self.tls_id)
                        - self.traci.simulation.getTime())
        scalars = np.array([
            min(n / max(float(cfg.get("vehicle_count_scale", 50)), 1e-9), 1),
            min((np.mean(speeds) if speeds else 0) /
                max(float(cfg.get("speed_scale", 20)), 1e-9), 1),
            min(wait / max(float(cfg.get("waiting_scale", 60)), 1e-9), 1),
            stopped / max(n, 1),
            min(sum(v.co2_mg_per_second for v in vehicles) /
                max(float(cfg.get("co2_rate_scale", 5000)), 1e-9), 1)
        ], dtype=np.float32)
        grid_scale = max(float(cfg.get("pollution_grid_scale", 1000)), 1e-9)
        grid = np.clip(self.core.pollution.grid / grid_scale, 0, 1).astype(np.float32).ravel()
        timer_scale = max(float(cfg.get("signal_timer_scale", 100)), 1e-9)
        return np.concatenate([scalars, grid, onehot,
                               [min(remaining / timer_scale, 1)]]).astype(np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self._start(seed)
        self.core.reset()
        self.elapsed = 0
        self.traci.simulationStep()
        self.elapsed += 1
        vehicles, speeds, stopped = self._vehicles()
        self.core.update(vehicles, timestep=self.step_length)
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
            remaining = max(0.0, self.traci.trafficlight.getNextSwitch(
                self.tls_id) - self.traci.simulation.getTime())
            extension = float(self.signal_cfg.get("green_extension_seconds", 5))
            reduction = float(self.signal_cfg.get("green_reduction_seconds", 5))
            minimum = float(self.signal_cfg.get("min_green_seconds", 1))
            maximum = float(self.signal_cfg.get("max_green_seconds", 60))
            duration = remaining + extension if action == 1 else remaining - reduction
            self.traci.trafficlight.setPhaseDuration(
                self.tls_id, min(max(duration, minimum), maximum)
            )

        co2_g, waits = 0.0, []
        n, stopped = 0, 0
        for _ in range(self.control_interval):
            self.traci.simulationStep()
            self.elapsed += 1
            vehicles, speeds, stopped = self._vehicles()
            metrics = self.core.update(vehicles, timestep=self.step_length)
            co2_g += metrics["step_co2_g"]
            waits.append(metrics["average_waiting_time"])
            n = len(vehicles)
            if self.elapsed * self.step_length >= self.episode_seconds:
                break

        avg_wait = float(np.mean(waits)) if waits else 0.0
        queue_fraction = stopped / max(n, 1)
        hotspot = self.core.pollution.get_hotspot()["pollution_load_mg"]
        reward, parts = calculate_reward(avg_wait, co2_g, hotspot,
                                         queue_fraction, config=self.config)
        vehicles, speeds, stopped = self._vehicles()
        obs = self._obs(vehicles, speeds, stopped)
        info = {
            "simulation_time_s": self.traci.simulation.getTime(),
            "vehicle_count": n,
            "step_co2_g": co2_g,
            "average_waiting_time_s": avg_wait,
            "queue_fraction": queue_fraction,
            "hotspot_load_mg": hotspot,
            "traffic_light_phase": self.traci.trafficlight.getPhase(self.tls_id),
            **parts,
        }
        truncated = self.elapsed * self.step_length >= self.episode_seconds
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
