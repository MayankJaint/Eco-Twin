
"""
EcoTwin - PPO Training Pipeline
Includes TensorBoard logging and automatic checkpoints.
"""

from pathlib import Path

from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback
from stable_baselines3.common.monitor import Monitor

from ecotwin_env import EcoTwinEnv


# Training configuration
TOTAL_TIMESTEPS = 100_000
SEED = 42

MODEL_DIR = Path("models")
CHECKPOINT_DIR = MODEL_DIR / "checkpoints"
LOG_DIR = Path("outputs") / "training_logs"

for directory in (MODEL_DIR, CHECKPOINT_DIR, LOG_DIR):
    directory.mkdir(parents=True, exist_ok=True)


def main():
    env = Monitor(EcoTwinEnv(episode_seconds=600))

    # Save a checkpoint every 5,000 environment steps.
    checkpoint_callback = CheckpointCallback(
        save_freq=5_000,
        save_path=str(CHECKPOINT_DIR),
        name_prefix="ecotwin_ppo",
        save_replay_buffer=False,
        save_vecnormalize=False,
    )

    try:
        model = PPO(
            policy="MlpPolicy",
            env=env,
            learning_rate=0.0003,
            n_steps=256,
            batch_size=64,
            n_epochs=10,
            gamma=0.99,
            gae_lambda=0.95,
            clip_range=0.2,
            verbose=1,
            seed=SEED,
            device="cpu",
            tensorboard_log=str(LOG_DIR),
        )

        print("\nStarting EcoTwin PPO training...")
        print(f"Total timesteps: {TOTAL_TIMESTEPS}")

        model.learn(
            total_timesteps=TOTAL_TIMESTEPS,
            callback=checkpoint_callback,
            tb_log_name="PPO_EcoTwin",
        )

        final_path = MODEL_DIR / "ecotwin_ppo_final"
        model.save(str(final_path))

        print("\nTraining completed successfully!")
        print(f"Final model: {final_path}.zip")

    finally:
        env.close()


if __name__ == "__main__":
    main()
