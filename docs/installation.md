# Installation Guide

## Prerequisites

- **Python:** 3.10+ (tested on 3.14.7; Render configured with 3.12.8)
- **Node.js:** 18+ with npm
- **Gemini API Key:** Optional for `DEMO_MODE=true`; required for live generation

## Windows CMD Setup

```cmd
cd /d C:\path\to\AI_RESPONSE-ANALYSIS_AND_PROMPT_ENGINEERING-PLATFORM
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt

cd Diviyansh
npm install
cd ..
```

## Linux / macOS Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

cd Diviyansh && npm install && cd ..
```

## Environment Configuration

Copy `.env.example` to `.env` in the repository root and set `GEMINI_API_KEY`. Never commit `.env` or place credentials in `VITE_*` frontend variables.
