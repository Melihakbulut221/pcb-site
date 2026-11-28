---
title: "48 V / 60 A hot-swap for a data-center rack"
summary: "LM5066I with three 100 V MOSFETs, resistor pre-charge and a VIN−VOUT interlock; 6.66 W at 60 A from a coupled DC and thermal solve of the copper."
lede: "The board between a 48 V rack bus and its load: it charges the load capacitors gently, limits current, trips within microseconds on a short and reports current and voltage over PMBus. Sized for 60 A, about 2.9 kW."
tags: [Power, Protection, Thermal]
status: "Simulated, not built"
rev: "v0.2"
date: 2026-11-28
author:
  name: "Melih Akbulut"
  github: "Melihakbulut221"
license: "CERN-OHL-S-2.0"
highlights:
  - { label: "Short at 60 A", value: "< 4 µs", note: "178 A peak cut to zero" }
  - { label: "Loss at 60 A", value: "6.66 W", note: "was 8.29 W in v0.1" }
  - { label: "Hottest junction", value: "91 °C", note: "55 °C ambient, ~2 m/s air" }
roles:
  U1: "LM5066I hot-swap controller with PMBus"
  Q1: "Pass MOSFET, CSD19536KTT 100 V"
  Q2: "Pass MOSFET, CSD19536KTT 100 V"
  Q3: "Pass MOSFET, CSD19536KTT 100 V"
  R1: "Current-sense resistor, 0.6 mΩ"
  R2: "Current-sense resistor, 0.6 mΩ"
  D1: "Input TVS, 5 kW"
  Q9: "Pre-charge P-FET"
  R21: "Pre-charge resistor"
  J1: "48 V input stud"
  J2: "Return stud"
  J3: "Output stud"
  J4: "Return stud"
  J5: "PMBus and enable header"
layerNotes:
  F.Cu: "Parts and 60 A power pours"
  In1.Cu: "Solid GND plane, 105 µm"
  In2.Cu: "60 A power pours, 105 µm"
  B.Cu: "Power pours, gate and signal routing"
figures:
  - src: "media/02_tolerance.png"
    alt: "SOA margin histograms of the first and the final design"
    caption: "300-sample Monte Carlo over the datasheet tolerances and each FET's threshold. The first design (dv/dt start-up through the FETs) left 15 % of samples below the SOA target when starting into a short. Resistor pre-charge plus a VIN−VOUT interlock moved the lowest margin to 2.14."
  - src: "media/03_hot_short.png"
    alt: "FET current and input voltage during a hard short at 60 A"
    caption: "Hard short at the output while carrying 60 A, hot board, 60 V input. The circuit breaker cuts a 178 A peak to zero in 3.7 µs and six TVS diodes clamp the inductive kick at 86 V, under the 100 V absolute maximum."
  - src: "media/04_before_after.png"
    alt: "Losses and junction temperature before and after the improvements"
    caption: "Coupled DC and thermal solve of the real copper (0.25 mm grid, four layers, every via). A 0.3 mΩ sense with a 26 mV threshold and 105 µm inner layers cut the loss from 8.29 to 6.66 W."
  - src: "media/05_thermal.png"
    alt: "Top-layer temperature map at 60 A"
    caption: "60 A continuous at 55 °C ambient with about 2 m/s airflow: hottest junction 91 °C. In still air it would reach 116 °C, so the specification now requires airflow."
revisions:
  - rev: "v0.2"
    title: "Loss and thermal fixes"
    items:
      - "Two 0.6 mΩ sense resistors (0.3 mΩ) with the 26 mV current-limit threshold"
      - "Inner layers 105 µm; loss 8.29 → 6.66 W, junction 100 → 91 °C at about 2 m/s"
      - "Airflow of at least 2 m/s added to the specification"
  - rev: "v0.1"
    title: "First board"
    items:
      - "Schematic and 4-layer board generated from one netlist script, with a small router for the signal nets"
      - "Resistor pre-charge and VIN−VOUT interlock instead of dv/dt start-up, after the tolerance analysis"
      - "ERC 0, DRC 0, schematic and board match on all 179 pins"
openItems:
  - "Start-up takes about 6 s, the price of resistor pre-charge."
  - "In still air the hottest junction reaches 116 °C; the board needs airflow."
  - "TVS values come from distributor listings; the manufacturer datasheet was not accessible."
  - "Small-signal part numbers are candidates whose pinouts still need checking."
  - "Not built or measured yet."
---

## Why this board

A 48 V rack bus can push hundreds of amps into a fault. A hot-swap board sits between that bus and the load: it charges the load capacitors gently, limits current, trips within microseconds on a short and reports current and voltage over PMBus. This one is sized for 60 A around TI's LM5066I and three CSD19536KTT 100 V MOSFETs.

## Tolerances changed the architecture

The nominal design passed every scenario. Stacking the datasheet tolerances put 15 % of the samples below the SOA target when starting into a short: the power limit's ±2 mV tolerance is ±50 % of a 4 mV setting. The fix was architectural: pre-charge through resistors, and a VIN−VOUT interlock that lets the FETs turn on only once the output is within 12 V of the input. That change also removed the reason the 26 mV current-limit threshold had been rejected, and going back to it halved the sense-resistor loss.

## Solving the copper

Every pour, pad and via was solved on a 0.25 mm grid for current and heat together. The first thermal assumption was optimistic: 20 K/W case-to-ambient per FET, against 33–40 K/W once the real copper was solved. Grid size mattered for heat, not for current: a 0.5 mm thermal grid read 6 K low.
