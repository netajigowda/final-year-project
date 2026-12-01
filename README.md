# Intelligent Multimodal Computer Control Using Gesture and Voice with Context-Aware Intent Processing

## Project Overview
This project implements intelligent multimodal computer control step-by-step.
- **Part 1**: Webcam video streaming, hand tracking, and 21 landmark detection using OpenCV and MediaPipe.
- **Part 2**: Scale-invariant hand gesture recognition with rule-based scoring and temporal smoothing.
- **Part 3**: Virtual mouse control converting hand gestures into safe OS mouse movements, clicks, dragging, and emergency stops using PyAutoGUI.
- **Part 4**: Modular voice recognition layer capturing microphone audio, normalizing text, parsing structured voice commands, and handling errors safely without executing raw shell commands.
- **Part 5**: Multimodal fusion and conflict resolution layer combining gesture and voice intents into a consolidated decision (`FusionResult`) without executing OS actions.
- **Part 6**: Context-aware intent processing maintaining recent interaction history, search query preservation, context expiration, and context enrichment without direct OS actions.
- **Part 7**: Intent validation & command safety layer evaluating interpreted context commands against allow-lists, confidence thresholds, parameter requirements, safety overrides, and confirmation settings without executing OS actions.
- **Part 8**: Safe computer action execution module (`ActionExecutor`) converting validated commands into PyAutoGUI OS actions with strict validation gates, boundary checks, and emergency releases.
- **Part 9**: System Orchestrator (`SystemOrchestrator`) coordinating the end-to-end processing pipeline from camera/mic inputs to PyAutoGUI execution without logic duplication or direct OS bypasses.
- **Part 10**: Real-Time Hardware Integration layer (`RealtimeController`, `VoiceWorker`, `app.py`) providing non-blocking camera loops, background thread speech parsing, live HUD overlays, safe observation defaults, and keyboard toggles.

## Multimodal Architecture Pipeline
```text
Camera / Webcam
   ↓
Hand Detector (Part 1)
   ↓
Gesture Recognizer (Part 2)
   ↓
Gesture Intent ────────┐
                       ↓
               Multimodal Fusion (Part 5)
                       ↓
Microphone Audio       ↓
   ↓                   ↓
Voice Worker (Part 10) → Voice Intent
                       ↓
              Context Manager (Part 6)
                       ↓
               Intent Validator (Part 7)
                       ↓
               Action Executor (Part 8)
                       ↓
                   PyAutoGUI
                       ↓
                Computer Action
```

## Multimodal Fusion Principles (Part 5)
- **AGREEMENT**: When both modalities produce identical intents (e.g., Gesture `PINCH` + Voice `LEFT_CLICK`), the system outputs a clear fused intent (`safe_to_execute = True`).
- **CONFLICT**: When both modalities produce contradictory intents (e.g., Gesture `RIGHT_CLICK` vs Voice `LEFT_CLICK`), the system does NOT select one arbitrarily. It sets state to `CONFLICT` with `fused_intent = UNKNOWN` (`safe_to_execute = False`).
- **SINGLE-MODALITY**: Supports `GESTURE_ONLY` or `VOICE_ONLY` decisions when input is received from one channel.
- **SAFETY OVERRIDE**: `STOP_CONTROL` (Voice or `OPEN_PALM`) has highest priority and overrides normal commands.
- **ZERO OS ACTIONS**: Part 5 is a pure decision layer; it contains no OS execution imports (`pyautogui`, `subprocess`, `os.system`).

## Context-Aware Intent Processing (Part 6)
- **Purpose**: Remembers recent interaction history and enriches fused intents (e.g. preserving search queries across interactions) to enable context-aware multimodal control.
- **Context State Tracked**: Stores `last_fused_intent`, `last_gesture_intent`, `last_voice_intent`, `last_query`, `last_confidence`, `last_fusion_state`, `interaction_count`, and `last_updated`.
- **Search Query Preservation**: If a new `SEARCH` intent arrives without a query parameter (e.g., `SEARCH(query=None)`), the manager checks recent context state. If a previous valid search query exists and has not expired, it preserves the previous query and marks `used_context = True`. If no prior query exists, it remains `None`.
- **Context Expiration**: Context data automatically expires after a configurable timeout (`context_timeout_seconds`, default 30s) loaded from `config/config.json`. Expired context is not used to resolve commands.
- **Conflict Handling**: Unresolved fusion conflicts (`CONFLICT` state) remain unresolved (`used_context = False`) without guessing.
- **Safety Override Handling**: Critical safety signals (`SAFETY_OVERRIDE` or `STOP_CONTROL`) are strictly preserved and never replaced by previous context.
- **NO OS ACTIONS**: Part 6 operates purely on intent data structures and context memory; it contains no direct OS execution functions (`pyautogui`, `subprocess`, `os.system`, `eval`, `exec`).

