---
title: Delay Sense
emoji: ✈️
colorFrom: indigo
colorTo: pink
sdk: docker
app_port: 7860
pinned: true
license: mit
short_description: Sense the flight delay before it happens
---

# Delay Sense

A premium aviation intelligence dashboard themed after Framer's "Gorgeous Backgrounds"
projects: animated mesh gradient, conic aurora blobs, glassmorphism cards, and rich
microinteractions.

Delay Sense is the front-end companion to the [Flight Delay Risk Predictor](../README.md)
ML model — a single-page Next.js + Tailwind + Framer Motion experience.

## Features

- Animated aurora background with cursor-follow spotlight and reduced-motion fallback
- Sticky glass top nav, icon sidebar with shared `layoutId` active indicator
- Hero predict card with animated plane traveling along an SVG route path
- Risk gauge with animated SVG arc + count-up probability number
- Driver attribution bars, hourly risk heatstrip, on-time sparkline, carrier reliability
- Draggable recent predictions strip with inertia + per-card hover glow

## Stack

- Next.js 15 (App Router, TypeScript, standalone output)
- Tailwind CSS v4 + custom design tokens
- `motion` (Framer Motion v12) for animation
- `recharts` for analytics widgets, `lucide-react` for icons

## Local development

```bash
npm install
npm run dev
# open http://localhost:3000
```

## Production build

```bash
npm run build
npm start    # listens on port 7860 (HF Space port)
```

## Hugging Face Spaces deployment

This folder is a self-contained Docker Space.

```bash
# 1. Create a new Space (Docker SDK) on Hugging Face, e.g. "delay-sense"
huggingface-cli login

# 2. From inside web-ui/
git init
git lfs install
git remote add space https://huggingface.co/spaces/<your-username>/delay-sense
git add .
git commit -m "Initial Delay Sense UI"
git push space main
```

The Space will build the Dockerfile automatically and serve on port 7860.
