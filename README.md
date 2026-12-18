# Snom Desktop Pet & Berry Maze

A retro pixel-art **Snom** desktop companion and built-in **Pac-Man-style Berry Maze** mini-game for **Windows** and **Linux**, featuring authentic Game Boy/GBA-style synthesized Pokémon cries, 4-edge window wall-climbing, real-time urgency-and-distance berry pathfinding, and emotional reactions.

---

## Quick Start for Windows (Plug & Play — No Coding Required)

1. Go to the **[Releases Page](https://github.com)**.
2. Under **Assets**, click **`SnomPet.exe`** to download it.
3. Double-click **`SnomPet.exe`** to launch Snom directly onto your taskbar.
   - *Note:* Because this is an independent open-source app without a paid Microsoft EV code-signing certificate, Windows SmartScreen may show *"Windows protected your PC"*. Click **More info** -> **Run anyway**.
4. *(Optional Security Check)* Verify the download integrity against **`SnomPet.exe.sha256`** in PowerShell:
   ```powershell
   Get-FileHash -Algorithm SHA256 .\SnomPet.exe
   ```

---

## Controls & Features

### 1. Desktop Companion & Window Wall-Climbing
- **4-Sided Screen & Window Crawling:** Snom crawls smoothly along your taskbar, climbs up the vertical edges of your screen and open application windows (via Win32 API on Windows and X11 on Linux), crosses between side-by-side windows, and hangs upside down along window borders.
- **Moving & Resizing Physics:** If you drag, resize, or minimize the window Snom is currently climbing on, Snom loses its grip (`*Whoa! Window moved/resized!*`) and tumbles safely down to the taskbar.
- **Petting & Dragging:**
  - **Left-Click & Drag:** Pick Snom up and drop it onto your taskbar or the top titlebar of any open window.
  - **Rub Cursor Over Snom:** Pet Snom to trigger happy squint eyes (`^ ^`), floating hearts, and cheerful battle cries.
  - **Double-Click Snom:** Triggers a random Pokémon move.

### 2. Multi-Berry Placement, Real-Time Prioritization & Emotions
- **Right-Click Snom (or Tray Icon) -> `Place Berries (Left-Click Anywhere / ESC Done)`:**
  - **Left-Click anywhere** on your screen or windows to drop as many suspended, timed **Sitrus Berries** (`30s` timer ring) as you want.
  - **Left-Click & Drag** any placed berry to reposition it, or **Right-Click** a berry to remove it.
  - Press **`ESC`** or **Right-Click empty space** to exit berry placement mode.
- **Real-Time Smart Pathfinding:** When multiple berries are active, Snom continuously calculates `distance + remaining_time` in real time to rescue urgent or nearby berries first.
- **Out-of-Reach Mid-Air Berries:** If you drop a berry floating in mid-air where Snom cannot crawl, Snom moves to the closest surface edge underneath/beside it and fires **Powder Snow** ice shards to knock the berry down.
- **Dynamic Emotions & Full-Tummy Naps:**
  - **Happy (`1–3` berries eaten):** Floating hearts and cheerful chirps.
  - **Sick / Full Tummy (`4+` berries in a row):** Snom curls up into a cozy tummy-ache nap (`Zzz...`) until all remaining berries expire.
  - **Angry / Annoyed:** If a berry's countdown expires before Snom reaches it, Snom gets grumpy with a red anger mark and **Bug Buzz** stomp.

### 3. Pokémon Moves (Right-Click Menu)
- **Powder Snow:** Fires directional crystal ice shards from Snom's mouth.
- **Icy Wind:** Blows swirling frost gusts in Snom's facing direction.
- **Icicle Crash:** Launches Snom into the air for a floor-shattering ice slam.
- **Bug Buzz:** Emits vibrating green sound-wave rings.
- **Rest:** Puts Snom to sleep with floating `Zzz` particles and a Pokémon Center heal chime.

### 4. Built-In Mini-Game: Snom Berry Maze
- Launch via **Right-Click Snom -> `Play Berry Maze (Pac-Man Mini-Game)`**.
- **Controls:** `Arrow Keys` or `W A S D` to steer; `ESC` to exit back to the desktop.
- **Gameplay:** Collect blue berries (`+10 pts`) and golden **Starf Berries** (`+50 pts`) to activate **Starf Ice Power**, turning foes (**Charcadet**, **Cufant**, **Toxel**, and **Sandygast**) frightened so Snom can freeze them into ice cubes for combo bonuses (`200`, `400`, `800`, `1600 pts`).

---

## Run from Source (Linux / Windows / macOS)

```bash
git clone https://github.com
cd snom-pet
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
python snom_pet.py
```

---

## Architecture & Security

- **`snom_pet.py`:** PyQt6 frameless transparent desktop pet, velocity-driven sprite orientation engine, `BerryWidget` / `BerryPlacer`, and `BerryMazeOverlay`.
- **`window_tracker.py`:** Cross-platform window geometry detector (`ctypes.windll.user32` on Windows; `wmctrl` / `xprop` + `xwininfo` on Linux X11).
- **`snom_sound.py`:** Zero-dependency retro audio synthesizer using 25% pulse waves, vibrato sweeps, and 15-bit LFSR noise. Plays directly from memory (`winsound.SND_MEMORY`) on Windows and locked `0o600` temp files on Linux.
- **Single-Instance Protection:** Enforced via `QLocalServer` with `UserAccessOption` permissions so only the active user session can connect.