## Intent Validation & Command Safety (Part 7)
- **Purpose**: Ensures that interpreted commands are valid, safe, well-formed, and sufficiently confident before reaching any future action executor.
- **Confidence Threshold**: Enforces a configurable `minimum_confidence` (default 0.70). Commands below this threshold are rejected with `LOW_CONFIDENCE` state (`is_valid = False`, `is_safe = False`).
- **Valid / Invalid Commands**: Validates intents against an allow-list (`LEFT_CLICK`, `RIGHT_CLICK`, `DOUBLE_CLICK`, `SCROLL_UP`, `SCROLL_DOWN`, `COPY`, `PASTE`, `MOVE_CURSOR`, `SEARCH`, `STOP_CONTROL`). `NONE` and `UNKNOWN` commands are strictly rejected with `INVALID_INTENT`.
- **Search Parameter Validation**: `SEARCH` requires a valid non-empty query string. If query is missing, it is rejected with `MISSING_PARAMETER` (or `CONTEXT_EXPIRED` if context expired).
- **Conflict Blocking**: Commands with unresolved multimodal conflicts are rejected with `CONFLICT` state without guessing.
- **Safety Override**: `STOP_CONTROL` is treated as an emergency safety override (`SAFETY_OVERRIDE` state, `is_valid = True`, `is_safe = True`) and bypasses normal intent rules.
- **Fail-Safe Disabled Mode**: If safety is disabled in configuration (`safety.enabled = false`), the module fails safely by returning `DISABLED` state (`is_valid = False`, `is_safe = False`).
- **Future Confirmation Architecture**: Prepares architecture for `requires_confirmation` flag and configuration (`require_confirmation_for_sensitive_actions`), allowing future sensitive commands to request user confirmation without terminal prompt blocking.
- **NO OS ACTIONS**: Part 7 contains zero OS execution code (`pyautogui`, `subprocess`, `os.system`, `eval`, `exec`, `webbrowser`). It is purely a validation gate.

## System Orchestrator & End-to-End Integration (Part 9)
- **Purpose**: `SystemOrchestrator` coordinates the complete multimodal control lifecycle across Parts 1–8 in single, deterministic processing cycles (`process_once()`).
- **Architectural Gateway**: `ActionExecutor` serves as the SINGLE FINAL GATEWAY for all computer control actions. `VirtualMouse` is not called directly inside the orchestrator to prevent duplicate mouse execution.
- **Conflict & Safety Enforcement**: If `MultimodalFusion` reports `CONFLICT` or `IntentValidator` rejects a command (`LOW_CONFIDENCE`, `MISSING_PARAMETER`, `INVALID_INTENT`), execution is strictly blocked before reaching `ActionExecutor`.
- **Emergency Stop Handling**: `STOP_CONTROL` or `emergency_stop()` triggers immediate mouse button releases (`mouseUp`) via `ActionExecutor` and transitions orchestrator state to `STOPPED`.
- **NO OS Bypasses**: `SystemOrchestrator` contains zero direct calls to `pyautogui`, `os.system`, `subprocess`, `eval`, or `exec`. All OS calls are delegated strictly to `ActionExecutor`.

## Real-Time Hardware Integration (Part 10)
- **Main Application**: Run `python app.py` to start the live multimodal hardware loop.
- **Safe Observation Mode**: Starts by default with `real_actions_enabled = false` in `config/config.json`. Visualizes real-time hand detection, gesture recognition, speech parsing, fusion, and validation on an HUD overlay WITHOUT controlling the OS.
- **Voice Background Worker**: `VoiceWorker` runs microphone listening in a non-blocking background thread with bounded queue communication and consume-once event semantics to prevent non-stop re-execution.
- **Wake-Word Filtering**: Supports configurable activation phrases (`"voice_activation": {"enabled": true, "wake_word": "hey control"}`). Note: Ordinary SpeechRecognition rule parsing is used for activation phrase filtering, not a specialized neural wake-word engine.
- **Keyboard Controls & Toggles**:
  - Press **`A`** on the video window to toggle Real OS Actions (`ENABLED` / `DISABLED`).
  - Press **`ESC`** on the video window for immediate **EMERGENCY STOP** (releases mouse buttons, halts orchestrator).
  - Press **`R`** to restart/resume processing.
  - Press **`Q`** to quit cleanly.
- **Manual Hardware Test**: Run `python manual_hardware_test.py` for interactive terminal hardware testing. Requires explicit `'ENABLE'` terminal confirmation before enabling real OS mouse/keyboard actions.

## Required Python Version
- Python 3.9 or higher (Tested on Python 3.14)

## Installation Commands
```bash
pip install -r requirements.txt
```

## How to Run Applications & Demos
```bash
# Run Main Application (Part 10 Real-Time Hardware App)
python app.py

# Run Manual Hardware Test (Interactive OS Control Test)
python manual_hardware_test.py

# Run Voice Demo (Part 4)
python demo_voice.py
python demo_voice.py --mic

# Run Multimodal Fusion Demo (Part 5)
python demo_fusion.py

# Run Context-Aware Intent Processing Demo (Part 6)
python demo_context.py

# Run Intent Validation & Command Safety Demo (Part 7)
python demo_safety.py

# Run Safe Action Executor Demo (Part 8)
python demo_action.py

# Run System Orchestrator End-to-End Demo (Part 9)
python demo_orchestrator.py
```

## Run All Unit Tests
```bash
python -m unittest discover -s tests -v
```

## How to Exit
Press **`Q`** or **`ESC`** while the OpenCV window is focused, or press `Ctrl+C` in the terminal.




