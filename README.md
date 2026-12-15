# EcoTwin --- Reinforcement Learning for Urban Carbon Dispersal

> A research prototype exploring how traffic-signal control can balance
> road efficiency with localized air-pollution exposure.

## Overview

Most traffic-signal optimization systems focus primarily on reducing
vehicle waiting time and congestion. **EcoTwin** explores a broader
objective: coordinating traffic signals while also considering vehicle
emissions and the movement of pollution across an urban road network.

The project uses a simulated city to study whether a
reinforcement-learning (RL) controller can reduce congestion and
emissions while limiting local pollution hotspots.

## Problem Statement

Traffic queues and stop-and-go driving can increase vehicle emissions
around busy intersections. Optimizing signals for traffic flow alone may
overlook the environmental impact on nearby areas.

EcoTwin aims to model this trade-off by combining traffic simulation,
emission estimates, a simplified pollution-dispersal model, and an
RL-based traffic-signal controller.

## How It Works

1.  **Traffic simulation --- SUMO**\
    SUMO (Simulation of Urban MObility) models the road network,
    vehicles, routes, and traffic lights. TraCI provides a way to
    interact with and collect data from the running simulation.

2.  **Emission and pollution estimation**\
    Vehicle-level emission estimates are collected from the simulation.
    A separate, simplified spatial model estimates how pollution may
    accumulate and move between nearby grid cells. This is an
    approximation, not a full atmospheric or CFD model.

3.  **Reinforcement-learning environment**\
    A Gymnasium-compatible environment converts traffic and pollution
    measurements into observations, accepts traffic-signal actions, and
    calculates rewards.

4.  **PPO traffic-signal controller**\
    A Proximal Policy Optimization (PPO) agent learns signal-control
    policies using a reward that can account for traffic delay,
    emissions, and local pollution concentration.

5.  **Backend and live dashboard**\
    FastAPI and WebSockets are planned to expose and stream simulation
    state to a React dashboard, where traffic, signal phases, and
    pollution estimates can be visualized.

## Intended Features

-   Simulated urban road network and traffic intersections
-   Vehicle movement, queue, speed, and waiting-time metrics
-   Vehicle emission estimates from SUMO
-   Grid-based pollution concentration visualization
-   PPO-based traffic-signal control
-   Comparison against fixed-time traffic signals
-   Live dashboard for traffic and environmental indicators

## Technology Stack

  -----------------------------------------------------------------------
  Component               Technology              Role
  ----------------------- ----------------------- -----------------------
  Traffic simulation      SUMO                    Simulates roads,
                                                  vehicles, and signals

  Simulation interface    TraCI                   Controls SUMO and
                                                  retrieves simulation
                                                  data

  RL environment          Gymnasium               Defines observations,
                                                  actions, and rewards

  RL algorithm            PPO                     Learns traffic-signal
                                                  policies

  RL framework            Ray RLlib (planned)     Training and experiment
                                                  management

  Pollution model         Python, NumPy           Simplified spatial
                                                  dispersal approximation

  Backend                 FastAPI                 API and simulation
                                                  orchestration

  Real-time updates       WebSockets              Streams live simulation
                                                  state

  Frontend                React                   Dashboard interface

  Geospatial              Deck.gl / Leaflet       Traffic and pollution
  visualization                                   map layers
  -----------------------------------------------------------------------

## Evaluation Plan

EcoTwin will be evaluated against a fixed-time signal baseline. Where
useful, a traffic-only RL policy can also be included to isolate the
effect of adding environmental objectives.

Candidate metrics:

-   Average vehicle waiting time
-   Average travel time and queue length
-   Total estimated CO₂ emissions
-   Peak estimated pollution concentration
-   Duration and frequency of localized pollution hotspots

The goal is to study the trade-off between mobility and environmental
indicators, not to assume that improving one automatically improves the
other.

## Project Status

**Initial development / prototype.** The architecture and evaluation
approach are being established. Features described as planned or
intended should not be interpreted as already implemented.

## Getting Started

The setup instructions will be added once the initial repository
structure and dependency versions are finalized.

At a high level, the development workflow is:

1.  Install SUMO and verify that TraCI can connect to it.
2.  Build a small road network and define vehicle routes and traffic
    demand.
3.  Run the simulation and validate the traffic and emission data.
4.  Implement and test the simplified pollution model.
5.  Wrap the simulation in a Gymnasium environment.
6.  Train and evaluate a PPO controller against a fixed-time baseline.
7.  Add the FastAPI/WebSocket service and dashboard.

## Important Notes and Limitations

-   SUMO provides traffic simulation and emission estimates; it does
    not, by itself, provide a physically complete urban
    atmospheric-dispersion simulation.
-   The initial pollution grid is intended as a simplified prototype
    model. Real-world air quality depends on meteorology, street
    geometry, chemistry, background pollution, and other factors.
-   Simulated results are not a substitute for measured air-quality data
    or validated environmental modelling.
-   The reward weights and constraints should be documented and tested
    because they influence the trade-off between traffic and
    environmental outcomes.

## Contributing

Contributions, feedback, and suggestions on traffic modelling, emission
estimation, reinforcement learning, and urban air-quality modelling are
welcome. Please open an issue to discuss substantial changes before
submitting a pull request.

## License

A license has not yet been selected. Until one is added to this
repository, all rights remain with the project authors.
