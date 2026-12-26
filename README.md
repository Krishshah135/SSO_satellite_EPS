# SSO Satellite EPS & Embedded Power Management System

A software-in-the-loop simulation of the Electrical Power System
and embedded power-management architecture of a 6U Earth-observation
CubeSat operating in a 550 km Sun-Synchronous Orbit.

## Features
- Orbital sunlight and eclipse modelling
- Solar array power generation
- Battery SOC, voltage, current and thermal simulation
- Power distribution and load protection
- Embedded EPS operating modes
- Sensor monitoring and FDIR
- Safe-mode entry and load shedding
- Interactive Streamlit dashboard
- 3D orbital visualisation
- Automated verification tests

## Run locally

Install dependencies:

    pip install -r requirements.txt

Launch the dashboard:

    streamlit run app.py

## Project scope

This is a software-in-the-loop engineering simulation.
It is not flight-qualified hardware or flight software.