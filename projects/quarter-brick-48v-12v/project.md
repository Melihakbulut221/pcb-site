---
title: "48 V → 12 V / 25 A quarter brick, redesigned"
summary: "A 2004 bus converter rebuilt from its datasheet with GaN and a planar transformer inside a 12-layer board: 4.95 W loss at full load instead of 11.2 W."
lede: "SynQor's BusQor BQ50120QTA25 (2004) is a quarter-brick bus converter: 48 V in, 12 V out, 25 A, 96.1 % at full load. Using only its public datasheet, this design keeps its pins, its 58 × 37 mm box and its protections and replaces everything inside. No affiliation with SynQor."
tags: [Power, GaN, Magnetics]
status: "Simulated, not built"
rev: "v1"
date: 2026-11-28
author:
  name: "Melih Akbulut"
  github: "Melihakbulut221"
license: "CERN-OHL-S-2.0"
highlights:
  - { label: "Loss at 25 A", value: "4.95 W", note: "original datasheet: 11.2 W" }
  - { label: "Efficiency", value: "98.4 %", note: "48 V, 25 A, model" }
  - { label: "Switching", value: "300 kHz", note: "fixed, LLC at resonance" }
roles:
  U1: "GaN half-bridge, LMG2100R044"
  U2: "GaN half-bridge, LMG2100R044"
  T1: "Planar transformer 4 : 1+1, windings in the board copper (E32 core)"
  L2: "Resonant inductor, 270 nH"
  Q1: "Synchronous rectifier, CSD18510Q5B"
  Q2: "Synchronous rectifier, CSD18510Q5B"
  U3: "STM32G431 controller, primary side"
  U6: "ISO7720 isolator for the rectifier timing"
  U7: "Rectifier gate driver"
  T2: "Current transformer for the short-circuit trip"
  RT1: "Temperature sensor"
  J1: "Vin(+) pin"
  J3: "Vin(−) pin"
  J5: "Vout(+) pin"
  J4: "Vout(−) pin"
  J2: "ON/OFF pin"
layerNotes:
  F.Cu: "Top: GaN bridge, rectifiers, controller"
  In1.Cu: "Secondary winding, half 1"
  In2.Cu: "Primary turn 1"
  In3.Cu: "Secondary winding, half 2"
  In4.Cu: "Primary turn 2"
  In5.Cu: "Secondary winding, half 1"
  In6.Cu: "Secondary winding, half 2"
  In7.Cu: "Primary turn 3"
  In8.Cu: "Secondary winding, half 1"
  In9.Cu: "Primary turn 4"
  In10.Cu: "Secondary winding, half 2"
  B.Cu: "Bottom: signal routing"
figures:
  - src: "media/02_efficiency.png"
    alt: "Efficiency against output current, this design and the original"
    caption: "Efficiency from the loss model at 42, 48 and 53 V input against the original module's datasheet curve at 48 V."
  - src: "media/03_losses.png"
    alt: "Loss breakdown at 48 V and 25 A"
    caption: "Where the watts go at 48 V in, 25 A out: 4.95 W in this design, of which 1.5 W is transformer copper and 1.27 W the synchronous rectifiers, against 11.2 W from the original datasheet."
  - src: "media/04_waveforms.png"
    alt: "Bridge voltage, resonant current and rectifier currents over three periods"
    caption: "Three switching periods at 48 V, 25 A in ngspice: the bridge switches at the current's zero crossing region and each rectifier carries a half-sine."
revisions:
  - rev: "v1"
    title: "First layout"
    items:
      - "Loss-model sweep, then an ngspice switching model: operation, start-up, load steps, shorts"
      - "Board drawn by a Python script; an own A* router keeps vias out of the windings and 1 mm between primary and secondary"
      - "Output droop 0.17 V from 0 to 25 A (original 0.8 V); load step −82 / +65 mV (original 200 mV)"
openItems:
  - "40 connections (20 nets) around the controller are not routed yet: the router could not get them out from between the windings and the bias regulator."
  - "No firmware yet: resonance tracking, rectifier timing and protections are specified, not written."
  - "Core-loss exponents are assumed; real boards usually lose more than a model."
  - "The GaN land pattern is simplified, and copper lost to via holes through the windings is not in the loss model."
  - "Not built or measured yet."
---

## Why this module

In a data-center rack a bus converter sits between the 48 V bus and the point-of-load regulators. The BQ50120QTA25 did this in 2004 at 96.1 %. Twenty years of GaN and planar magnetics should do better in the same box, with the same pins and the same protections (UVLO/OVLO, hiccup current limit, over-temperature, 2 kV isolation).

## An LLC "DC transformer"

A full bridge of two LMG2100 GaN half-bridges runs at a fixed 300 kHz, right at the resonance of 270 nH and 1.1 µF, so every edge turns on at zero voltage. The 4 : 1+1 transformer is embedded in the 12-layer board on an E32 core: four primary layers in series, six secondary layers, every primary layer between two secondary ones.

## What the simulation taught

With only a few nH of leakage the resonant tank is every capacitor in the current loop: the first simulation rang at 385 kHz instead of 300 because the output capacitors joined the tank. Self-timed rectifiers let the no-load output pump up to 14.4 V, above the original's 13.75 V limit; driving them from the controller kept it at 11.97 V. And 3000 µF at 12 V cannot be charged in 0.3 ms without about 120 A, so the soft start ramps over 2.5 ms.
