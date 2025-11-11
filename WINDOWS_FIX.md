# Windows IPC Error Fix

## The Problem

You're seeing this error on Windows:

```
asyncio.exceptions.IncompleteReadError: 0 bytes read on a total of 4 expected bytes
livekit.agents.utils.aio.duplex_unix.DuplexClosed
```

This is a **known issue** with LiveKit agents in development mode (`dev`) on Windows. The file watcher's IPC (Inter-Process Communication) mechanism doesn't work properly on Windows.

## ✅ Solution: Use Production Mode

Instead of running in `dev` mode, run in production mode using `start`:

### Quick Fix

```bash
# Instead of this (causes error on Windows):
python test_agent_playground.py dev

# Use this (works on Windows):
python test_agent_playground_prod.py start
```

### Using Helper Scripts

The helper scripts have been updated to use production mode automatically:

**Windows (Git Bash):**
```bash
./run_playground_test.sh
```

**Windows (CMD/PowerShell):**
```cmd
run_playground_test.bat
```

## What's the Difference?

| Mode | Command | File Watching | Windows Support |
|------|---------|---------------|-----------------|
| **Development** | `dev` | ✅ Auto-reload on file changes | ❌ IPC error on Windows |
| **Production** | `start` | ❌ No auto-reload | ✅ Works on Windows |

## Step-by-Step Instructions

### 1. Stop the Current Process

If the agent is still running, press `Ctrl+C` to stop it.

### 2. Run in Production Mode

**Option A: Use the new production script (Recommended)**

```bash
# Activate venv if not already activated
source venv/Scripts/activate  # Git Bash
# OR
venv\Scripts\activate  # Windows CMD

# Run in production mode
python test_agent_playground_prod.py start
```

**Option B: Use the helper script**

```bash
# Git Bash
./run_playground_test.sh

# OR Windows CMD/PowerShell
run_playground_test.bat
```

### 3. Verify It's Working

You should see:

```
✅ All required environment variables found
🌐 LiveKit URL: wss://trial-zxt7vdzy.livekit.cloud
INFO livekit.agents - starting worker {"version": "1.2.18", "rtc-version": "1.0.18"}
INFO livekit.agents - registered worker {"id": "AW_...", "url": "wss://...", "region": "..."}
```

**No more IPC errors!** ✅

### 4. Connect to LiveKit Playground

1. Open https://cloud.livekit.io/
2. Go to **Playground**
3. Click **"Join Room"**
4. Enter a room name (e.g., "test-room")
5. Click **"Join"**

The agent will automatically connect when you join the room.

## Files Created

- **`test_agent_playground_prod.py`** - Production mode version (no file watching)
- **`test_agent_playground.py`** - Development mode version (has IPC issues on Windows)

## When to Use Each Mode

### Use Production Mode (`start`) When:
- ✅ Running on Windows
- ✅ Testing with LiveKit Playground
- ✅ You don't need auto-reload on file changes
- ✅ You want stable, error-free operation

### Use Development Mode (`dev`) When:
- ✅ Running on Linux/Mac
- ✅ Actively developing and want auto-reload
- ❌ **NOT recommended on Windows** (causes IPC errors)

## Troubleshooting

### Issue: Still seeing IPC errors

**Solution**: Make sure you're using `start` instead of `dev`:

```bash
# Check your command
python test_agent_playground_prod.py start  # ✅ Correct
python test_agent_playground.py dev         # ❌ Will cause IPC error on Windows
```

### Issue: Agent doesn't connect to room

**Solution**: The agent waits for you to join a room. Make sure to:

1. Run the agent first
2. Wait for "registered worker" message
3. Then join a room in LiveKit Playground

### Issue: Need to make code changes

**Solution**: In production mode, you need to manually restart the agent after code changes:

1. Press `Ctrl+C` to stop the agent
2. Make your code changes
3. Run `python test_agent_playground_prod.py start` again

## Alternative: Use WSL (Windows Subsystem for Linux)

If you need development mode with auto-reload, consider using WSL:

```bash
# In WSL terminal
cd /mnt/c/Users/HP/OneDrive\ -\ IIT\ Kanpur/Documents/Desktop/agents
source venv/bin/activate
python test_agent_playground.py dev  # Works in WSL
```

## Summary

✅ **Use `test_agent_playground_prod.py start` on Windows**  
✅ **Helper scripts updated to use production mode**  
✅ **No more IPC errors**  
✅ **Ready to test with LiveKit Playground**

---

**You're all set!** Run the agent with production mode and start testing! 🚀

